import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest

from src.settings import ConfigurationError, load_settings


REQUIRED_ENV = {
    "APP_ENVIRONMENT": "test",
    "APP_NAME": "books-test",
    "LOG_LEVEL": "INFO",
    "LOG_FORMATTER": "json",
    "ELASTIC_APM_ENABLED": "false",
    "POD_NODE": "",
    "POD_IMAGE": "",
    "ASYNCPG_DSN": "postgresql://postgres:postgres@postgres:5432/postgres",
    "ASYNCPG_CONNECTION_TIMEOUT": "1",
    "ASYNCPG_MIN_POOL_SIZE": "1",
    "ASYNCPG_MAX_POOL_SIZE": "1",
    "ASYNCPG_POOL_TIMEOUT": "1",
    "FP_STORAGE_ROOT": "media",
}


def _set_full_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in REQUIRED_ENV.items():
        monkeypatch.setenv(name, value)


def _clear_required_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in REQUIRED_ENV:
        monkeypatch.delenv(name, raising=False)


def test_settings_load_with_full_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _set_full_environment(monkeypatch)

    settings = load_settings()

    assert settings.app.NAME == "books-test"
    assert settings.pod.node == ""
    expected_dsn = REQUIRED_ENV["ASYNCPG_DSN"]
    assert expected_dsn == settings.asyncpg.DSN
    assert settings.storage.ROOT == "media"


def test_settings_fail_with_all_missing_names(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_required_environment(monkeypatch)

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    message = str(exc_info.value)
    assert message.startswith("Configuration error: missing required settings: ")
    for name in REQUIRED_ENV:
        assert name in message


def test_settings_fail_with_invalid_value(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    _set_full_environment(monkeypatch)
    monkeypatch.setenv("ASYNCPG_MIN_POOL_SIZE", "not-a-number")

    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    message = str(exc_info.value)
    assert "invalid settings:" in message
    assert "ASYNCPG_MIN_POOL_SIZE" in message


def test_import_fails_with_clean_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    required_names = {name.upper() for name in REQUIRED_ENV}
    env = {name: value for name, value in os.environ.items() if name.upper() not in required_names}
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[2])

    result = subprocess.run(  # noqa: S603  # nosec B603
        [sys.executable, "-c", "import src.settings"],
        capture_output=True,
        check=False,
        env=env,
        text=True,
    )

    assert result.returncode == 1
    assert result.stderr.startswith("Configuration error: missing required settings: ")
    assert "Traceback" not in result.stderr
