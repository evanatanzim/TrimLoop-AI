from fastapi import APIRouter
from app.modules.knowledge.dependencies import KnowledgeServiceDep
from app.modules.knowledge.schemas import SearchRequest, SearchResponse
from app.modules.users.dependencies import CurrentUser

router = APIRouter(prefix='/knowledge', tags=['Knowledge'])


@router.post('/search', response_model=SearchResponse)
async def search(data: SearchRequest, service: KnowledgeServiceDep, user: CurrentUser):
    return await service.search(data.query)
