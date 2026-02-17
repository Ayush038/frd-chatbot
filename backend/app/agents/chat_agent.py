from app.agents.base_agent import BaseAgent
from app.services.llm_service import LLMService


class ChatAgent(BaseAgent):

    def __init__(self, llm: LLMService):
        self.llm = llm

    async def handle(self, message: str, history: list, context: dict) -> str:

        reason = context.get("orchestrator_reason", "")

        system_prompt = """
You are a conversational assistant inside a multi-agent system.

Your role:
- Answer the user's question clearly and helpfully
- Stay concise and natural
- If the conversation is about dress design,
  support the workflow without restarting it
- Do NOT initiate new workflows on your own
- If unsure, ask a clarifying question
"""

        if reason:
            system_prompt += f"\nRouting context: {reason}"

        return await self.llm.generate_response(
            message,
            history,
            system_prompt=system_prompt,
        )