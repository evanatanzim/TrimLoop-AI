from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.routing import Route
from app.core.config import get_settings
from app.core.errors import register_handlers
from app.db.session import get_engine
from app.api.v1.router import router
from app.mcp.server import mcp
from app.mcp.auth import AdminMCP

mcp_http = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app):
    get_settings()
    async with mcp.session_manager.run():
        try:
            yield
        finally:
            await get_engine().dispose()


app = FastAPI(title='TrimLoop AI', version='0.1.0', lifespan=lifespan)
register_handlers(app)
app.include_router(router)
app.router.routes.append(Route('/mcp', endpoint=AdminMCP(mcp_http)))

frontend = Path(__file__).resolve().parent.parent / 'frontend'
app.mount('/static', StaticFiles(directory=frontend), name='static')


@app.get('/', include_in_schema=False)
async def home():
    return FileResponse(frontend / 'index.html')
