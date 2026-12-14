import asyncio
import httpx
from app.core.config import get_settings


async def main():
    settings = get_settings()
    async with httpx.AsyncClient(timeout=30) as client:
        page = None
        while True:
            response = await client.get('https://generativelanguage.googleapis.com/v1beta/models',
                headers={'x-goog-api-key': settings.gemini_api_key.get_secret_value()},
                params={'pageToken': page} if page else {})
            if response.is_error:
                print('Model list failed with status', response.status_code)
                return
            data = response.json()
            for model in data.get('models', []):
                print(model['name'], ', '.join(model.get('supportedGenerationMethods', [])))
            page = data.get('nextPageToken')
            if not page:
                break


if __name__ == '__main__':
    asyncio.run(main())
