from app.agents.base_agent import BaseAgent
from app.services.llm_service import LLMService
import time
import re


class DesignAgent(BaseAgent):

    SLOTS = [
        "occasion",
        "style",
        "color",
        "fabric",
        "budget",
    ]

    USD_TO_INR = 83  # Fixed MVP conversion rate

    def __init__(self, llm: LLMService):
        self.llm = llm

    # ------------------------------------------------
    # MAIN HANDLER (FIXED FLOW)
    # ------------------------------------------------

    async def handle(self, message: str, history: list, context: dict):

        session = context.get("design_session")

        # ---------------------------
        # INIT SESSION
        # ---------------------------

        if session is None:
            session = self._init_session()

        # ---------------------------
        # ALWAYS EXTRACT FIRST
        # ---------------------------

        extracted = await self._extract_slots(
            message,
            session,
        )

        self._merge_slots(session, extracted)

        # Mark workflow started
        if not session["started"]:
            session["started"] = True

        # ---------------------------
        # COMPLETION CHECK
        # ---------------------------

        if self._is_complete(session):

            recommendation = await self._generate_recommendation(
                session["slots"]
            )

            return recommendation, None

        # ---------------------------
        # ASK NEXT MISSING SLOT
        # ---------------------------

        question = await self._ask_next_question(
            session,
            history,
        )

        return question, session

    # ------------------------------------------------
    # SESSION INIT
    # ------------------------------------------------

    def _init_session(self):

        return {
            "started": False,
            "slots": {slot: None for slot in self.SLOTS},
            "meta": {
                "created_at": time.time()
            }
        }

    # ------------------------------------------------
    # BUDGET PARSER (INR NORMALIZATION)
    # ------------------------------------------------

    def _parse_budget_to_inr(self, text: str):

        if not text:
            return None

        text = text.lower()
        number_match = re.search(r"\d+", text)

        if not number_match:
            return text

        amount = int(number_match.group())

        # Convert USD → INR
        if any(x in text for x in ["$", "usd", "dollar"]):
            amount = amount * self.USD_TO_INR

        return f"{amount} INR"

    # ------------------------------------------------
    # SLOT NORMALIZATION
    # ------------------------------------------------

    def _normalize_value(self, slot: str, value: str):

        if not isinstance(value, str):
            return value

        value = value.strip().lower()

        if not value:
            return None

        # Reject vague colors
        if slot == "color":
            vague = [
                "cool vibes",
                "nice color",
                "any color",
                "something nice",
            ]
            if value in vague:
                return None

        if slot == "budget":
            return self._parse_budget_to_inr(value)

        return value

    # ------------------------------------------------
    # SLOT EXTRACTION
    # ------------------------------------------------

    async def _extract_slots(self, message: str, session: dict):

        prompt = f"""
Extract dress preferences from the user message.

Allowed slots:
{self.SLOTS}

Current known values:
{session["slots"]}

Return ONLY JSON:

{{
  "occasion": string|null,
  "style": string|null,
  "color": string|null,
  "fabric": string|null,
  "budget": string|null
}}

User message:
"{message}"
"""

        parsed = await self.llm.extract_json(prompt)

        if not isinstance(parsed, dict):
            return {}

        cleaned = {}

        for slot in self.SLOTS:

            value = parsed.get(slot)

            if value is None:
                continue

            normalized = self._normalize_value(slot, value)

            if normalized is not None:
                cleaned[slot] = normalized

        return cleaned

    # ------------------------------------------------
    # SLOT MERGE
    # ------------------------------------------------

    def _merge_slots(self, session: dict, extracted: dict):

        for slot, value in extracted.items():
            session["slots"][slot] = value

    # ------------------------------------------------
    # NEXT QUESTION (ONLY FOR MISSING SLOTS)
    # ------------------------------------------------

    async def _ask_next_question(
        self,
        session: dict,
        history: list,
    ) -> str:

        filled = {
            k: v for k, v in session["slots"].items()
            if v is not None
        }

        missing = [
            slot for slot in self.SLOTS
            if session["slots"][slot] is None
        ]

        prompt = f"""
You are guiding a user through dress design.

Known preferences:
{filled}

Missing slots:
{missing}

Ask ONE short natural conversational question
to gather the next missing piece of information.

Be friendly and concise.
Do NOT repeat already collected data.
"""

        return await self.llm.generate_response(
            prompt,
            history,
            system_prompt=(
                "You are a practical fashion assistant. "
                "Ask clear and concise questions."
            ),
        )

    # ------------------------------------------------
    # COMPLETION CHECK
    # ------------------------------------------------

    def _is_complete(self, session: dict) -> bool:

        return all(
            session["slots"][slot] is not None
            for slot in self.SLOTS
        )

    # ------------------------------------------------
    # FINAL RECOMMENDATION
    # ------------------------------------------------

    async def _generate_recommendation(
        self,
        data: dict,
    ) -> str:

        budget = (data.get("budget") or "").lower()
        constraints = ""

        if any(x in budget for x in ["1000", "low", "cheap", "budget"]):
            constraints = """
User has a LOW budget.
Avoid luxury fabrics and designer brands.
Recommend affordable and practical materials.
"""

        elif any(x in budget for x in ["medium", "mid"]):
            constraints = """
User has a MEDIUM budget.
Balance affordability and quality.
Avoid luxury branding.
"""

        prompt = f"""
Create a realistic dress recommendation.

User preferences:
{data}

Constraints:
{constraints}

Instructions:
- Keep it concise (4–6 sentences max)
- Be realistic about cost
- Avoid exaggerated language
"""

        return await self.llm.generate_response(
            prompt,
            [],
            system_prompt=(
                "You are a practical fashion stylist. "
                "Be realistic, grounded, and helpful."
            ),
        )