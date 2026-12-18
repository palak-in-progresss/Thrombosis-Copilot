"""Tests for root, DB-independent liveness (/health), and readiness (/ready) endpoints."""

from collections.abc import Iterator
from pathlib import Path
import warnings

from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.auth.service import provision_user
from app.config import BACKEND_DIR, get_settings
from app.db import (
    create_db_engine,
    create_session_factory,
    get_expected_alembic_head,
    reset_database_state,
)
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Yield a context-managed TestClient so lifespan events execute."""
    with TestClient(app) as test_client:
        yield test_client


def test_read_root(client: TestClient) -> None:
    """GET / returns service metadata and research-only disclaimer."""
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "Thrombosis Copilot"
    assert "version" in payload
    assert "not intended for clinical use" in payload["notice"].lower()


def test_health_check(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """GET /health returns 200 OK even when TC_DATABASE_URL is missing."""
    get_settings.cache_clear()
    try:
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        response = client.get("/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["service"] == "Thrombosis Copilot"
        assert "version" in payload
        assert "environment" in payload
    finally:
        get_settings.cache_clear()


def test_readiness_returns_503_when_db_unconfigured_or_unreachable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """GET /ready returns 503 when database is unconfigured or unreachable, while /health stays 200."""
    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        monkeypatch.setenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", "true")
        get_settings.cache_clear()
        r_unc = client.get("/ready")
        assert r_unc.status_code == 503
        body_unc = r_unc.json()
        assert body_unc["status"] == "not_ready"
        assert body_unc["database_status"] == "unconfigured"
        assert body_unc["migration_status"] == "unknown"
        assert body_unc["expected_head_revision"] == get_expected_alembic_head()

        # Simulate unreachable PostgreSQL host without touching /health
        monkeypatch.setenv("TC_DATABASE_URL", "postgresql://tc:secretpw@127.0.0.1:1/missing")
        monkeypatch.setenv("TC_DATABASE_CONNECT_TIMEOUT_SECONDS", "1")
        get_settings.cache_clear()
        reset_database_state()

        assert client.get("/health").status_code == 200
        r_down = client.get("/ready")
        assert r_down.status_code == 503
        body_down = r_down.json()
        assert body_down["status"] == "not_ready"
        assert body_down["database_status"] == "unavailable"
        assert "secretpw" not in body_down["detail"]
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_readiness_verifies_alembic_revision_transitions_with_isolated_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """GET /ready distinguishes uninitialized, mismatched revision, and head (SQLite unit check)."""
    sqlite_file = tmp_path / "ready_check.db"
    db_url = f"sqlite+pysqlite:///{sqlite_file.as_posix()}"

    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.setenv("TC_DATABASE_URL", db_url)
        monkeypatch.setenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", "true")
        get_settings.cache_clear()

        # Create empty file DB -> uninitialized
        engine = create_db_engine(db_url)
        with engine.begin() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()

        with TestClient(app) as client:
            r_uninit = client.get("/ready")
            assert r_uninit.status_code == 503
            assert r_uninit.json()["migration_status"] == "uninitialized"

            # Apply Alembic head cleanly
            cfg = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
            cfg.set_main_option("sqlalchemy.url", db_url)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                command.upgrade(cfg, "head")

            r_ok = client.get("/ready")
            assert r_ok.status_code == 200
            body_ok = r_ok.json()
            assert body_ok["status"] == "ready"
            assert body_ok["database_status"] == "ok"
            assert body_ok["migration_status"] == "head"
            assert body_ok["current_revision"] == body_ok["expected_head_revision"]

            # Corrupt revision in isolated test DB -> mismatch -> 503
            eng2 = create_db_engine(db_url)
            with eng2.begin() as conn:
                conn.execute(text("UPDATE alembic_version SET version_num = 'wrong_rev'"))
            eng2.dispose()

            r_mismatch = client.get("/ready")
            assert r_mismatch.status_code == 503
            assert r_mismatch.json()["migration_status"] == "mismatch"
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_readiness_handles_multiple_alembic_heads_safely(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """GET /ready handles multi-head Alembic revision sets safely without raising 500."""
    sqlite_file = tmp_path / "multi_head.db"
    db_url = f"sqlite+pysqlite:///{sqlite_file.as_posix()}"

    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.setenv("TC_DATABASE_URL", db_url)
        monkeypatch.setenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", "true")
        monkeypatch.setattr(
            "app.db.session.get_expected_alembic_heads",
            lambda: ("head_a", "head_b"),
        )
        get_settings.cache_clear()

        engine = create_db_engine(db_url)
        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
            conn.execute(text("INSERT INTO alembic_version (version_num) VALUES ('head_a')"))
        engine.dispose()

        with TestClient(app) as client:
            r_partial = client.get("/ready")
            assert r_partial.status_code == 503
            body_partial = r_partial.json()
            assert body_partial["migration_status"] == "mismatch"
            assert body_partial["current_revision"] == "head_a"
            assert body_partial["expected_head_revision"] == "head_a,head_b"

            eng2 = create_db_engine(db_url)
            with eng2.begin() as conn:
                conn.execute(text("INSERT INTO alembic_version (version_num) VALUES ('head_b')"))
            eng2.dispose()

            r_both = client.get("/ready")
            assert r_both.status_code == 200
            body_both = r_both.json()
            assert body_both["status"] == "ready"
            assert body_both["migration_status"] == "head"
            assert body_both["current_revision"] == "head_a,head_b"
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_readiness_enforces_pgvector_extension_and_version_when_required(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TC_REQUIRE_PGVECTOR=true rejects non-PG dialects and verifies >=0.8.2,<1.0.0 on PostgreSQL."""
    sqlite_file = tmp_path / "pgvec_check.db"
    db_url = f"sqlite+pysqlite:///{sqlite_file.as_posix()}"

    reset_database_state()
    get_settings.cache_clear()
    try:
        cfg = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
        cfg.set_main_option("sqlalchemy.url", db_url)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            command.upgrade(cfg, "head")

        monkeypatch.setenv("TC_DATABASE_URL", db_url)
        monkeypatch.setenv("TC_REQUIRE_PGVECTOR", "true")
        monkeypatch.setenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", "true")
        get_settings.cache_clear()

        with TestClient(app) as client:
            # 1. SQLite with TC_REQUIRE_PGVECTOR=true must fail closed (503)
            r_sqlite = client.get("/ready")
            assert r_sqlite.status_code == 503
            body_sqlite = r_sqlite.json()
            assert body_sqlite["status"] == "not_ready"
            assert body_sqlite["pgvector_status"] == "unsupported_dialect"

            # 2. Direct readiness helper verification against simulated PostgreSQL extversion results
            from app.db.session import _check_pgvector_readiness

            class _FakeResult:
                def __init__(self, val: str | None) -> None:
                    self._val = val

                def scalar_one_or_none(self) -> str | None:
                    return self._val

            class _FakeConn:
                def __init__(self, val: str | None) -> None:
                    self._val = val

                def execute(self, _stmt: object) -> _FakeResult:
                    return _FakeResult(self._val)

            missing = _check_pgvector_readiness(_FakeConn(None), "postgresql")
            assert missing["ok"] is False
            assert missing["pgvector_status"] == "missing"

            too_old = _check_pgvector_readiness(_FakeConn("0.8.1"), "postgresql")
            assert too_old["ok"] is False
            assert too_old["pgvector_status"] == "unsupported_version"

            too_new = _check_pgvector_readiness(_FakeConn("1.0.0"), "postgresql")
            assert too_new["ok"] is False
            assert too_new["pgvector_status"] == "unsupported_version"

            unparseable = _check_pgvector_readiness(_FakeConn("dev"), "postgresql")
            assert unparseable["ok"] is False
            assert unparseable["pgvector_status"] == "unsupported_version"

            lower_bound = _check_pgvector_readiness(_FakeConn("0.8.2"), "postgresql")
            assert lower_bound["ok"] is True
            assert lower_bound["pgvector_status"] == "ok"
            assert lower_bound["pgvector_version"] == "0.8.2"

            valid = _check_pgvector_readiness(_FakeConn("0.8.7"), "postgresql")
            assert valid["ok"] is True
            assert valid["pgvector_status"] == "ok"
            assert valid["pgvector_version"] == "0.8.7"

            # 3. HTTP /ready propagates missing and unsupported pgvector versions as 503
            from types import SimpleNamespace
            from app.db.session import get_database_manager

            expected_head = get_expected_alembic_head()
            assert expected_head is not None
            fake_pg_version: dict[str, str | None] = {"val": None}

            class _PgSimConn:
                def __enter__(self) -> "_PgSimConn":
                    return self

                def __exit__(self, *_a: object) -> None:
                    return None

                def execute(self, _stmt: object) -> _FakeResult:
                    return _FakeResult(fake_pg_version["val"])

            class _PgSimEngine:
                dialect = SimpleNamespace(name="postgresql")

                def connect(self) -> _PgSimConn:
                    return _PgSimConn()

            monkeypatch.setattr(
                get_database_manager(),
                "get_engine",
                lambda *, settings=None: _PgSimEngine(),
            )
            monkeypatch.setattr(
                "app.db.session.MigrationContext.configure",
                lambda _conn: SimpleNamespace(get_current_heads=lambda: (expected_head,)),
            )

            r_missing_http = client.get("/ready")
            assert r_missing_http.status_code == 503
            assert r_missing_http.json()["pgvector_status"] == "missing"

            fake_pg_version["val"] = "0.8.1"
            r_old_http = client.get("/ready")
            assert r_old_http.status_code == 503
            assert r_old_http.json()["pgvector_status"] == "unsupported_version"

            # 4. TC_ENABLE_DATABASE_READINESS_CHECK=false skips DB & pgvector checks cleanly (200)
            monkeypatch.setenv("TC_ENABLE_DATABASE_READINESS_CHECK", "false")
            get_settings.cache_clear()
            r_disabled = client.get("/ready")
            assert r_disabled.status_code == 200
            body_disabled = r_disabled.json()
            assert body_disabled["status"] == "ready"
            assert body_disabled["database_status"] == "skipped"
            assert body_disabled["migration_status"] == "skipped"
            assert body_disabled["pgvector_status"] == "skipped"
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_readiness_redacts_public_details_and_docs_disabled_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Default settings disable /docs & /openapi.json, redact anonymous /ready, and expose details when signed in."""
    sqlite_file = tmp_path / "redacted_ready.db"
    db_url = f"sqlite+pysqlite:///{sqlite_file.as_posix()}"

    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.delenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", raising=False)
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        get_settings.cache_clear()

        # 1. Anonymous 503 unconfigured readiness also hides all internal details
        with TestClient(app) as client:
            assert client.get("/docs").status_code == 404
            assert client.get("/redoc").status_code == 404
            assert client.get("/openapi.json").status_code == 404

            r_anon_503 = client.get("/ready")
            assert r_anon_503.status_code == 503
            body_503 = r_anon_503.json()
            assert body_503["status"] == "not_ready"
            assert body_503["environment"] == "redacted"
            assert body_503["database_status"] == "redacted"
            assert body_503["migration_status"] == "redacted"
            assert body_503["pgvector_status"] == "redacted"
            assert body_503["pgvector_version"] is None
            assert body_503["current_revision"] is None
            assert body_503["expected_head_revision"] is None
            assert body_503["detail"] == "Service is not ready."

        # 2. Migrated DB: anonymous caller receives redacted 200; authenticated operator receives full diagnostics
        monkeypatch.setenv("TC_DATABASE_URL", db_url)
        monkeypatch.setenv("TC_AUTH_SESSION_COOKIE_SECURE", "false")
        get_settings.cache_clear()
        reset_database_state()

        cfg = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
        cfg.set_main_option("sqlalchemy.url", db_url)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            command.upgrade(cfg, "head")

        engine = create_db_engine(db_url)
        factory = create_session_factory(engine)
        pwd = "Readiness-Operator-Secret-2026!"
        with factory() as s, s.begin():
            provision_user(s, username="ready_reviewer", password=pwd)
        engine.dispose()

        with TestClient(app) as client:
            r_anon_200 = client.get("/ready")
            assert r_anon_200.status_code == 200
            assert r_anon_200.headers.get("cache-control") == "no-store, max-age=0"
            assert r_anon_200.headers.get("pragma") == "no-cache"
            body = r_anon_200.json()
            assert body["status"] == "ready"
            assert body["environment"] == "redacted"
            assert body["database_status"] == "redacted"
            assert body["migration_status"] == "redacted"
            assert body["pgvector_status"] == "redacted"
            assert body["pgvector_version"] is None
            assert body["current_revision"] is None
            assert body["expected_head_revision"] is None
            assert body["detail"] == "Service is ready."

            login_resp = client.post(
                "/api/v1/auth/login",
                json={"username": "ready_reviewer", "password": pwd},
            )
            assert login_resp.status_code == 200

            r_auth_200 = client.get("/ready")
            assert r_auth_200.status_code == 200
            auth_body = r_auth_200.json()
            assert auth_body["status"] == "ready"
            assert auth_body["database_status"] == "ok"
            assert auth_body["migration_status"] == "head"
            assert auth_body["current_revision"] == auth_body["expected_head_revision"]
            assert auth_body["current_revision"] is not None
            assert auth_body["environment"] != "redacted"
    finally:
        reset_database_state()
        get_settings.cache_clear()
