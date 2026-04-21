from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    mode: str = Field(default='DEV', alias='MODE')
    docs_user: str = Field(default='admin', alias='DOCS_USER')
    docs_password: str = Field(default='admin', alias='DOCS_PASSWORD')
    jwt_secret_key: str = Field(default='change-me-super-secret', alias='JWT_SECRET_KEY')
    jwt_algorithm: str = Field(default='HS256', alias='JWT_ALGORITHM')
    jwt_access_token_expire_minutes: int = Field(default=30, alias='JWT_ACCESS_TOKEN_EXPIRE_MINUTES')
    database_path: str = Field(default='app.db', alias='DATABASE_PATH')

    def normalized_mode(self) -> str:
        mode = self.mode.upper().strip()
        if mode not in {'DEV', 'PROD'}:
            raise ValueError('MODE must be DEV or PROD')
        return mode


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.normalized_mode()
    return settings
