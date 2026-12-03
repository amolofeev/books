from pydantic_settings import BaseSettings, SettingsConfigDict


class FilePathStorageConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FP_STORAGE_", env_file=".env", extra="ignore")
    ROOT: str
