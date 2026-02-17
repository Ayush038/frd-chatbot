from fastapi import APIRouter, Request, HTTPException, Depends
from pydantic import BaseModel, Field
import uuid
import time

from app.api.dependencies.auth import get_current_user
from app.supabase.client import supabase

router = APIRouter()


# ------------------------------------------------
# REQUEST / RESPONSE MODELS
# ------------------------------------------------

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str


class ChatResponse(BaseModel):
    response: str
    design_complete: bool = False   # 🔥 NEW


# ------------------------------------------------
# MAIN CHAT ENDPOINT (JWT PROTECTED)
# ------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: Request,
    chat_request: ChatRequest,
    user_id: str = Depends(get_current_user),
):

    request_id = str(uuid.uuid4())
    start_time = time.time()

    print(
        f"[API] Incoming request {request_id} "
        f"| user={user_id} "
        f"| session={chat_request.session_id}"
    )

    manager = request.app.state.conversation_manager

    try:

        result = await manager.handle_message(
            chat_request.message,
            chat_request.session_id,
            user_id,
        )

        # --------------------------------------------
        # Support both return styles
        # --------------------------------------------

        if isinstance(result, dict):
            reply = result.get("response")
            design_complete = result.get("design_complete", False)
        else:
            reply = result
            design_complete = False

        duration = round((time.time() - start_time) * 1000, 2)
        print(f"[API] Completed {request_id} ({duration}ms)")

        return ChatResponse(
            response=reply,
            design_complete=design_complete,
        )

    except Exception as e:
        print(f"[API ERROR] {request_id}:", e)

        raise HTTPException(
            status_code=500,
            detail="Internal server error",
        )


# ------------------------------------------------
# GET USER SESSIONS
# ------------------------------------------------

@router.get("/sessions")
async def get_sessions(
    user_id: str = Depends(get_current_user),
):

    try:
        response = (
            supabase
            .table("sessions")
            .select("id, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        if not response or not response.data:
            return []

        return response.data

    except Exception as e:
        print("[SESSIONS ERROR]:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch sessions"
        )


# ------------------------------------------------
# CREATE NEW SESSION (EXPLICIT)
# ------------------------------------------------

@router.post("/sessions")
async def create_session(
    user_id: str = Depends(get_current_user),
):

    try:
        response = (
            supabase
            .table("sessions")
            .insert({"user_id": user_id})
            .execute()
        )

        if not response or not response.data:
            raise HTTPException(
                status_code=500,
                detail="Failed to create session"
            )

        print(f"[SESSION CREATED] user={user_id} id={response.data[0]['id']}")

        return response.data[0]

    except Exception as e:
        print("[CREATE SESSION ERROR]:", e)
        raise HTTPException(
            status_code=500,
            detail="Session creation failed"
        )


# ------------------------------------------------
# GET CHAT HISTORY (SECURE)
# ------------------------------------------------

@router.get("/chat-history/{session_id}")
async def get_chat_history(
    session_id: str,
    user_id: str = Depends(get_current_user),
):

    try:
        # 🔐 Verify session belongs to this user
        session_check = (
            supabase
            .table("sessions")
            .select("id")
            .eq("id", session_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if not session_check or not session_check.data:
            raise HTTPException(
                status_code=403,
                detail="Unauthorized access to session"
            )

        history = (
            supabase
            .table("chat_history")
            .select("user_msg, bot_msg")
            .eq("session_id", session_id)
            .order("created_at")
            .execute()
        )

        if not history:
            return []

        return history.data or []

    except HTTPException:
        raise

    except Exception as e:
        print("[CHAT HISTORY ERROR]:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch chat history"
        )


# ------------------------------------------------
# SIMPLE LLM TEST ENDPOINT (UNPROTECTED)
# ------------------------------------------------

@router.post("/test-chat")
async def test_chat(request: Request, message: dict):

    if "text" not in message:
        raise HTTPException(
            status_code=400,
            detail="Missing 'text' field",
        )

    llm = request.app.state.llm_service

    response = await llm.generate_response(
        message["text"],
        history=[],
    )

    return {"response": response}