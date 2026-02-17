from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
import os


# =========================
# Config
# =========================

SECRET_KEY = os.getenv("JWT_SECRET", "dev-secret-key-change-this")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


# Password hashing context
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


class AuthService:

    # =========================
    # Password utilities
    # =========================

    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        return pwd_context.verify(password, hashed)

    # =========================
    # JWT utilities
    # =========================

    @staticmethod
    def create_access_token(user_id: str) -> str:

        expire = datetime.utcnow() + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

        payload = {
            "sub": user_id,
            "exp": expire
        }

        token = jwt.encode(
            payload,
            SECRET_KEY,
            algorithm=ALGORITHM
        )

        return token

    @staticmethod
    def decode_token(token: str) -> str:

        try:
            payload = jwt.decode(
                token,
                SECRET_KEY,
                algorithms=[ALGORITHM]
            )

            return payload["sub"]

        except JWTError:
            raise ValueError("Invalid or expired token")