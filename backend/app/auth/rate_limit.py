"""Bounded sliding-window login rate limiter and proxy-safe IP/audit extraction."""

from collections import deque
from collections.abc import Callable
import hashlib
import ipaddress
from threading import Lock
import time

from fastapi import Request

_ASGI_TEST_PEER = "testclient"


def _parse_valid_ip(candidate: str | None) -> str | None:
    if not candidate or not isinstance(candidate, str):
        return None
    cleaned = candidate.strip()
    if not cleaned or len(cleaned) > 64:
        return None
    try:
        return str(ipaddress.ip_address(cleaned))
    except ValueError:
        return None


def _hash_ip_bucket(client_ip: str) -> str:
    return hashlib.sha256(client_ip.strip().encode("utf-8")).hexdigest()


def extract_client_ip(request: Request, *, trust_proxy_headers: bool) -> str | None:
    """Resolve trustworthy individual client IP, or None when unavailable behind multi-hop proxies.

    Security & topology rationale (Vercel external rewrite -> Render -> FastAPI):
        - When ``trust_proxy_headers=False`` (direct TCP connection without external proxies),
          proxy headers are ignored and only ``request.client.host`` (validated IP literal or
          ASGI ``testclient`` peer) is returned; malformed/absent hosts yield ``None``.
        - When ``trust_proxy_headers=True`` (hosted behind Render + Vercel external rewrites):
          * Client-supplied leftmost ``X-Forwarded-For`` hops can be forged directly against
            ``*.onrender.com`` and must never be trusted.
          * Render's ``True-Client-IP`` / ``CF-Connecting-IP`` / rightmost ``X-Forwarded-For``
            identifies Render's connecting peer—which collapses to Vercel's shared egress proxy
            for proxied browser traffic and cannot establish an individual user IP without a
            cryptographic proxy identity or verified CIDR chain.
          * Treating a shared Vercel egress IP as an individual IP risks locking out all
            legitimate Vercel reviewers together. Therefore, ``extract_client_ip`` treats
            individual client IP as unavailable (``None``) when ``trust_proxy_headers=True``,
            so throttling relies on IP-independent per-normalized-username and global limits.
    """
    if trust_proxy_headers:
        return None

    if request.client and request.client.host:
        parsed_peer = _parse_valid_ip(request.client.host)
        if parsed_peer is not None:
            return parsed_peer
        if request.client.host == _ASGI_TEST_PEER:
            return _ASGI_TEST_PEER
    return None


def normalize_rate_limit_username(username: str | None) -> str:
    """Canonicalize username consistently before constructing rate-limit bucket keys."""
    if not isinstance(username, str):
        return "__invalid__"
    cleaned = "".join(ch for ch in username.strip().lower() if ch.isprintable())
    if not cleaned:
        return "__empty__"
    return cleaned[:64]


