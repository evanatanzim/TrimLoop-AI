from fastapi import APIRouter
from app.modules.chat.dependencies import ChatServiceDep
from app.modules.chat.schemas import ChatRequest, ChatResponse
from app.modules.users.dependencies import CurrentUser

router = APIRouter(prefix='/chat', tags=['Assistant'])


@router.post('', response_model=ChatResponse)
async def chat(data: ChatRequest, service: ChatServiceDep, user: CurrentUser):
    return await service.reply(data)
