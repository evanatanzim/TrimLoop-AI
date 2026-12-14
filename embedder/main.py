from contextlib import asynccontextmanager
from typing import Literal
from hmac import compare_digest
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from app.integrations.embeddings.client import google_embed
from app.core.errors import Unavailable


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    gemini_api_key: SecretStr
    embedding_token: SecretStr
    embedding_model: str = 'gemini-embedding-001'


@asynccontextmanager
async def lifespan(app):
    settings = Settings()
    if not settings.gemini_api_key.get_secret_value().strip() or len(settings.embedding_token.get_secret_value()) < 32:
        raise RuntimeError('Embedding key or token is missing')
    app.state.settings = settings
    yield


app = FastAPI(title='TrimLoop embedding service', lifespan=lifespan, docs_url=None, redoc_url=None)


class EmbedRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)
    task: Literal['RETRIEVAL_QUERY', 'RETRIEVAL_DOCUMENT'] = 'RETRIEVAL_QUERY'


@app.get('/health')
async def health():
    return {'status': 'ok'}


@app.post('/embed')
async def embed(data: EmbedRequest, authorization: str = Header(default='')):
    settings = app.state.settings
    if not compare_digest(authorization.encode(), ('Bearer ' + settings.embedding_token.get_secret_value()).encode()):
        raise HTTPException(401, 'Invalid embedding token')
    try:
        values = await google_embed(data.text, data.task, settings.embedding_model, settings.gemini_api_key.get_secret_value())
    except Unavailable:
        raise HTTPException(503, 'Embedding provider unavailable') from None
    return {'embedding': values}
