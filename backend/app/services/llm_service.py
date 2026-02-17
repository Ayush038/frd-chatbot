import os
import json
import asyncio
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()


class LLMService:

    MAX_RETRIES = 3
    RETRY_DELAY = 1.0

    VALID_AGENTS = {"chat", "design", "sql", "rag"}

    def __init__(self):

        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise RuntimeError("OPENAI_API_KEY missing in .env")

        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.client = AsyncOpenAI(api_key=api_key)

        print(f"OpenAI LLM initialized ({self.model})")

    # ------------------------------------------------
    # SAFE OPENAI CALL WRAPPER
    # ------------------------------------------------

    async def _safe_chat_call(self, **kwargs):

        for attempt in range(self.MAX_RETRIES):
            try:
                return await self.client.chat.completions.create(**kwargs)

            except Exception as e:
                if attempt == self.MAX_RETRIES - 1:
                    raise e

                await asyncio.sleep(self.RETRY_DELAY)

    # ------------------------------------------------
    # STANDARD CHAT
    # ------------------------------------------------

    async def generate_response(
        self,
        message: str,
        history: list,
        system_prompt: str | None = None,
    ) -> str:

        messages = self._build_chat_messages(
            message,
            history,
            system_prompt,
        )

        response = await self._safe_chat_call(
            model=self.model,
            messages=messages,
            temperature=0.7,
        )

        return response.choices[0].message.content.strip()

    # ------------------------------------------------
    # ORCHESTRATION DECISION
    # ------------------------------------------------

    async def decide_next_action(
        self,
        message: str,
        history: list,
        design_session: dict | None = None,
    ) -> dict:

        workflow_context = ""

        if design_session is not None:
            workflow_context = f"""
ACTIVE DESIGN WORKFLOW:

Current collected preferences:
{design_session.get("data", {})}

If the user continues design discussion → choose "design".
If the user asks unrelated questions → choose "chat".
DO NOT terminate the workflow unless design is complete.
"""

        system_prompt = f"""
You are a routing controller for a clothing AI assistant.

Available agents:

- sql → structured database queries
- rag → fashion knowledge explanations
- design → active dress design workflow
- chat → general conversation

STRICT ROUTING HIERARCHY:

1. If design workflow active → prefer "design"
2. Structured database query → "sql"
3. Knowledge/explanation → "rag"
4. Otherwise → "chat"

Domain rules:

If query is NOT about clothing/fashion:
→ agent="chat"
→ domain_allowed=false

If query IS clothing-related:
→ domain_allowed=true

{workflow_context}

Respond ONLY with valid JSON:

{{
  "agent": "chat|design|sql|rag",
  "domain_allowed": true|false,
  "reason": "short explanation"
}}
"""

        messages = [{"role": "system", "content": system_prompt}]

        for turn in history[-5:]:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["bot"]})

        messages.append({"role": "user", "content": message})

        response = await self._safe_chat_call(
            model=self.model,
            messages=messages,
            temperature=0,
        )

        text = response.choices[0].message.content.strip()

        decision = self._safe_json_parse(text)

        # 🔥 Routing fallback handled here (NOT in parser)
        if not decision:
            return {
                "agent": "chat",
                "domain_allowed": False,
                "reason": "fallback due to parsing error",
            }

        if decision.get("agent") not in self.VALID_AGENTS:
            decision["agent"] = "chat"

        if "domain_allowed" not in decision:
            decision["domain_allowed"] = False

        return decision

    # ------------------------------------------------
    # JSON EXTRACTION HELPER
    # ------------------------------------------------

    async def extract_json(self, prompt: str) -> dict:

        response = await self._safe_chat_call(
            model=self.model,
            messages=[
                {"role": "system", "content": "Return ONLY valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )

        text = response.choices[0].message.content.strip()

        parsed = self._safe_json_parse(text)

        print("RAW JSON OUTPUT:", parsed)

        return parsed

    # ------------------------------------------------
    # GENERIC SAFE JSON PARSER
    # ------------------------------------------------

    def _safe_json_parse(self, text: str) -> dict:

        try:
            start = text.find("{")
            end = text.rfind("}") + 1

            if start == -1 or end == 0:
                raise ValueError("No JSON found")

            json_text = text[start:end]

            return json.loads(json_text)

        except Exception as e:

            print("\n⚠️ JSON PARSE ERROR")
            print("RAW MODEL OUTPUT:")
            print(text)
            print("ERROR:", e)
            print()

            return {}

    # ------------------------------------------------
    # MESSAGE BUILDER
    # ------------------------------------------------

    def _build_chat_messages(
        self,
        message: str,
        history: list,
        system_prompt: str | None = None,
    ):

        messages = [
            {
                "role": "system",
                "content": system_prompt
                or "You are a helpful conversational assistant.",
            }
        ]

        for turn in history[-5:]:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["bot"]})

        messages.append({"role": "user", "content": message})

        return messages