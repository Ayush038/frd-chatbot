from app.services.llm_service import LLMService


class NLUService:

    INTENTS = [
        "design_start",
        "design_answer",
        "sql_query",
        "rag_query",
        "small_talk",
        "unknown"
    ]

    ENTITY_FIELDS = [
        "occasion",
        "fabric",
        "color",
        "style",
        "budget",
        "sleeves",
        "body_type"
    ]

    def __init__(self, llm: LLMService):
        self.llm = llm

    async def analyze(self, message: str, design_active: bool):

        prompt = f"""
You are a strict JSON NLU classifier for a fashion chatbot.

Your job:

1. Detect user intent
2. Extract entities
3. Identify if message is fashion-related

Rules:

- Respond ONLY with valid JSON
- No explanations
- No extra text
- No markdown
- JSON must match schema exactly

Intent rules:

design_start → user begins designing a dress
design_answer → user answers a design question
sql_query → user asks to view/search stored items
rag_query → user asks for fashion knowledge
small_talk → greetings/jokes/general chat
unknown → unclear intent

Entity fields:

{self.ENTITY_FIELDS}

Examples:

User: "I want to design a dress"
Output:
{{
  "intent": "design_start",
  "entities": {{}},
  "domain": "fashion",
  "confidence": 0.95
}}

User: "velvet fabric"
Output:
{{
  "intent": "design_answer",
  "entities": {{"fabric": "velvet"}},
  "domain": "fashion",
  "confidence": 0.9
}}

User: "tell me a joke"
Output:
{{
  "intent": "small_talk",
  "entities": {{}},
  "domain": "general",
  "confidence": 0.9
}}

Now classify:

User: "{message}"
Design active: {design_active}
"""

        result = await self.llm.extract_json(prompt)

        # Debug print (temporary — keep during testing)
        print("RAW NLU:", result)

        if not isinstance(result, dict):
            return self._fallback()

        return self._validate(result)

    def _fallback(self):
        return {
            "intent": "unknown",
            "entities": {},
            "domain": "general",
            "confidence": 0.0
        }

    def _validate(self, data: dict):

        intent = data.get("intent", "unknown")

        if intent not in self.INTENTS:
            intent = "unknown"

        entities = data.get("entities", {})

        if not isinstance(entities, dict):
            entities = {}

        entities = {
            k: v for k, v in entities.items()
            if k in self.ENTITY_FIELDS
        }

        domain = data.get("domain", "general")

        try:
            confidence = float(data.get("confidence", 0))
        except:
            confidence = 0.0

        return {
            "intent": intent,
            "entities": entities,
            "domain": domain,
            "confidence": confidence
        }