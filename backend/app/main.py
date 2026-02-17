from fastapi import FastAPI
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat_routes import router as chat_router
from app.api.auth_routes import router as auth_router
from app.services.llm_service import LLMService
from app.orchestrator.conversation_manager import ConversationManager
from app.services.mongo_service import mongo


# -------------------------
# APP LIFECYCLE
# -------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    load_dotenv()

    print("Initializing services...")

    try:
        llm = LLMService()
        app.state.llm_service = llm
        app.state.conversation_manager = ConversationManager(llm)
        app.state.mongo = mongo.db

        print("Services initialized successfully")

    except Exception as e:
        print("Startup failed:", e)
        raise

    yield

    print("Shutting down FRD Chatbot...")


# -------------------------
# FASTAPI APP
# -------------------------

app = FastAPI(
    title="FRD Chatbot API",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/api")
app.include_router(auth_router)


@app.get("/")
def health_check():
    return {"status": "FRD Chatbot running"}