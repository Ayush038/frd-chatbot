from app.agents.sql_agent import SQLAgent
import asyncio
import time
from collections import defaultdict


class SessionMemory:

    MAX_HISTORY_LENGTH = 50
    DESIGN_SESSION_TTL = 60 * 30  # 30 minutes inactivity

    def __init__(self):
        # Keyed by: (user_id, session_id)
        self.sessions = {}
        self.design_sessions = {}

        # Map (user_id, session_id) → DB session_id
        # Now frontend session_id == DB session_id
        self._db_session_map = {}

        # Per-session locks
        self._locks = defaultdict(asyncio.Lock)

        self.sql_agent = SQLAgent()

    # ------------------------------------------------
    # INTERNAL HELPERS
    # ------------------------------------------------

    def _key(self, session_id: str, user_id: str):
        return (user_id, session_id)

    # ------------------------------------------------
    # SESSION BOOTSTRAP (NO AUTO-CREATION)
    # ------------------------------------------------

    async def _ensure_session_exists(
        self,
        session_id: str,
        user_id: str,
    ) -> str:

        key = self._key(session_id, user_id)

        # Already mapped → return
        if key in self._db_session_map:
            return self._db_session_map[key]

        # 🔥 IMPORTANT:
        # Do NOT create new DB session.
        # Verify session already exists.
        exists = await self.sql_agent.get_session(session_id)

        if not exists:
            raise RuntimeError(
                f"Session {session_id} does not exist in DB"
            )

        # Map frontend session_id directly to DB session_id
        self._db_session_map[key] = session_id

        return session_id

    # ------------------------------------------------
    # CHAT MEMORY
    # ------------------------------------------------

    async def get_history(self, session_id: str, user_id: str):

        key = self._key(session_id, user_id)

        async with self._locks[key]:

            db_session_id = await self._ensure_session_exists(
                session_id,
                user_id,
            )

            if key not in self.sessions:
                history = await self.sql_agent.get_chat_history(
                    db_session_id
                )
                self.sessions[key] = history or []

            return self.sessions[key]

    async def add_message(
        self,
        session_id: str,
        user_id: str,
        user_msg: str,
        bot_msg: str,
    ):

        key = self._key(session_id, user_id)

        async with self._locks[key]:

            db_session_id = await self._ensure_session_exists(
                session_id,
                user_id,
            )

            entry = {
                "user": user_msg,
                "bot": bot_msg,
            }

            if key not in self.sessions:
                self.sessions[key] = []

            self.sessions[key].append(entry)

            if len(self.sessions[key]) > self.MAX_HISTORY_LENGTH:
                self.sessions[key] = self.sessions[key][
                    -self.MAX_HISTORY_LENGTH:
                ]

        # Persist outside lock
        await self.sql_agent.save_chat_message(
            db_session_id,
            user_msg,
            bot_msg,
        )

    # ------------------------------------------------
    # DESIGN SESSION MEMORY
    # ------------------------------------------------

    async def get_design_session(
        self,
        session_id: str,
        user_id: str,
    ):

        key = self._key(session_id, user_id)

        async with self._locks[key]:

            session = self.design_sessions.get(key)

            if not session:
                return None

            now = time.time()
            last_active = session.get("_last_active", now)

            if now - last_active > self.DESIGN_SESSION_TTL:
                self.design_sessions.pop(key, None)
                return None

            session["_last_active"] = now
            return session

    async def save_design_session(
        self,
        session_id: str,
        user_id: str,
        session: dict,
    ):

        key = self._key(session_id, user_id)

        async with self._locks[key]:

            session["_last_active"] = time.time()
            session["_workflow"] = "design"

            self.design_sessions[key] = session

    async def clear_design_session(
        self,
        session_id: str,
        user_id: str,
    ):

        key = self._key(session_id, user_id)

        async with self._locks[key]:
            self.design_sessions.pop(key, None)

    # ------------------------------------------------
    # CLEANUP
    # ------------------------------------------------

    async def clear_session_cache(
        self,
        session_id: str,
        user_id: str,
    ):

        key = self._key(session_id, user_id)

        async with self._locks[key]:

            self.sessions.pop(key, None)
            self.design_sessions.pop(key, None)
            self._db_session_map.pop(key, None)

    # ------------------------------------------------
    # DEBUG
    # ------------------------------------------------

    def active_design_sessions(self) -> int:
        return len(self.design_sessions)