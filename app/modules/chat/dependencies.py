from typing import Annotated
from fastapi import Depends
from app.integrations.llm.dependencies import LLMDep
from app.modules.materials.dependencies import MaterialServiceDep
from app.modules.knowledge.dependencies import KnowledgeServiceDep
from app.modules.chat.services import ChatService


def get_chat_service(llm: LLMDep, materials: MaterialServiceDep, knowledge: KnowledgeServiceDep):
    return ChatService(llm, materials, knowledge)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
