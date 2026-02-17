from fastapi import APIRouter, HTTPException, status, Request
from pydantic import BaseModel, EmailStr
import uuid

from app.services.auth_service import AuthService
from app.repositories.user_repository import UserRepository

router = APIRouter(prefix="/auth", tags=["auth"])


# =========================
# Request Models
# =========================

class SignupRequest(BaseModel):
    full_name: str
    username: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


# =========================
# Signup Route (Mongo)
# =========================

@router.post("/signup")
async def signup(request: Request, data: SignupRequest):

    repo = UserRepository(request.app.state.mongo)

    # Check duplicates
    if repo.find_by_username(data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )

    if repo.find_by_email(data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    user_id = str(uuid.uuid4())

    user_doc = {
        "user_id": user_id,
        "full_name": data.full_name,
        "username": data.username,
        "email": data.email,
        "password": AuthService.hash_password(data.password),
    }

    repo.create_user(user_doc)

    token = AuthService.create_access_token(user_id)

    return {
        "message": "User created successfully",
        "access_token": token,
        "user": {
            "id": user_id,
            "full_name": data.full_name,
            "username": data.username,
            "email": data.email,
        },
    }


# =========================
# Login Route (Mongo)
# =========================

@router.post("/login")
async def login(request: Request, data: LoginRequest):

    repo = UserRepository(request.app.state.mongo)

    user = repo.find_by_username(data.username)

    if not user or not AuthService.verify_password(
        data.password,
        user["password"],
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = AuthService.create_access_token(user["user_id"])

    return {
        "access_token": token,
        "user": {
            "id": user["user_id"],
            "full_name": user["full_name"],
            "username": user["username"],
            "email": user["email"],
        },
    }