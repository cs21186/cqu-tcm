"""JWT 认证与授权"""
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, Header
from typing import Optional

from config.settings import get_settings

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24


def create_token(user_id: int, username: str, role: str) -> str:
    """生成 JWT Token"""
    settings = get_settings()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {
        "sub": str(user_id), "username": username, "role": role,
        "exp": expire, "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    """解析 JWT Token，返回 payload 或 None"""
    try:
        settings = get_settings()
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def get_current_user(authorization: str = Header(None)) -> dict:
    """从请求头提取当前用户（FastAPI Depends）"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录")
    payload = decode_token(authorization[7:])
    if not payload:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")
    return {"user_id": int(payload["sub"]), "username": payload["username"], "role": payload["role"]}


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """仅管理员可访问"""
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


def get_optional_user(authorization: str = Header(None)) -> Optional[dict]:
    """可选登录（不强制），返回格式与 get_current_user 一致"""
    return _parse_user(authorization)


def _parse_user(auth_header: str) -> Optional[dict]:
    """从 Authorization 头解析用户信息"""
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    payload = decode_token(auth_header[7:])
    if not payload: return None
    return {"user_id": int(payload["sub"]), "username": payload["username"], "role": payload["role"]}
