from sqlalchemy import select, delete
from app.modules.knowledge.models import KnowledgeChunk


class KnowledgeRepository:
    def __init__(self, session):
        self.session = session

    async def search(self, vector, minimum, model, limit=3):
        distance = KnowledgeChunk.embedding.cosine_distance(vector)
        stmt = select(KnowledgeChunk, (1 - distance).label('similarity')).where(
            distance <= 1 - minimum, KnowledgeChunk.embedding_model == model).order_by(distance).limit(limit)
        return (await self.session.execute(stmt)).all()

    async def by_source(self, source):
        stmt = select(KnowledgeChunk).where(KnowledgeChunk.source == source).order_by(KnowledgeChunk.chunk_index)
        return (await self.session.scalars(stmt)).all()

    async def replace_source(self, source, chunks):
        await self.session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.source == source))
        self.session.add_all(chunks)
        await self.session.commit()
