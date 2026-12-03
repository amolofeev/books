import dataclasses
import logging.config
import sys
from typing import Any, cast

import ujson
from pydantic import ValidationError
from pydantic_settings import BaseSettings

from .app import AppConfig
from .asyncpg import AsyncpgSqlaConfig
from .log import APM, LogConfig, Metrics, PodInfo
from .storage import FilePathStorageConfig


class ConfigurationError(RuntimeError):

    """Raised when required settings are missing or invalid."""


@dataclasses.dataclass
class Settings:
    app: AppConfig
    log: LogConfig
    apm: APM
    pod: PodInfo
    asyncpg: AsyncpgSqlaConfig
    storage: FilePathStorageConfig
    metrics: Metrics


def _env_name(config_cls: type[BaseSettings], field_name: str) -> str:
    prefix = str(config_cls.model_config.get("env_prefix") or "")
    return f"{prefix}{field_name}".upper()


def _load(
    config_cls: type[BaseSettings],
    missing: list[str],
    invalid: list[str],
) -> BaseSettings | None:
    try:
        return config_cls()
    except ValidationError as exc:
        for error in exc.errors(include_url=False):
            field_name = str(error["loc"][0])
            env_name = _env_name(config_cls, field_name)
            if error["type"] == "missing":
                missing.append(env_name)
            else:
                invalid.append(f"{env_name}: {error['msg']}")
        return None


def load_settings() -> Settings:
    missing: list[str] = []
    invalid: list[str] = []

    app = _load(AppConfig, missing, invalid)
    log = _load(LogConfig, missing, invalid)
    apm = _load(APM, missing, invalid)
    pod = _load(PodInfo, missing, invalid)
    asyncpg = _load(AsyncpgSqlaConfig, missing, invalid)
    storage = _load(FilePathStorageConfig, missing, invalid)

    if missing or invalid:
        details: list[str] = []
        if missing:
            details.append(f"missing required settings: {', '.join(missing)}")
        if invalid:
            details.append(f"invalid settings: {', '.join(invalid)}")
        message = f"Configuration error: {'; '.join(details)}"
        raise ConfigurationError(message)

    return Settings(
        app=cast("AppConfig", app),
        log=cast("LogConfig", log),
        apm=cast("APM", apm),
        pod=cast("PodInfo", pod),
        asyncpg=cast("AsyncpgSqlaConfig", asyncpg),
        storage=cast("FilePathStorageConfig", storage),
        metrics=Metrics(),
    )


try:
    settings = load_settings()
except ConfigurationError as exc:
    sys.stderr.write(f"{exc}\n")
    raise SystemExit(1) from None


class JSONFormatter(logging.Formatter):
    def __init__(self, *args: Any, params: dict | None = None, extra: dict | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._params = params.copy() if params else {}
        self._extra = extra.copy() if extra else {}

    def format(self, record: logging.LogRecord) -> str:
        result = {
            "time": record.created,
            "name": record.name,
            "level": record.levelname,
            "msg": record.getMessage(),
            "func": f"{record.module}.{record.funcName}:{record.lineno}",
        }

        if record.exc_info:
            exc_info = self.formatException(record.exc_info)
            result["exc_info"] = exc_info
        result.update(self._extra)

        return ujson.dumps(result, **self._params)


CONFIG_DICT: dict = dict(  # pylint: disable=use-dict-literal  # noqa: C408
    version=1,
    disable_existing_loggers=False,
    loggers={
        "": {
            "level": settings.log.LEVEL,
            "handlers": ["console"],
        },
        "uvicorn": {
            "level": settings.log.LEVEL,
            "handlers": ["console"],
        },
        "root": {
            "level": settings.log.LEVEL,
            "handlers": ["console"],
            "propagate": False,
        },
    },
    handlers={
        "console": {
            "class": "logging.StreamHandler",
            "formatter": settings.log.FORMATTER,
            "stream": sys.stdout,
        },
    },
    formatters={
        "json": {
            "()": JSONFormatter,
            "params": {
                "ensure_ascii": False,
            },
            "extra": {
                "pod": settings.pod.model_dump(),
            },
        },
    },
)

logging.config.dictConfig(CONFIG_DICT)
