from app.services.llm_service import LLMService


class IntentClassifier:
    def __init__(self, llm: LLMService):
        self.llm = llm

    async def classify(self, message: str, history: list) -> dict:
        prompt = self._build_prompt(message)

        raw_response = await self.llm.generate_response(prompt, history=[])

        print("RAW CLASSIFIER OUTPUT:", raw_response)

        intent = self._parse_intent(raw_response)

        return {
            "intent": intent,
            "confidence": 0.8
        }

    def _parse_intent(self, text: str) -> str:
        text = text.upper()

        if "GENERAL_CHAT" in text or "A" in text:
            return "GENERAL_CHAT"

        if "DESIGN_GUIDE" in text or "B" in text:
            return "DESIGN_GUIDE"

        if "KNOWLEDGE_QUERY" in text or "C" in text:
            return "KNOWLEDGE_QUERY"

        if "SQL_QUERY" in text or "D" in text:
            return "SQL_QUERY"

        return "UNKNOWN"

    def _build_prompt(self, message: str) -> str:
        return f"""
    Classify the user's message.

    Choose ONE option and reply with ONLY the letter.

    A) GENERAL_CHAT — greetings, casual talk, small conversation

    B) DESIGN_GUIDE — asking for styling advice, outfit ideas,
    design suggestions, recommendations, or how to design a dress

    C) KNOWLEDGE_QUERY — asking factual questions about fabrics,
    materials, fashion knowledge, or explanations

    D) SQL_QUERY — searching or filtering products by price, color,
    category, or availability (keywords like: show me, list,
    under $, cheaper than, available dresses)

    E) UNKNOWN — unclear or nonsense input

    Reply with A, B, C, D, or E.

    User message: "{message}"

    Answer:
    """