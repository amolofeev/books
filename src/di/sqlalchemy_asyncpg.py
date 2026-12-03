
from collections.abc import AsyncGenerator
from typing import Any

import asyncpg
from dependency_injector import containers, providers
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import ClauseElement
from sqlalchemy.dialects.postgresql.asyncpg import PGDialect_asyncpg

from src.settings import settings


class AsyncpgSqlaConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ASYNCPG_", env_file=".env", extra="ignore")
    DSN: str
    CONNECTION_TIMEOUT: float = 0.200  # 200ms
    MIN_POOL_SIZE: int = 1
    MAX_POOL_SIZE: int = 5
    POOL_TIMEOUT: float = 0.200  # 200ms


config = AsyncpgSqlaConfig()

_DIALECT = PGDialect_asyncpg()


async def _init_pg_pool() -> AsyncGenerator[asyncpg.Pool]:
    pool = await asyncpg.create_pool(
        # connection settings
        dsn=config.DSN,
        timeout=config.CONNECTION_TIMEOUT,
        connection_class=SQLAConnection,
        # pool settings
        min_size=config.MIN_POOL_SIZE,
        max_size=config.MAX_POOL_SIZE,
        # connection params
        server_settings={
            "application_name": settings.app.NAME,
            "timezone": "utc",
        },
    )
    yield pool

    await pool.close()


class AsyncpgSQLAContainer(containers.DeclarativeContainer):
    pool = providers.Resource(
        _init_pg_pool,
    )


def _compile(stmt: ClauseElement, dialect: PGDialect_asyncpg = _DIALECT) -> tuple[str, tuple]:
    c = stmt.compile(dialect=dialect, compile_kwargs={"render_postcompile": True})
    positiontup = c.positiontup  # type: ignore[attr-defined]
    return c.string, tuple(c.params[key] for key in positiontup)


class SQLAConnection(asyncpg.Connection):
    async def fetchval(
        self,
        query: str | ClauseElement,
        *args: Any,
        column: int = 0,
        timeout: float | None = None,  # noqa: ASYNC109
    ) -> Any:  # noqa: ANN401
        if isinstance(query, ClauseElement):
            query, args = _compile(query)
        return await super().fetchval(query, *args, column=column, timeout=timeout)

    async def fetchrow(
        self,
        query: str | ClauseElement,
        *args: Any,
        timeout: float | None = None,  # noqa: ASYNC109
        record_class: type | None = None,
    ) -> Any:  # noqa: ANN401
        if isinstance(query, ClauseElement):
            query, args = _compile(query)
        return await super().fetchrow(query, *args, timeout=timeout, record_class=record_class)

    async def fetch(
        self,
        query: str | ClauseElement,
        *args: Any,
        timeout: float | None = None,  # noqa: ASYNC109
        record_class: type | None = None,
    ) -> list:
        if isinstance(query, ClauseElement):
            query, args = _compile(query)
        return await super().fetch(query, *args, timeout=timeout, record_class=record_class)

    async def execute(
        self,
        query: str | ClauseElement,
        *args: Any,
        timeout: float | None = None,  # noqa: ASYNC109
    ) -> str:
        if isinstance(query, ClauseElement):
            query, args = _compile(query)
        return await super().execute(query, *args, timeout=timeout)

    def cursor(
        self,
        query: str | ClauseElement,
        *args: Any,
        prefetch: int | None = None,
        timeout: float | None = None,
        record_class: type | None = None,
    ) -> Any:  # noqa: ANN401
        if isinstance(query, ClauseElement):
            query, args = _compile(query)
        return super().cursor(query, *args, prefetch=prefetch, timeout=timeout, record_class=record_class)
