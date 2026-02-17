from app.services.llm_service import LLMService
import json


class EntityExtractor:
    def __init__(self, llm: LLMService):
        self.llm = llm

    async def extract(self, message: str) -> dict:
        prompt = self._build_prompt(message)

        raw_response = await self.llm.generate_response(prompt, history=[])

        try:
            return json.loads(raw_response)
        except Exception:
            return {}

    def _build_prompt(self, message: str) -> str:
        return f"""
Extract relevant entities from the user's message related to dress design.

Possible entities:
- dress_type
- fabric
- color
- occasion
- body_type
- budget

Return ONLY JSON. If none found, return an empty JSON object {{}}.

User message:
"{message}"
"""