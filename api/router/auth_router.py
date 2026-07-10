"""注册登录 API"""
import hashlib

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel, Field

from db.session import get_db
from config.security import create_token
from api.response import success, fail

router = APIRouter(prefix="/api/v1/auth", tags=["认证"])

def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=32)
    password: str = Field(..., min_length=6, max_length=64)
    email: str = Field(default="")

class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/register", summary="注册")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    # 检查用户名
    row = db.execute(text("SELECT id FROM users WHERE username=:u AND is_deleted=0"),
                     {"u": data.username}).fetchone()
    if row:
        return fail(409, "用户名已存在")
    # 创建用户
    db.execute(text("""
        INSERT INTO users (username, password_hash, email, role, status, created_at, updated_at)
        VALUES (:u, :p, :e, 'student', 'active', NOW(), NOW())
    """), {"u": data.username, "p": hash_password(data.password), "e": data.email})
    db.commit()
    return success(None, msg="注册成功")


@router.post("/login", summary="登录")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    row = db.execute(text(
        "SELECT id, username, role, password_hash FROM users WHERE username=:u AND is_deleted=0 AND status='active'"
    ), {"u": data.username}).fetchone()
    if not row:
        return fail(401, "用户名或密码错误")
    if row[3] != hash_password(data.password):
        return fail(401, "用户名或密码错误")
    token = create_token(row[0], row[1], row[2])
    return success({
        "token": token,
        "user": {"id": row[0], "username": row[1], "role": row[2]},
    })