class LoginRateLimiter:
    """Thread-safe, memory-bounded sliding-window throttle protecting POST /api/v1/auth/login.

    Enforces:
        - When individual client IP is verified (``client_ip is not None``): ``ip:<ip>`` and
          ``ip_user:<ip>:<username>`` in addition to ``user:<username>`` and ``global``.
        - When client IP is unavailable (``client_ip is None``, e.g., behind Vercel -> Render):
          ``user:<username>`` (IP-independent per-account ceiling) and ``global`` ceiling.

    Operational boundary: state lives in process memory per worker/instance; it resets on
    Render Free instance spin-down/restart and is not shared across multiple replicas.
    """

    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        max_buckets: int = 10000,
    ) -> None:
        self._clock = clock
        self._max_buckets = max(100, max_buckets)
        self._lock = Lock()
        self._attempts: dict[str, deque[float]] = {}

    def _prune(self, bucket: deque[float], cutoff: float) -> None:
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def _prune_all_locked(self, cutoff: float) -> None:
        empty_keys: list[str] = []
        for key, bucket in self._attempts.items():
            self._prune(bucket, cutoff)
            if not bucket:
                empty_keys.append(key)
        for key in empty_keys:
            self._attempts.pop(key, None)

    def _evict_if_full_locked(self, *, max_buckets: int, protected_keys: set[str]) -> None:
        limit = max(16, max_buckets)
        while len(self._attempts) >= limit:
            victim_key: str | None = None
            victim_oldest: float | None = None
            for key, bucket in self._attempts.items():
                if key == "global" or key in protected_keys:
                    continue
                priority_bias = 0.0 if not key.startswith("user:") else 1e9
                ts = (bucket[0] if bucket else 0.0) + priority_bias
                if victim_oldest is None or ts < victim_oldest:
                    victim_oldest = ts
                    victim_key = key
            if victim_key is None:
                break
            self._attempts.pop(victim_key, None)

    def _bucket_limits(
        self,
        *,
        client_ip: str | None,
        username: str,
        max_attempts: int,
        per_user_max_attempts: int,
        global_max_attempts: int,
    ) -> list[tuple[str, int]]:
        norm_user = normalize_rate_limit_username(username)
        limits: list[tuple[str, int]] = [
            (f"user:{norm_user}", per_user_max_attempts),
            ("global", global_max_attempts),
        ]
        if client_ip:
            norm_ip = client_ip.strip()[:64]
            if norm_ip:
                limits.insert(0, (f"ip_user:{norm_ip}:{norm_user}", max_attempts))
                limits.insert(0, (f"ip:{norm_ip}", max_attempts))
        return limits

    def check_allowed(
        self,
        *,
        client_ip: str | None,
        username: str,
        max_attempts: int,
        window_seconds: int,
        per_user_max_attempts: int = 10,
        global_max_attempts: int = 30,
    ) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds) without creating new buckets."""
        now = self._clock()
        cutoff = now - float(window_seconds)
        checks = self._bucket_limits(
            client_ip=client_ip,
            username=username,
            max_attempts=max_attempts,
            per_user_max_attempts=per_user_max_attempts,
            global_max_attempts=global_max_attempts,
        )
        with self._lock:
            for key, threshold in checks:
                bucket = self._attempts.get(key)
                if bucket is None:
                    continue
                self._prune(bucket, cutoff)
                if not bucket:
                    self._attempts.pop(key, None)
                    continue
                if len(bucket) >= threshold:
                    retry_after = max(1, int(bucket[0] + float(window_seconds) - now) + 1)
                    return False, retry_after
        return True, 0

    def record_failure(
        self,
        *,
        client_ip: str | None,
        username: str,
        window_seconds: int,
        max_buckets: int | None = None,
    ) -> None:
        """Record a failed authentication attempt with strict memory bounds and expired-bucket cleanup."""
        now = self._clock()
        cutoff = now - float(window_seconds)
        effective_cap = max_buckets if max_buckets is not None else self._max_buckets
        norm_user = normalize_rate_limit_username(username)
        keys: list[str] = ["global", f"user:{norm_user}"]
        if client_ip:
            norm_ip = client_ip.strip()[:64]
            if norm_ip:
                keys.extend([f"ip_user:{norm_ip}:{norm_user}", f"ip:{norm_ip}"])
        with self._lock:
            if len(self._attempts) >= effective_cap:
                self._prune_all_locked(cutoff)
            if len(self._attempts) >= effective_cap:
                self._evict_if_full_locked(max_buckets=effective_cap, protected_keys=set(keys))
            for key in keys:
                if key not in self._attempts and len(self._attempts) >= effective_cap:
                    continue
                bucket = self._attempts.setdefault(key, deque())
                self._prune(bucket, cutoff)
                bucket.append(now)

    def clear_success(self, *, client_ip: str | None, username: str) -> None:
        """Clear user-specific failure buckets after verified login (preserving IP/global history)."""
        norm_user = normalize_rate_limit_username(username)
        with self._lock:
            self._attempts.pop(f"user:{norm_user}", None)
            if client_ip:
                norm_ip = client_ip.strip()[:64]
                if norm_ip:
                    self._attempts.pop(f"ip_user:{norm_ip}:{norm_user}", None)

    def bucket_count(self) -> int:
        """Return active tracked bucket count (for testing memory bounds)."""
        with self._lock:
            return len(self._attempts)

    def reset(self) -> None:
        """Reset all tracked login buckets (for isolated tests)."""
        with self._lock:
            self._attempts.clear()


class AuthAuditThrottle:
    """Bounded throttle preventing repeated or fabricated invalid cookies from flooding auth_audit_events.

    Keys solely on hashed trustworthy client IP (never on raw cookies or token digests), with
    a bounded global fallback key when client IP is unavailable.
    """

    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        window_seconds: int = 60,
        max_entries: int = 5000,
    ) -> None:
        self._clock = clock
        self._window_seconds = window_seconds
        self._max_entries = max(50, max_entries)
        self._lock = Lock()
        self._last_seen: dict[str, float] = {}

    def should_record_rejection(self, client_ip: str | None) -> bool:
        """Return True at most once per window per client-IP hash (or global fallback when IP is None)."""
        key = (
            f"ip:{_hash_ip_bucket(client_ip)}"
            if client_ip and client_ip.strip()
            else "global:session_rejected"
        )
        return self.should_record(key)

    def should_record(self, key: str) -> bool:
        """Return True at most once per window_seconds for the given bounded bucket key."""
        now = self._clock()
        cutoff = now - float(self._window_seconds)
        with self._lock:
            expired = [k for k, ts in self._last_seen.items() if ts <= cutoff]
            for k in expired:
                self._last_seen.pop(k, None)

            last = self._last_seen.get(key)
            if last is not None and last > cutoff:
                return False

            if len(self._last_seen) >= self._max_entries:
                oldest = min(self._last_seen.items(), key=lambda item: item[1])[0]
                self._last_seen.pop(oldest, None)
            self._last_seen[key] = now
            return True

    def entry_count(self) -> int:
        """Return tracked throttle entries count (for testing memory bounds)."""
        with self._lock:
            return len(self._last_seen)

    def reset(self) -> None:
        """Reset tracked audit-throttle keys (for isolated tests)."""
        with self._lock:
            self._last_seen.clear()


def get_login_rate_limiter(request: Request) -> LoginRateLimiter:
    """Resolve the application-scoped LoginRateLimiter instance."""
    limiter = getattr(request.app.state, "login_rate_limiter", None)
    if isinstance(limiter, LoginRateLimiter):
        return limiter
    limiter = LoginRateLimiter()
    request.app.state.login_rate_limiter = limiter
    return limiter


def get_auth_audit_throttle(request: Request) -> AuthAuditThrottle:
    """Resolve the application-scoped AuthAuditThrottle instance."""
    throttle = getattr(request.app.state, "auth_audit_throttle", None)
    if isinstance(throttle, AuthAuditThrottle):
        return throttle
    throttle = AuthAuditThrottle()
    request.app.state.auth_audit_throttle = throttle
    return throttle
