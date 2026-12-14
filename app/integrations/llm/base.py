from typing import Protocol


class LLMProvider(Protocol):
    async def reply(self, system, history, message, declarations, run_tool): ...
