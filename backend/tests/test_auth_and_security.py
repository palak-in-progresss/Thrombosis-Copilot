"""Comprehensive security tests for Argon2id auth, opaque sessions, CSRF, CORS, and throttling."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
import io
import logging
import subprocess
import sys
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.audit.errors import AuditAppendOnlyViolationError
from app.auth.cli import main as auth_cli_main
from app.auth.rate_limit import AuthAuditThrottle, LoginRateLimiter, extract_client_ip
from app.auth.service import hash_session_token, provision_user, purge_stale_sessions
from app.config import BACKEND_DIR, Settings, get_settings
from app.db import Base, create_db_engine, create_session_factory, get_db_session
from app.main import app, create_app
from app.models.auth import AuthAuditEventRecord, UserRecord, UserSessionRecord


def _sqlite_engine() -> Engine:
    engine = create_db_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def _override_db(engine: Engine):
    factory = create_session_factory(engine)

    def _dep() -> Iterator[Session]:
        session = factory()
        try:
            yield session
            if session.in_transaction():
                session.commit()
        except Exception:
            if session.in_transaction():
                session.rollback()
            raise
        finally:
            session.close()

    return factory, _dep


def _valid_eval_payload(case_id: str = "SYNTH-SEC-001") -> dict:
    return {
        "synthetic_case_id": case_id,
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
        "age_years": {"state": "known", "value": 63, "unit": "years"},
        "adult_scope_status": {"state": "known", "value": "adult_candidate"},
        "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
        "cancer_activity_status": {"state": "known", "value": "active"},
        "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
        "vte_event_context": {"state": "known", "value": "acute_initial"},
        "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
        "active_bleeding_status": {"state": "known", "value": "absent"},
        "platelet_count_10e9_per_l": {"state": "known", "value": 195.0, "unit": "10^9/L"},
        "pregnancy_status": {"state": "not_applicable"},
    }


def _login_as(
    client: TestClient,
    *,
    username: str,
    password: str,
) -> tuple[str, dict]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200
    body = resp.json()
    return body["csrf_token"], body


def test_anonymous_requests_rejected_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Anonymous callers are rejected (401) across evaluation, audit, and logout endpoints."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    app.dependency_overrides[get_db_session] = dep
    get_settings.cache_clear()
    try:
        with TestClient(app, base_url="https://testserver") as client:
            # Public endpoints still work
            assert client.get("/").status_code == 200
            assert client.get("/health").status_code == 200
            sess = client.get("/api/v1/auth/session")
            assert sess.status_code == 200
            assert sess.json()["authenticated"] is False
            assert sess.json()["csrf_token"] is None

            # Public self-registration does not exist
            assert client.post("/api/v1/auth/register", json={}).status_code == 404
            assert client.post("/api/v1/auth/signup", json={}).status_code == 404

            # Protected writes & reads reject anonymous requests with generic 401
            r_eval = client.post("/api/v1/evaluations", json=_valid_eval_payload())
            assert r_eval.status_code == 401
            assert r_eval.json()["detail"] == "Authentication required."

            r_sk = client.post("/api/v1/cases/evaluate", json=_valid_eval_payload())
            assert r_sk.status_code == 401

            r_get_eval = client.get(f"/api/v1/evaluations/{uuid.uuid4()}")
            assert r_get_eval.status_code == 401

            r_get_case = client.get("/api/v1/cases/SYNTH-SEC-001")
            assert r_get_case.status_code == 401

            r_get_hist = client.get("/api/v1/cases/SYNTH-SEC-001/audit")
            assert r_get_hist.status_code == 401

            r_logout = client.post("/api/v1/auth/logout")
            assert r_logout.status_code == 401

            # Direct provider-origin (onrender.com) simulation cannot bypass auth even without DB
            r_direct = client.post(
                "/api/v1/cases/evaluate",
                json=_valid_eval_payload(),
                headers={
                    "Host": "thrombosis-backend.onrender.com",
                    "Origin": "https://attacker.example",
                },
            )
            assert r_direct.status_code == 401

        with factory() as s:
            assert s.execute(text("SELECT COUNT(*) FROM synthetic_cases")).scalar_one() == 0
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_session_lifecycle_cookies_csrf_logout_and_invariants() -> None:
    """Verify Argon2id login, Secure/HttpOnly cookies, CSRF checks, protected routes, and logout."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    raw_password = "Research-Only-Demo-Password-99!"
    with factory() as s, s.begin():
        provision_user(s, username="sec_reviewer", password=raw_password)

    app.dependency_overrides[get_db_session] = dep
    get_settings.cache_clear()
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()

            login_resp = client.post(
                "/api/v1/auth/login",
                json={"username": "sec_reviewer", "password": raw_password},
            )
            assert login_resp.status_code == 200
            set_cookie_header = login_resp.headers.get("set-cookie", "")
            assert "tc_session=" in set_cookie_header
            assert "HttpOnly" in set_cookie_header
            assert "Secure" in set_cookie_header
            assert "samesite=lax" in set_cookie_header.lower()

            login_body = login_resp.json()
            csrf_token = login_body["csrf_token"]
            assert login_body["authenticated"] is True
            assert login_body["user"]["username"] == "sec_reviewer"
            assert raw_password not in login_resp.text
            assert "$argon2id$" not in login_resp.text

            raw_cookie_val = client.cookies.get("tc_session")
            assert raw_cookie_val is not None
            assert raw_cookie_val not in login_resp.text

            # Verify DB stores only hashed session token & Argon2id password hash
            with factory() as s:
                user_row = s.execute(select(UserRecord)).scalar_one()
                assert user_row.password_hash.startswith("$argon2id$")
                assert user_row.password_hash != raw_password
                sess_row = s.execute(select(UserSessionRecord)).scalar_one()
                assert sess_row.session_token_hash == hash_session_token(raw_cookie_val)
                assert sess_row.session_token_hash != raw_cookie_val

            # Session status endpoint returns active user + CSRF across page reload
            st = client.get("/api/v1/auth/session")
            assert st.status_code == 200
            assert st.json()["authenticated"] is True
            assert st.json()["csrf_token"] == csrf_token

            # CSRF failure: missing or wrong X-CSRF-Token rejected cleanly (403)
            r_no_csrf = client.post("/api/v1/evaluations", json=_valid_eval_payload())
            assert r_no_csrf.status_code == 403
            assert r_no_csrf.json()["detail"] == "CSRF verification failed."

            r_bad_csrf = client.post(
                "/api/v1/evaluations",
                json=_valid_eval_payload(),
                headers={"X-CSRF-Token": "wrong-csrf-token"},
            )
            assert r_bad_csrf.status_code == 403

            r_bad_origin = client.post(
                "/api/v1/evaluations",
                json=_valid_eval_payload(),
                headers={
                    "X-CSRF-Token": csrf_token,
                    "Origin": "https://evil-site.example",
                },
            )
            assert r_bad_origin.status_code == 403

            assert (
                client.post("/api/v1/cases/evaluate", json=_valid_eval_payload()).status_code
                == 403
            )

            # Valid authenticated + CSRF-protected POST & historical GETs succeed
            r_eval = client.post(
                "/api/v1/evaluations",
                json=_valid_eval_payload("SYNTH-SEC-OK-01"),
                headers={"X-CSRF-Token": csrf_token},
            )
            assert r_eval.status_code == 200
            ebody = r_eval.json()
            assert ebody["clinical_safety_verified"] is False
            assert ebody["treatment_recommendation_emitted"] is False
            assert ebody["human_review_status"] == "pending_clinician_review"

            audit_id = ebody["audit_event_id"]
            assert client.get(f"/api/v1/evaluations/{audit_id}").status_code == 200
            assert client.get("/api/v1/cases/SYNTH-SEC-OK-01").status_code == 200
            assert client.get("/api/v1/cases/SYNTH-SEC-OK-01/audit").status_code == 200
            assert (
                client.post(
                    "/api/v1/cases/evaluate",
                    json=_valid_eval_payload("SYNTH-SEC-SK-01"),
                    headers={"X-CSRF-Token": csrf_token},
                ).status_code
                == 200
            )

            # Logout requires valid CSRF and revokes server-side session permanently
            assert client.post("/api/v1/auth/logout").status_code == 403
            saved_cookie = raw_cookie_val
            r_out = client.post(
                "/api/v1/auth/logout",
                headers={"X-CSRF-Token": csrf_token},
            )
            assert r_out.status_code == 200
            assert r_out.json()["authenticated"] is False

            # Replaying the revoked cookie must fail closed (401)
            with TestClient(app, base_url="https://testserver") as replay_client:
                replay_client.cookies.set("tc_session", saved_cookie)
                r_replay = replay_client.get(f"/api/v1/evaluations/{audit_id}")
                assert r_replay.status_code == 401
                r_replay_post = replay_client.post(
                    "/api/v1/evaluations",
                    json=_valid_eval_payload("SYNTH-SEC-REPLAY"),
                    headers={"X-CSRF-Token": csrf_token},
                )
                assert r_replay_post.status_code == 401
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_expired_malformed_and_inactive_sessions_rejected() -> None:
    """Invalid, expired, revoked, malformed cookies and disabled users are rejected cleanly."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    pwd = "Another-Strong-Demo-Password-88!"
    with factory() as s, s.begin():
        provision_user(s, username="exp_reviewer", password=pwd)

    app.dependency_overrides[get_db_session] = dep
    get_settings.cache_clear()
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()
            csrf_token, _ = _login_as(client, username="exp_reviewer", password=pwd)

            # Malformed cookie
            r_mal = client.get(
                "/api/v1/cases/SYNTH-ANY",
                cookies={"tc_session": "not-a-valid-token!"},
            )
            assert r_mal.status_code == 401

            # Expire the server session
            with factory() as s, s.begin():
                sess_row = s.execute(select(UserSessionRecord)).scalar_one()
                sess_row.expires_at = datetime.now(UTC) - timedelta(minutes=5)

            r_exp = client.post(
                "/api/v1/evaluations",
                json=_valid_eval_payload(),
                headers={"X-CSRF-Token": csrf_token},
            )
            assert r_exp.status_code == 401

            # GET /api/v1/auth/session returns authenticated=False for expired session
            s_chk = client.get("/api/v1/auth/session")
            assert s_chk.status_code == 200
            assert s_chk.json()["authenticated"] is False

            # New login succeeds, then disabling user immediately invalidates active session
            csrf_2, _ = _login_as(client, username="exp_reviewer", password=pwd)
            with factory() as s, s.begin():
                user_row = s.execute(
                    select(UserRecord).where(UserRecord.username == "exp_reviewer")
                ).scalar_one()
                user_row.is_active = False

            assert (
                client.post(
                    "/api/v1/evaluations",
                    json=_valid_eval_payload(),
                    headers={"X-CSRF-Token": csrf_2},
                ).status_code
                == 401
            )
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_login_rate_limiting_and_no_secret_leakage_in_logs_or_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rate limiting returns 429; passwords and session tokens never appear in stdout logs or DB audit."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    secret_pw = "Super-Secret-Demo-Passphrase-77!"
    wrong_pw = "Wrong-Attempt-Secret-Phrase-11!"
    with factory() as s, s.begin():
        provision_user(s, username="rate_reviewer", password=secret_pw)

    monkeypatch.setenv("TC_AUTH_LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "3")
    monkeypatch.setenv("TC_AUTH_LOGIN_RATE_LIMIT_WINDOW_SECONDS", "120")
    get_settings.cache_clear()

    log_stream = io.StringIO()
    logger = logging.getLogger("thrombosis_copilot")
    handler = logging.StreamHandler(log_stream)
    logger.addHandler(handler)

    app.dependency_overrides[get_db_session] = dep
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()

            # Wrong password & unknown user both emit identical generic 401 message
            r_unknown = client.post(
                "/api/v1/auth/login",
                json={"username": "nonexistent_user", "password": wrong_pw},
            )
            assert r_unknown.status_code == 401
            assert r_unknown.json()["detail"] == "Invalid username or password."

            for _ in range(2):
                r_bad = client.post(
                    "/api/v1/auth/login",
                    json={"username": "rate_reviewer", "password": wrong_pw},
                )
                assert r_bad.status_code == 401
                assert r_bad.json()["detail"] == "Invalid username or password."

            # 4th attempt hits rate limit -> 429 with Retry-After
            r_limited = client.post(
                "/api/v1/auth/login",
                json={"username": "rate_reviewer", "password": secret_pw},
            )
            assert r_limited.status_code == 429
            assert "Retry-After" in r_limited.headers
            assert "Too many authentication attempts" in r_limited.json()["detail"]

            # Successful login after limiter reset still leaks nothing
            app.state.login_rate_limiter.reset()
            csrf, _ = _login_as(client, username="rate_reviewer", password=secret_pw)
            raw_cookie = client.cookies.get("tc_session") or ""
            assert csrf

        # Check stdout logs and AuthAuditEventRecord table contain zero credentials/tokens
        logs_text = log_stream.getvalue()
        assert secret_pw not in logs_text
        assert wrong_pw not in logs_text
        assert raw_cookie not in logs_text
        assert "$argon2id$" not in logs_text

        with factory() as s:
            audit_rows = s.execute(select(AuthAuditEventRecord)).scalars().all()
            types = {r.event_type for r in audit_rows}
            assert {"user_provisioned", "login_failed", "login_rate_limited", "login_succeeded"} <= types
            for row in audit_rows:
                assert secret_pw not in row.detail
                assert wrong_pw not in row.detail
                assert raw_cookie not in row.detail
                assert "$argon2id$" not in row.detail

            # Verify AuthAuditEventRecord is append-only under ORM
            target = audit_rows[0]
            target.detail = "tampered"
            with pytest.raises(AuditAppendOnlyViolationError):
                s.flush()
            s.rollback()
    finally:
        logger.removeHandler(handler)
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_cors_settings_validation_and_middleware(monkeypatch: pytest.MonkeyPatch) -> None:
    """CORS rejects wildcards and applies explicit origin allowlist only when configured."""
    with pytest.raises(ValueError, match="Wildcard"):
        Settings(cors_allowed_origins="*")
    with pytest.raises(ValueError, match="must start with http"):
        Settings(cors_allowed_origins="demo.example.com")
    with pytest.raises(ValueError, match="requires TC_AUTH_SESSION_COOKIE_SECURE=true"):
        Settings(auth_session_cookie_samesite="none", auth_session_cookie_secure=False)

    monkeypatch.setenv("TC_CORS_ALLOWED_ORIGINS", "https://frontend-demo.onrender.com")
    get_settings.cache_clear()
    try:
        cors_app = create_app()
        with TestClient(cors_app) as client:
            ok_pre = client.options(
                "/api/v1/evaluations",
                headers={
                    "Origin": "https://frontend-demo.onrender.com",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Content-Type,X-CSRF-Token",
                },
            )
            assert ok_pre.status_code == 200
            assert (
                ok_pre.headers.get("access-control-allow-origin")
                == "https://frontend-demo.onrender.com"
            )
            assert ok_pre.headers.get("access-control-allow-credentials") == "true"

            bad_pre = client.options(
                "/api/v1/evaluations",
                headers={
                    "Origin": "https://untrusted.example",
                    "Access-Control-Request-Method": "POST",
                },
            )
            assert bad_pre.headers.get("access-control-allow-origin") is None
    finally:
        get_settings.cache_clear()


def test_user_provisioning_cli_isolated_sqlite(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI safely creates an initial Argon2id user, rejects weak passwords, and prevents duplicates."""
    db_file = tmp_path / "cli_auth.db"
    db_url = f"sqlite+pysqlite:///{db_file.as_posix()}"
    engine = create_db_engine(db_url)
    Base.metadata.create_all(engine)
    engine.dispose()

    monkeypatch.setenv("TC_DATABASE_URL", db_url)
    monkeypatch.setenv("TC_PROV_PASS", "Strong-Initial-Reviewer-2026!")
    monkeypatch.setenv("TC_WEAK_PASS", "short123")
    get_settings.cache_clear()

    from app.db import reset_database_state

    reset_database_state()
    try:
        # Weak password rejected cleanly
        rc_weak = auth_cli_main(
            [
                "provision-user",
                "--username",
                "cli_reviewer",
                "--password-env",
                "TC_WEAK_PASS",
            ]
        )
        assert rc_weak == 1

        # Strong initial user created cleanly
        rc_ok = auth_cli_main(
            [
                "provision-user",
                "--username",
                "cli_reviewer",
                "--password-env",
                "TC_PROV_PASS",
            ]
        )
        assert rc_ok == 0

        # Duplicate creation blocked without --update-password
        rc_dup = auth_cli_main(
            [
                "provision-user",
                "--username",
                "cli_reviewer",
                "--password-env",
                "TC_PROV_PASS",
            ]
        )
        assert rc_dup == 1

        # Subprocess smoke test of `python -m app.auth.cli --help`
        proc = subprocess.run(
            [sys.executable, "-m", "app.auth.cli", "--help"],
            cwd=str(BACKEND_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0
        assert "provision-user" in proc.stdout
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_vercel_render_proxy_origin_and_no_cors_needed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Vercel external-rewrite Origin validation succeeds with CORS disabled and blocks bad origins."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    raw_password = "Vercel-Proxy-Demo-Password-2026!"
    with factory() as s, s.begin():
        provision_user(s, username="vercel_reviewer", password=raw_password)

    monkeypatch.setenv("TC_AUTH_TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TC_AUTH_TRUSTED_ORIGINS", "https://thrombosis-ui.vercel.app")
    monkeypatch.setenv("TC_CORS_ALLOWED_ORIGINS", "")
    get_settings.cache_clear()

    proxy_app = create_app()
    proxy_app.dependency_overrides[get_db_session] = dep
    try:
        # CORSMiddleware must NOT be mounted when TC_CORS_ALLOWED_ORIGINS is empty
        with TestClient(proxy_app, base_url="https://thrombosis-api.onrender.com") as client:
            proxy_headers = {
                "Host": "thrombosis-api.onrender.com",
                "Origin": "https://thrombosis-ui.vercel.app",
                "X-Forwarded-Proto": "https",
                "Sec-Fetch-Site": "same-origin",
            }
            login_resp = client.post(
                "/api/v1/auth/login",
                json={"username": "vercel_reviewer", "password": raw_password},
                headers=proxy_headers,
            )
            assert login_resp.status_code == 200
            assert "access-control-allow-origin" not in {
                k.lower() for k in login_resp.headers.keys()
            }
            csrf_token = login_resp.json()["csrf_token"]

            # Authenticated POST through simulated Vercel rewrite succeeds without CORS
            eval_resp = client.post(
                "/api/v1/evaluations",
                json=_valid_eval_payload("SYNTH-VERCEL-01"),
                headers={**proxy_headers, "X-CSRF-Token": csrf_token},
            )
            assert eval_resp.status_code == 200

            # Untrusted, null, malformed, cross-site, and missing-when-browser origins fail 403
            bad_header_cases = [
                {"Host": "thrombosis-api.onrender.com", "Origin": "https://evil.vercel.app", "X-CSRF-Token": csrf_token},
                {"Host": "thrombosis-api.onrender.com", "Origin": "null", "X-CSRF-Token": csrf_token},
                {"Host": "thrombosis-api.onrender.com", "Origin": "not a url", "X-CSRF-Token": csrf_token},
                {"Host": "evil.example", "Origin": "https://evil.example", "X-CSRF-Token": csrf_token},
                {"Host": "thrombosis-api.onrender.com", "Sec-Fetch-Site": "cross-site", "X-CSRF-Token": csrf_token},
                {"Host": "thrombosis-api.onrender.com", "Sec-Fetch-Site": "same-origin", "X-CSRF-Token": csrf_token},
                {"Host": "thrombosis-api.onrender.com", "Referer": "https://evil.example/page", "X-CSRF-Token": csrf_token},
            ]
            for bad_headers in bad_header_cases:
                r_bad = client.post(
                    "/api/v1/evaluations",
                    json=_valid_eval_payload("SYNTH-VERCEL-BAD"),
                    headers=bad_headers,
                )
                assert r_bad.status_code == 403, f"Expected 403 for headers={bad_headers}"

            # Valid logout through Vercel proxy succeeds
            out_resp = client.post(
                "/api/v1/auth/logout",
                headers={**proxy_headers, "X-CSRF-Token": csrf_token},
            )
            assert out_resp.status_code == 200
    finally:
        proxy_app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_login_csrf_json_content_type_and_session_fixation_protection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enforce application/json and Origin on login, and rotate existing sessions to block fixation."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    pwd = "Fixation-Guard-Demo-Password-2026!"
    with factory() as s, s.begin():
        provision_user(s, username="fix_reviewer", password=pwd)

    monkeypatch.setenv("TC_AUTH_TRUSTED_ORIGINS", "https://trusted-ui.example")
    get_settings.cache_clear()
    app.dependency_overrides[get_db_session] = dep
    try:
        with TestClient(app, base_url="https://trusted-ui.example") as client:
            app.state.login_rate_limiter.reset()

            # CORS simple Content-Type: text/plain or form login rejected with 415
            r_text = client.post(
                "/api/v1/auth/login",
                content='{"username": "fix_reviewer", "password": "' + pwd + '"}',
                headers={"Content-Type": "text/plain", "Origin": "https://trusted-ui.example"},
            )
            assert r_text.status_code == 415

            r_form = client.post(
                "/api/v1/auth/login",
                data={"username": "fix_reviewer", "password": pwd},
                headers={"Origin": "https://trusted-ui.example"},
            )
            assert r_form.status_code == 415

            # Untrusted Origin rejected (403) before credential check
            r_evil_origin = client.post(
                "/api/v1/auth/login",
                json={"username": "fix_reviewer", "password": pwd},
                headers={"Origin": "https://attacker.example"},
            )
            assert r_evil_origin.status_code == 403

            # First valid login
            csrf_1, _ = _login_as(client, username="fix_reviewer", password=pwd)
            cookie_1 = client.cookies.get("tc_session")
            assert cookie_1

            # Second login with existing cookie rotates session and revokes old session
            csrf_2, _ = _login_as(client, username="fix_reviewer", password=pwd)
            cookie_2 = client.cookies.get("tc_session")
            assert cookie_2 and cookie_2 != cookie_1
            assert csrf_2 != csrf_1

            with TestClient(app, base_url="https://trusted-ui.example") as old_client:
                old_client.cookies.set("tc_session", cookie_1)
                assert old_client.get("/api/v1/cases/SYNTH-ANY").status_code == 401
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_rate_limiting_spoofed_xff_per_user_global_expiry_and_memory_bounds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Block spoofed leftmost XFF rotation via True-Client-IP/per-user/global caps and bound memory."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    secret_pw = "Bounded-Rate-Demo-Password-2026!"
    with factory() as s, s.begin():
        provision_user(s, username="target_reviewer", password=secret_pw)

    monkeypatch.setenv("TC_AUTH_TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TC_AUTH_LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "10")
    monkeypatch.setenv("TC_AUTH_LOGIN_PER_USER_MAX_ATTEMPTS", "3")
    monkeypatch.setenv("TC_AUTH_LOGIN_GLOBAL_MAX_ATTEMPTS", "5")
    monkeypatch.setenv("TC_AUTH_LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()

    app.dependency_overrides[get_db_session] = dep
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()

            # Rotating spoofed leftmost XFF with mixed username casing still hits per-user cap (3)
            for idx, uname in enumerate(("Target_Reviewer", " target_reviewer ", "TARGET_REVIEWER")):
                r = client.post(
                    "/api/v1/auth/login",
                    json={"username": uname, "password": "Wrong-Password-123!"},
                    headers={
                        "X-Forwarded-For": f"203.0.113.{idx + 1}, 198.51.100.{idx + 10}",
                        "True-Client-IP": f"198.51.100.{idx + 20}",
                    },
                )
                assert r.status_code == 401

            r_user_blocked = client.post(
                "/api/v1/auth/login",
                json={"username": "target_reviewer", "password": secret_pw},
                headers={
                    "X-Forwarded-For": "203.0.113.99",
                    "True-Client-IP": "198.51.100.99",
                },
            )
            assert r_user_blocked.status_code == 429

            # Password spraying different users across different IPs hits global limit (5)
            for idx in range(2):
                r_spray = client.post(
                    "/api/v1/auth/login",
                    json={"username": f"other_user_{idx}", "password": "Wrong-Password-123!"},
                    headers={"True-Client-IP": f"192.0.2.{idx + 1}"},
                )
                assert r_spray.status_code == 401

            r_global_blocked = client.post(
                "/api/v1/auth/login",
                json={"username": "another_user", "password": "Wrong-Password-123!"},
                headers={"True-Client-IP": "192.0.2.99"},
            )
            assert r_global_blocked.status_code == 429
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()

    # Deterministic unit check for expiry recovery and bounded bucket eviction
    fake_now = {"t": 100.0}
    limiter = LoginRateLimiter(clock=lambda: fake_now["t"], max_buckets=100)
    for i in range(150):
        limiter.record_failure(client_ip=f"10.0.{i // 20}.{i % 20}", username=f"u_{i}", window_seconds=60)
    assert limiter.bucket_count() <= 100

    fake_now["t"] = 165.0
    allowed, retry = limiter.check_allowed(
        client_ip="10.0.0.0",
        username="u_0",
        max_attempts=5,
        per_user_max_attempts=10,
        global_max_attempts=30,
        window_seconds=60,
    )
    assert allowed is True and retry == 0


def test_password_rotation_revokes_active_sessions_and_bounded_cleanup() -> None:
    """Password rotation revokes active sessions; cleanup purges only stale rows safely; audit throttle works."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    pwd_1 = "Initial-Strong-Password-2026!"
    pwd_2 = "Rotated-Strong-Password-2026!"
    with factory() as s, s.begin():
        user, _ = provision_user(s, username="rot_reviewer", password=pwd_1)
        user_id = user.id

    app.dependency_overrides[get_db_session] = dep
    get_settings.cache_clear()
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()
            app.state.auth_audit_throttle.reset()
            csrf_1, _ = _login_as(client, username="rot_reviewer", password=pwd_1)
            cookie_1 = client.cookies.get("tc_session") or ""
            assert cookie_1

            # Rotating password immediately invalidates existing active session
            with factory() as s, s.begin():
                provision_user(
                    s,
                    username="rot_reviewer",
                    password=pwd_2,
                    update_existing_password=True,
                )

            r_stale = client.get("/api/v1/cases/SYNTH-ANY")
            assert r_stale.status_code == 401
            # Middleware clears invalid session cookie on 401
            assert "tc_session=" in r_stale.headers.get("set-cookie", "")

            # Spamming the same invalid cookie creates only 1 throttled session_rejected audit row
            with TestClient(app, base_url="https://testserver") as spam_client:
                spam_client.cookies.set("tc_session", cookie_1)
                for _ in range(4):
                    assert spam_client.get("/api/v1/cases/SYNTH-ANY").status_code == 401
            with factory() as s:
                rejected_rows = (
                    s.execute(
                        select(AuthAuditEventRecord).where(
                            AuthAuditEventRecord.event_type == "session_rejected"
                        )
                    )
                    .scalars()
                    .all()
                )
                assert len(rejected_rows) == 1

            # Re-login succeeds and creates an active session
            _login_as(client, username="rot_reviewer", password=pwd_2)

            # Seed old expired and old revoked sessions beyond the 1-hour grace window;
            # recent revoked session + active session remain preserved safely.
            with factory() as s, s.begin():
                old_expired = UserSessionRecord(
                    user_id=user_id,
                    session_token_hash=hash_session_token("old-expired-raw-token-for-cleanup-test"),
                    csrf_nonce="old-nonce-value-123456",
                    expires_at=datetime.now(UTC) - timedelta(hours=3),
                    revoked_at=None,
                )
                old_revoked = UserSessionRecord(
                    user_id=user_id,
                    session_token_hash=hash_session_token("old-revoked-raw-token-for-cleanup-test"),
                    csrf_nonce="old-revoked-nonce-12345",
                    expires_at=datetime.now(UTC) + timedelta(hours=5),
                    revoked_at=datetime.now(UTC) - timedelta(hours=2),
                )
                s.add_all([old_expired, old_revoked])
                s.flush()
                purged = purge_stale_sessions(s, grace_seconds=3600, max_rows=10)
                assert purged == 2  # old expired + old revoked; keeps recent revoked + active

            with factory() as s:
                remaining = s.execute(select(UserSessionRecord)).scalars().all()
                assert len(remaining) == 2
                assert any(row.revoked_at is None for row in remaining)
                # Audit trail remains completely intact
                audits = s.execute(select(AuthAuditEventRecord)).scalars().all()
                assert len(audits) >= 3
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_cache_control_no_store_headers_on_success_and_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ensure Cache-Control: no-store, max-age=0 and Pragma: no-cache apply to all API and readiness responses."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    pwd = "Cache-Check-Demo-Password-2026!"
    with factory() as s, s.begin():
        provision_user(s, username="cache_reviewer", password=pwd)

    monkeypatch.setenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", "false")
    get_settings.cache_clear()
    app.dependency_overrides[get_db_session] = dep
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()

            # Unauthenticated errors carry no-store
            r_401 = client.get("/api/v1/cases/SYNTH-ANY")
            assert r_401.status_code == 401
            assert r_401.headers.get("cache-control") == "no-store, max-age=0"
            assert r_401.headers.get("pragma") == "no-cache"

            # Readiness 503 (unconfigured DB) carries no-store
            r_ready_503 = client.get("/ready")
            assert r_ready_503.status_code == 503
            assert r_ready_503.headers.get("cache-control") == "no-store, max-age=0"
            assert r_ready_503.headers.get("pragma") == "no-cache"

            # Login 401 & 200 carry no-store
            r_bad_login = client.post(
                "/api/v1/auth/login",
                json={"username": "cache_reviewer", "password": "wrong-password-123"},
            )
            assert r_bad_login.status_code == 401
            assert r_bad_login.headers.get("cache-control") == "no-store, max-age=0"

            csrf, _ = _login_as(client, username="cache_reviewer", password=pwd)
            r_sess = client.get("/api/v1/auth/session")
            assert r_sess.status_code == 200
            assert r_sess.headers.get("cache-control") == "no-store, max-age=0"
            assert "Cookie" in (r_sess.headers.get("vary") or "")

            r_eval = client.post(
                "/api/v1/evaluations",
                json=_valid_eval_payload("SYNTH-CACHE-01"),
                headers={"X-CSRF-Token": csrf},
            )
            assert r_eval.status_code == 200
            assert r_eval.headers.get("cache-control") == "no-store, max-age=0"
            ev_id = r_eval.json()["audit_event_id"]

            r_get_eval = client.get(f"/api/v1/evaluations/{ev_id}")
            assert r_get_eval.status_code == 200
            assert r_get_eval.headers.get("cache-control") == "no-store, max-age=0"

            r_403 = client.post("/api/v1/evaluations", json=_valid_eval_payload("SYNTH-CACHE-403"))
            assert r_403.status_code == 403
            assert r_403.headers.get("cache-control") == "no-store, max-age=0"

            r_out = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
            assert r_out.status_code == 200
            assert r_out.headers.get("cache-control") == "no-store, max-age=0"
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def _fake_request(
    *,
    headers: dict[str, str] | None = None,
    peer_host: str | None = "198.51.100.10",
):
    from starlette.requests import Request

    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1"))
        for k, v in (headers or {}).items()
    ]
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/auth/login",
        "headers": raw_headers,
        "client": (peer_host, 443) if peer_host is not None else None,
        "scheme": "https",
        "server": ("api.example.com", 443),
    }
    return Request(scope)


def test_extract_client_ip_topology_and_header_resilience() -> None:
    """Verify proxy-header distrust, malformed IP resilience, and shared Vercel-egress handling."""
    # 1. X-Forwarded-For alone (without True-Client-IP/CF-Connecting-IP):
    # - trust_proxy_headers=True: unavailable (None) because unverified XFF cannot establish individual IP
    # - trust_proxy_headers=False: ignores XFF and uses validated direct TCP peer
    req_xff_only = _fake_request(
        headers={"X-Forwarded-For": "203.0.113.5"},
        peer_host="198.51.100.10",
    )
    assert extract_client_ip(req_xff_only, trust_proxy_headers=True) is None
    assert extract_client_ip(req_xff_only, trust_proxy_headers=False) == "198.51.100.10"

    # 2. Multiple XFF entries including client-prepended spoofed IP: never chooses leftmost spoofed value
    req_multi_xff = _fake_request(
        headers={"X-Forwarded-For": "1.2.3.4, 203.0.113.9, 198.51.100.77"},
        peer_host="198.51.100.10",
    )
    assert extract_client_ip(req_multi_xff, trust_proxy_headers=True) is None
    assert extract_client_ip(req_multi_xff, trust_proxy_headers=False) == "198.51.100.10"

    # 3. Invalid/malformed IP entries in headers and direct peer fail safely to None
    for bad_host in ("not-an-ip", "999.999.999.999", "evil.host\x00", "", None):
        req_bad = _fake_request(
            headers={
                "X-Forwarded-For": "not-an-ip, 999.0.0.1",
                "True-Client-IP": "spoofed-garbage",
                "CF-Connecting-IP": "bad/cidr",
            },
            peer_host=bad_host,
        )
        assert extract_client_ip(req_bad, trust_proxy_headers=True) is None
        assert extract_client_ip(req_bad, trust_proxy_headers=False) is None

    # 4. Vercel shared egress via True-Client-IP / CF-Connecting-IP does not become an individual IP
    req_vercel = _fake_request(
        headers={
            "True-Client-IP": "76.76.21.10",
            "CF-Connecting-IP": "76.76.21.10",
            "X-Forwarded-For": "203.0.113.50, 76.76.21.10",
        },
        peer_host="10.0.1.5",
    )
    assert extract_client_ip(req_vercel, trust_proxy_headers=True) is None


def test_vercel_shared_egress_does_not_lock_out_other_users_and_limits_hold(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Shared Vercel egress proxy cannot lock out innocent accounts while per-user and global limits hold."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    pw_a = "Operator-A-Strong-Secret-2026!"
    pw_b = "Operator-B-Strong-Secret-2026!"
    with factory() as s, s.begin():
        provision_user(s, username="reviewer_alpha", password=pw_a)
        provision_user(s, username="reviewer_beta", password=pw_b)

    monkeypatch.setenv("TC_AUTH_TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TC_AUTH_LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "2")
    monkeypatch.setenv("TC_AUTH_LOGIN_PER_USER_MAX_ATTEMPTS", "4")
    monkeypatch.setenv("TC_AUTH_LOGIN_GLOBAL_MAX_ATTEMPTS", "10")
    monkeypatch.setenv("TC_AUTH_LOGIN_RATE_LIMIT_WINDOW_SECONDS", "120")
    get_settings.cache_clear()

    app.dependency_overrides[get_db_session] = dep
    try:
        with TestClient(app, base_url="https://testserver") as client:
            app.state.login_rate_limiter.reset()
            shared_vercel_headers = {
                "True-Client-IP": "76.76.21.21",
                "CF-Connecting-IP": "76.76.21.21",
                "X-Forwarded-For": "198.51.100.40, 76.76.21.21",
            }

            # 4 failed logins against reviewer_alpha (exceeds old ip: cap of 2 and hits per-user cap 4)
            for _ in range(4):
                assert (
                    client.post(
                        "/api/v1/auth/login",
                        json={"username": "reviewer_alpha", "password": "Wrong-Password-123!"},
                        headers=shared_vercel_headers,
                    ).status_code
                    == 401
                )

            # reviewer_alpha is now throttled (429) even if client IP is unavailable
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"username": "reviewer_alpha", "password": pw_a},
                    headers=shared_vercel_headers,
                ).status_code
                == 429
            )

            # Another legitimate reviewer sharing the exact same Vercel egress IP still signs in (200)
            ok_beta = client.post(
                "/api/v1/auth/login",
                json={"username": "reviewer_beta", "password": pw_b},
                headers=shared_vercel_headers,
            )
            assert ok_beta.status_code == 200
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_invalid_cookie_audit_throttle_bounded_across_fabricated_cookies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Distinct fabricated cookies from one client or unknown-IP requests cannot spam auth_audit_events."""
    engine = _sqlite_engine()
    factory, dep = _override_db(engine)
    pwd = "Audit-Flood-Guard-Secret-2026!"
    with factory() as s, s.begin():
        provision_user(s, username="audit_reviewer", password=pwd)

    app.dependency_overrides[get_db_session] = dep
    get_settings.cache_clear()
    try:
        # 1. Direct client IP: 20 distinct fabricated cookies -> all fail 401, only 1 session_rejected row written
        monkeypatch.setenv("TC_AUTH_TRUST_PROXY_HEADERS", "false")
        get_settings.cache_clear()
        with TestClient(app, base_url="https://testserver") as client:
            app.state.auth_audit_throttle.reset()
            for idx in range(20):
                fake_val = f"fabricated-direct-cookie-{idx}-secret"
                client.cookies.set("tc_session", fake_val)
                resp = client.get("/api/v1/cases/SYNTH-AUDIT-FLOOD")
                assert resp.status_code == 401
                assert resp.json()["detail"] == "Authentication required."

        with factory() as s:
            rows_direct = (
                s.execute(
                    select(AuthAuditEventRecord).where(
                        AuthAuditEventRecord.event_type == "session_rejected"
                    )
                )
                .scalars()
                .all()
            )
            assert len(rows_direct) == 1
            assert rows_direct[0].client_ip_hash is not None
            assert "fabricated-direct-cookie" not in rows_direct[0].detail

        # 2. Proxied / unknown IP: 20 distinct fabricated cookies -> global fallback caps writes cleanly
        monkeypatch.setenv("TC_AUTH_TRUST_PROXY_HEADERS", "true")
        get_settings.cache_clear()
        with TestClient(app, base_url="https://testserver") as proxy_client:
            app.state.auth_audit_throttle.reset()
            app.state.login_rate_limiter.reset()
            for idx in range(20):
                fake_val = f"fabricated-proxy-cookie-{idx}-secret"
                proxy_client.cookies.set("tc_session", fake_val)
                resp = proxy_client.get(
                    "/api/v1/cases/SYNTH-AUDIT-FLOOD",
                    headers={"X-Forwarded-For": f"203.0.113.{idx + 1}"},
                )
                assert resp.status_code == 401

            # Legitimate login failures, rate limits, and logouts are NEVER suppressed by AuthAuditThrottle
            for _ in range(2):
                proxy_client.cookies.clear()
                assert (
                    proxy_client.post(
                        "/api/v1/auth/login",
                        json={"username": "audit_reviewer", "password": "Wrong-Password-123!"},
                    ).status_code
                    == 401
                )
            csrf, _ = _login_as(proxy_client, username="audit_reviewer", password=pwd)
            assert (
                proxy_client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf}).status_code
                == 200
            )

        with factory() as s:
            all_rows = s.execute(select(AuthAuditEventRecord)).scalars().all()
            rejected_total = [r for r in all_rows if r.event_type == "session_rejected"]
            assert len(rejected_total) == 2  # 1 direct-IP row + 1 global fallback row
            event_types = {r.event_type for r in all_rows}
            assert {"login_failed", "login_succeeded", "logout_succeeded", "session_rejected"} <= event_types

        # 3. Direct AuthAuditThrottle unit test for expiration and bounded storage
        clock = {"t": 100.0}
        throttle = AuthAuditThrottle(clock=lambda: clock["t"], window_seconds=60, max_entries=50)
        for idx in range(80):
            assert throttle.should_record_rejection(f"192.0.2.{idx}") is True
        assert throttle.entry_count() <= 50
        assert throttle.should_record_rejection(None) is True
        assert throttle.should_record_rejection(None) is False
        clock["t"] = 165.0
        assert throttle.should_record_rejection(None) is True
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()
