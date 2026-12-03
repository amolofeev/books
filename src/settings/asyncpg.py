from pydantic_settings import BaseSettings, SettingsConfigDict


class AsyncpgSqlaConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ASYNCPG_", env_file=".env", extra="ignore")
    DSN: str
    CONNECTION_TIMEOUT: float
    MIN_POOL_SIZE: int
    MAX_POOL_SIZE: int
    POOL_TIMEOUT: float
