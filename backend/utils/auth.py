"""
JWT 认证工具模块 - 生成和验证 JWT Token

职责：
- 生成访问令牌
- 验证令牌有效性
- 从令牌中提取用户信息
- 处理令牌过期
"""

from datetime import datetime, timedelta
from typing import Optional, Dict

from jose import jwt, JWTError
from config.settings import SECRET_KEY, TOKEN_EXPIRE_MINUTES


def create_access_token(uid: str, role: str) -> str:
    """
    生成 JWT 访问令牌

    Args:
        uid: 用户 UID（8位数字字符串）
        role: 用户角色（admin/organizer/student）

    Returns:
        加密后的 JWT 令牌字符串
    """
    expire = datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    payload = {
        "uid": uid,
        "role": role,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return token


def verify_token(token: str) -> Optional[Dict]:
    """
    验证 JWT 令牌的有效性

    Args:
        token: JWT 令牌字符串

    Returns:
        验证成功返回 payload 字典，验证失败返回 None
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        # 令牌已过期、格式错误或签名无效
        return None


def get_user_info_from_token(token: str) -> Optional[Dict]:
    """
    从令牌中提取用户信息

    Args:
        token: JWT 令牌字符串（可能带 Bearer 前缀）

    Returns:
        包含 uid 和 role 的字典，验证失败返回 None
    """
    # 去除 Bearer 前缀
    if token.startswith("Bearer "):
        token = token[7:]

    payload = verify_token(token)
    if payload is None:
        return None

    return {
        "uid": payload.get("uid"),
        "role": payload.get("role")
    }


def is_token_expired(token: str) -> bool:
    """
    检查令牌是否已过期

    Args:
        token: JWT 令牌字符串

    Returns:
        True 表示已过期，False 表示未过期或验证失败
    """
    try:
        jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return False
    except JWTError:
        return True
