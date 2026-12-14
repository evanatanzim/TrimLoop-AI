from app.modules.chat.prompts import SYSTEM_PROMPT
from app.modules.chat.tools import TOOLS, ToolRunner


class ChatService:
    def __init__(self, llm, materials, knowledge):
        self.llm = llm
        self.tools = ToolRunner(materials, knowledge)

    async def reply(self, request):
        return await self.llm.reply(SYSTEM_PROMPT, request.history, request.message, TOOLS, self.tools.run)
