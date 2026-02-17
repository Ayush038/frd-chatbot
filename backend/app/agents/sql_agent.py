from app.supabase.client import supabase
import time
import uuid


class SQLAgent:

    DEFAULT_ANON_USER = "anonymous"

    # ------------------------------------------------
    # INTERNAL EXECUTION WRAPPER
    # ------------------------------------------------

    async def _execute(self, label: str, fn):

        start = time.time()

        try:
            result = fn()

            duration = round((time.time() - start) * 1000, 2)
            print(f"[SQL] {label} ({duration}ms)")

            return result

        except Exception as e:
            print(f"[SQL ERROR] {label}:", e)
            return None

    # ------------------------------------------------
    # SESSION MANAGEMENT
    # ------------------------------------------------

    async def create_session(self, user_id: str | None = None):
        """
        Creates a DB session row and returns real DB session ID.

        user_id:
        - future authenticated user → real user ID
        - pre-auth usage → anonymous fallback
        """

        if not user_id:
            user_id = self.DEFAULT_ANON_USER

        payload = {
            "user_id": user_id
        }

        response = await self._execute(
            "create_session",
            lambda: supabase
            .table("sessions")
            .insert(payload)
            .execute()
        )

        if not response or not response.data:
            print("[SQL ERROR] create_session returned empty response")
            return None

        session_id = response.data[0]["id"]

        print(f"[SQL] Created session: {session_id} (user={user_id})")

        return session_id

    async def get_session(self, session_id: str):

        if not session_id:
            return None

        response = await self._execute(
            "get_session",
            lambda: supabase
            .table("sessions")
            .select("id")
            .eq("id", session_id)
            .limit(1)
            .execute()
        )

        return response and response.data

    # ------------------------------------------------
    # DESIGN STORAGE
    # ------------------------------------------------

    async def save_design(self, session_id: str, design_data: dict):

        if not isinstance(design_data, dict):
            raise ValueError("design_data must be a dict")

        payload = {
            "session_id": session_id,
            **design_data
        }

        response = await self._execute(
            "save_design",
            lambda: supabase
            .table("dress_designs")
            .insert(payload)
            .execute()
        )

        if not response or not response.data:
            return None

        await self.log_event(session_id, "design_completed")

        return response.data[0]

    async def get_designs(self, session_id: str):

        response = await self._execute(
            "get_designs",
            lambda: supabase
            .table("dress_designs")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at")
            .execute()
        )

        return response.data if response else []

    async def get_latest_design(self, session_id: str):

        response = await self._execute(
            "get_latest_design",
            lambda: supabase
            .table("dress_designs")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )

        return response.data[0] if response and response.data else None

    # ------------------------------------------------
    # CHAT HISTORY
    # ------------------------------------------------

    async def save_chat_message(
        self,
        session_id: str,
        user_msg: str,
        bot_msg: str
    ):

        await self._execute(
            "save_chat_message",
            lambda: supabase.table("chat_history").insert({
                "session_id": session_id,
                "user_msg": user_msg,
                "bot_msg": bot_msg
            }).execute()
        )

    async def get_chat_history(self, session_id: str):

        response = await self._execute(
            "get_chat_history",
            lambda: supabase
            .table("chat_history")
            .select("user_msg, bot_msg")
            .eq("session_id", session_id)
            .order("created_at")
            .execute()
        )

        if not response:
            return []

        return [
            {"user": row["user_msg"], "bot": row["bot_msg"]}
            for row in (response.data or [])
        ]

    # ------------------------------------------------
    # ANALYTICS / EVENTS
    # ------------------------------------------------

    async def log_event(self, session_id: str, event_type: str):

        await self._execute(
            "log_event",
            lambda: supabase.table("analytics_events").insert({
                "session_id": session_id,
                "event_type": event_type
            }).execute()
        )

    # ------------------------------------------------
    # SQL TOOL EXECUTION
    # ------------------------------------------------

    async def run_raw_query(self, query: str):

        print("[SQL RAW QUERY]", query)

        response = await self._execute(
            "run_raw_query",
            lambda: supabase.rpc("run_sql", {"query": query}).execute()
        )

        if not response:
            return []

        return response.data or []