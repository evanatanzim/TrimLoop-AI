import httpx
from app.core.config import get_settings
from app.core.errors import Unavailable

DIMENSION = 768
BASE_URL = 'https://generativelanguage.googleapis.com/v1beta/models/'


def model_name(name):
    return name.removeprefix('models/')


async def google_embed(text, task, model, api_key):
    name = model_name(model)
    body = {'model': 'models/' + name, 'content': {'parts': [{'text': text}]},
            'taskType': task, 'outputDimensionality': DIMENSION}
    try:
        async with httpx.AsyncClient(timeout=40) as client:
            response = await client.post(BASE_URL + name + ':embedContent', json=body,
                                         headers={'x-goog-api-key': api_key})
            response.raise_for_status()
            values = response.json()['embedding']['values']
        if len(values) != DIMENSION:
            raise ValueError('Unexpected embedding dimension')
        return values
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        raise Unavailable('Embedding service unavailable') from None


async def embed(text, task='RETRIEVAL_QUERY'):
    settings = get_settings()
    if not settings.embedding_url:
        return await google_embed(text, task, settings.embedding_model, settings.gemini_api_key.get_secret_value())
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(settings.embedding_url.rstrip('/') + '/embed',
                                         json={'text': text, 'task': task},
                                         headers={'Authorization': 'Bearer ' + settings.embedding_token.get_secret_value()})
            response.raise_for_status()
            values = response.json()['embedding']
        if len(values) != DIMENSION:
            raise ValueError('Unexpected embedding dimension')
        return values
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        raise Unavailable('Embedding service unavailable') from None
