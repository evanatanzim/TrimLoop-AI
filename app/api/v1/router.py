from fastapi import APIRouter
from app.modules.users.controllers import router as auth_router
from app.modules.materials.controllers import router as materials_router
from app.modules.chat.controllers import router as chat_router
from app.modules.knowledge.controllers import router as knowledge_router
from app.db.session import SessionDep
from sqlalchemy import text

router = APIRouter(prefix='/api/v1')
router.include_router(auth_router)
router.include_router(materials_router)
router.include_router(chat_router)
router.include_router(knowledge_router)


@router.get('/health', tags=['Health'])
async def health(session: SessionDep):
    await session.execute(text('SELECT 1'))
    return {'status': 'ok', 'database': 'connected'}
