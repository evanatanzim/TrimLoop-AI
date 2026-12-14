import asyncio
from pathlib import Path
from app.core.config import get_settings
from app.db.session import session_factory, get_engine
from app.integrations.embeddings.client import embed
from app.modules.knowledge.models import KnowledgeChunk
from app.modules.knowledge.repositories import KnowledgeRepository


def split_document(text):
    title = 'Policy'
    lines = []
    sections = []
    for line in text.splitlines():
        if line.startswith('#'):
            if any(item.strip() for item in lines):
                sections.append((title, '\n'.join(lines).strip()))
            title = line.lstrip('#').strip()
            lines = []
        else:
            lines.append(line)
    if any(item.strip() for item in lines):
        sections.append((title, '\n'.join(lines).strip()))
    return [(heading, content[i:i + 1800]) for heading, content in sections for i in range(0, len(content), 1800)]


async def ingest():
    model = get_settings().embedding_model
    path = Path(__file__).resolve().parent.parent / 'knowledge'
    async with session_factory()() as session:
        repo = KnowledgeRepository(session)
        for file in sorted(path.glob('*.md')):
            sections = split_document(file.read_text(encoding='utf-8'))
            previous = await repo.by_source(file.name)
            if [(row.title, row.content, row.embedding_model) for row in previous] == [(title, text, model) for title, text in sections]:
                print('Unchanged:', file.name)
                continue
            rows = []
            for index, (title, text) in enumerate(sections):
                vector = await embed(title + '\n' + text, 'RETRIEVAL_DOCUMENT')
                rows.append(KnowledgeChunk(source=file.name, chunk_index=index, title=title, content=text, embedding_model=model, embedding=vector))
            await repo.replace_source(file.name, rows)
            print('Ingested:', file.name, len(rows), 'chunks')


async def main():
    try:
        await ingest()
    finally:
        await get_engine().dispose()


if __name__ == '__main__':
    asyncio.run(main())
