"""Auth routes: user registration and login with JWT tokens."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.core.security import create_jwt_token, hash_password, sanitize_input, verify_password
from app.database.mongodb import get_database

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db=Depends(get_database)):
    username = sanitize_input(payload.username)
    email = sanitize_input(payload.email)
    password = payload.password

    if not username or not email or not password:
        raise HTTPException(status_code=400, detail="Username, email, and password are required.")

    existing = await db.users.find_one({"username": username})
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists.")

    user_id = uuid.uuid4().hex[:16]
    await db.users.insert_one({
        "_id": user_id,
        "username": username,
        "email": email,
        "hashed_password": hash_password(password),
        "role": "analyst",
        "created_at": datetime.now(timezone.utc),
    })

    token = create_jwt_token({"user_id": user_id, "username": username, "role": "analyst"})
    return {"status": "success", "user_id": user_id, "token": token}


@router.post("/login")
async def login(payload: LoginRequest, db=Depends(get_database)):
    username = sanitize_input(payload.username)
    user = await db.users.find_one({"username": username})

    if not user or not verify_password(payload.password, user.get("hashed_password", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password.")

    token = create_jwt_token({
        "user_id": user["_id"],
        "username": user["username"],
        "role": user.get("role", "analyst"),
    })
    return {"status": "success", "username": user["username"], "role": user.get("role", "analyst"), "token": token}
