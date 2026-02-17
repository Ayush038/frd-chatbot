from app.services.llm_service import LLMService
from app.memory.session_memory import SessionMemory
from app.agents.chat_agent import ChatAgent
from app.agents.design_agent import DesignAgent
from app.agents.text_to_sql_agent import TextToSQLAgent
from app.rag.rag_agent import RAGAgent
from app.nlu.nlu_service import NLUService


class ConversationManager:
    """
    NLU-driven multi-agent orchestrator.
    Supports multi-session conversations per authenticated user.
    """

    def __init__(self, llm: LLMService):
        self.llm = llm
        self.memory = SessionMemory()
        self.nlu = NLUService(llm)

        self.agents = {
            "chat": ChatAgent(llm),
            "design": DesignAgent(llm),
        }

        self.sql_agent = TextToSQLAgent()
        self.rag_agent = RAGAgent()

    # ------------------------------------------------
    # INTENT → AGENT ROUTING
    # ------------------------------------------------

    def _route_intent(self, intent: str, design_active: bool) -> str:

        if intent == "design_start":
            return "design"

        if intent == "design_answer" and design_active:
            return "design"

        if intent == "sql_query":
            return "sql"

        if intent == "rag_query":
            return "rag"

        if intent == "small_talk":
            return "chat"

        return "design" if design_active else "chat"

    # ------------------------------------------------
    # MAIN ENTRY
    # ------------------------------------------------

    async def handle_message(
        self,
        message: str,
        session_id: str,
        user_id: str,
    ):

        design_complete = False

        # Ensure DB session exists
        db_session_id = await self.memory._ensure_session_exists(
            session_id,
            user_id,
        )

        history = await self.memory.get_history(
            session_id,
            user_id,
        )

        design_session = await self.memory.get_design_session(
            session_id,
            user_id,
        )

        design_active = design_session is not None

        # ------------------------------
        # NLU ANALYSIS
        # ------------------------------

        nlu_result = await self.nlu.analyze(
            message,
            design_active=design_active,
        )

        print("NLU:", nlu_result)

        agent_choice = self._route_intent(
            nlu_result["intent"],
            design_active,
        )

        # ------------------------------
        # DESIGN AGENT
        # ------------------------------

        if agent_choice == "design":

            agent = self.agents["design"]

            response, updated_session = await agent.handle(
                message,
                history,
                {"design_session": design_session},
            )

            # 🎯 DESIGN FINISHED
            if updated_session is None:

                # 🔥 FIXED: save slots directly
                if design_session and "slots" in design_session:
                    await self.memory.sql_agent.save_design(
                        db_session_id,
                        design_session["slots"],
                    )

                await self.memory.clear_design_session(
                    session_id,
                    user_id,
                )

                design_complete = True

            else:
                await self.memory.save_design_session(
                    session_id,
                    user_id,
                    updated_session,
                )

        # ------------------------------
        # SQL AGENT
        # ------------------------------

        elif agent_choice == "sql":

            try:
                sql_result = await self.sql_agent.run(message)

                if "error" in sql_result:
                    response = await self.rag_agent.run(message)

                elif not sql_result.get("data"):
                    response = (
                        "I don’t see any stored dress designs yet. "
                        "Once you complete a design, I can save and show it here."
                    )

                else:
                    response = await self._format_sql_response(
                        message,
                        sql_result,
                    )

            except Exception as e:
                print("SQL exception → fallback to RAG:", e)
                response = await self.rag_agent.run(message)

        # ------------------------------
        # RAG AGENT
        # ------------------------------

        elif agent_choice == "rag":

            try:
                response = await self.rag_agent.run(message)

            except Exception as e:
                print("RAG error → fallback to chat:", e)

                agent = self.agents["chat"]
                response = await agent.handle(
                    message,
                    history,
                    {"orchestrator_reason": "rag failure"},
                )

        # ------------------------------
        # CHAT AGENT
        # ------------------------------

        else:

            agent = self.agents["chat"]

            response = await agent.handle(
                message,
                history,
                {"orchestrator_reason": "nlu routing"},
            )

        # ------------------------------
        # MEMORY WRITE
        # ------------------------------

        await self.memory.add_message(
            session_id,
            user_id,
            message,
            response,
        )

        return {
            "response": response,
            "design_complete": design_complete,
        }

    # ------------------------------------------------
    # SQL RESPONSE FORMATTER
    # ------------------------------------------------

    async def _format_sql_response(
        self,
        user_message: str,
        sql_result: dict,
    ) -> str:

        data = sql_result.get("data", [])

        prompt = f"""
User asked:
{user_message}

Database returned:
{data}

Explain this result briefly in natural conversational language.
Focus ONLY on clothing and design information.
Do not mention system tables or internal database structure.
"""

        explanation = await self.llm.generate_response(
            message=prompt,
            history=[],
        )

        return explanation