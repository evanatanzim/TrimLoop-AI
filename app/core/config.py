from functools import lru_cache
from pydantic import SecretStr, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str
    jwt_secret: SecretStr
    gemini_api_key: SecretStr
    llm_model: str = 'gemini-3.5-flash-lite'
    embedding_model: str = 'gemini-embedding-001'
    embedding_url: str = ''
    embedding_token: SecretStr
    embedding_min_similarity: float = Field(default=0.55, ge=0, le=1)
    admin_email: str = ''
    admin_password: SecretStr = SecretStr('')

    @field_validator('jwt_secret', 'embedding_token')
    @classmethod
    def check_secret(cls, value):
        if len(value.get_secret_value().strip()) < 32:
            raise ValueError('Secret must contain at least 32 characters')
        return value

    @field_validator('gemini_api_key')
    @classmethod
    def check_key(cls, value):
        if not value.get_secret_value().strip():
            raise ValueError('Gemini API key is required')
        return value

    @field_validator('database_url')
    @classmethod
    def normalize_url(cls, value):
        for prefix in ('postgres://', 'postgresql://'):
            if value.startswith(prefix):
                value = 'postgresql+asyncpg://' + value[len(prefix):]
        if not value.startswith('postgresql+asyncpg://'):
            raise ValueError('A PostgreSQL asyncpg URL is required')
        return value.replace('sslmode=require', 'ssl=require')


@lru_cache
def get_settings():
    return Settings()
