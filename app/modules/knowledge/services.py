from app.core.config import get_settings
from app.integrations.embeddings.client import embed


class KnowledgeService:
    def __init__(self, repo):
        self.repo = repo

    async def search(self, query):
        vector = await embed(query)
        rows = await self.repo.search(vector, get_settings().embedding_min_similarity, get_settings().embedding_model)
        chunks = [{'source': chunk.source, 'title': chunk.title, 'content': chunk.content,
                   'similarity': round(float(similarity), 3)} for chunk, similarity in rows]
        return {'found': bool(chunks), 'chunks': chunks,
                'note': 'Sample factory policy; confirm real buyer approval.' if chunks else 'No relevant policy found.'}
