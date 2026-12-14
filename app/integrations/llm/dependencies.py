from functools import lru_cache
from typing import Annotated
from fastapi import Depends
from app.core.config import get_settings
from app.integrations.llm.base import LLMProvider
from app.integrations.llm.gemini import GeminiProvider


@lru_cache
def get_llm():
    settings = get_settings()
    return GeminiProvider(settings.gemini_api_key.get_secret_value(), settings.llm_model)


LLMDep = Annotated[LLMProvider, Depends(get_llm)]
