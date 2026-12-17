"""Tests for application configuration and CWD-independent .env resolution."""

from pathlib import Path

import pytest

from app.config import BACKEND_DIR, REPO_ROOT, Settings, get_settings


def test_env_file_paths_are_absolute_and_cwd_independent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Configured .env paths stay pinned to project locations across CWD changes."""
    monkeypatch.chdir(tmp_path)
    env_files = Settings.model_config["env_file"]
    assert isinstance(env_files, tuple)
    assert env_files == (REPO_ROOT / ".env", BACKEND_DIR / ".env")
    assert all(isinstance(path, Path) and path.is_absolute() for path in env_files)


def test_settings_ignores_unrelated_cwd_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Changing CWD to a directory with its own .env does not affect Settings."""
    unrelated_env = tmp_path / ".env"
    unrelated_env.write_text("TC_ENVIRONMENT=from_unrelated_cwd\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("TC_ENVIRONMENT", raising=False)

    assert Settings(_env_file=unrelated_env).environment == "from_unrelated_cwd"
    settings = Settings()
    assert settings.environment != "from_unrelated_cwd"


def test_settings_reads_tc_prefixed_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """TC_ environment variables override default Settings values."""
    get_settings.cache_clear()
    try:
        monkeypatch.setenv("TC_ENVIRONMENT", "staging")
        monkeypatch.setenv("TC_HOST", "0.0.0.0")
        monkeypatch.setenv("TC_PORT", "9000")
        monkeypatch.setenv("TC_LOG_LEVEL", "debug")
        monkeypatch.setenv("TC_ENABLE_MOCK_PIPELINE_ONLY", "true")
        settings = get_settings()
        assert settings.environment == "staging"
        assert settings.host == "0.0.0.0"
        assert settings.port == 9000
        assert settings.log_level == "DEBUG"
        assert settings.enable_mock_pipeline_only is True
        assert settings.enable_clinical_rules_execution is False
    finally:
        for var in (
            "TC_ENVIRONMENT",
            "TC_HOST",
            "TC_PORT",
            "TC_LOG_LEVEL",
            "TC_ENABLE_MOCK_PIPELINE_ONLY",
        ):
            monkeypatch.delenv(var, raising=False)
        get_settings.cache_clear()


def test_structured_stdout_logging_has_no_file_handlers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Application logging emits redacted JSON to stdout without file handlers or raw tracebacks."""
    import json
    import logging

    from app.logging_config import configure_logging

    logger = configure_logging(Settings(environment="ci", log_level="INFO", log_format="json"))
    assert all(not isinstance(h, logging.FileHandler) for h in logger.handlers)

    try:
        raise RuntimeError("sensitive_arg=TopSecret99")
    except RuntimeError:
        logger.exception("Probe postgresql+psycopg://admin:TopSecret99@db.example:5432/tc failed")

    captured = capsys.readouterr()
    raw_out = captured.out.strip().splitlines()[-1]
    assert "TopSecret99" not in raw_out
    assert "sensitive_arg" not in raw_out
    parsed = json.loads(raw_out)
    assert parsed["level"] == "ERROR"
    assert parsed["environment"] == "ci"
    assert parsed["exception_type"] == "RuntimeError"
    assert "admin:***@db.example:5432/tc" in parsed["message"]
