"""
认证中间件 - JWT Token 验证与角色校验

职责：
- 从请求头 Authorization: Bearer <token> 解析JWT
- 验证token有效性，提取user_id和role
- 提供 get_current_user() 依赖函数
- 提供 require_role(*roles) 角色校验依赖函数工厂
"""

from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, List

from backend.database import execute_single
from backend.utils.auth import verify_token
from backend.utils.role import parse_roles

security = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> dict:
    """
    获取当前登录用户信息（FastAPI依赖函数）

    从请求头 Authorization: Bearer <token> 中解析JWT，
    验证token有效性，从数据库查询用户信息并返回

    Args:
        request: FastAPI请求对象
        credentials: HTTP Bearer认证凭证

    Returns:
        包含 uid, username, role 等字段的用户字典

    Raises:
        HTTPException: 401 未授权，token无效或用户不存在
    """
    if credentials is None:
        raise HTTPException(status_code=401, detail="未提供认证令牌")

    token = credentials.credentials
    payload = verify_token(token)

    if payload is None:
        raise HTTPException(status_code=401, detail="认证令牌无效或已过期")

    uid = payload.get("uid")
    if not uid:
        raise HTTPException(status_code=401, detail="认证令牌格式错误")

    # 从数据库查询用户信息（包含 roles 字段以支持多角色共存）
    user = await execute_single(
        """SELECT uid, username, role, roles, school, school_level, province,
                  gaokao_score, reputation_score, avatar, bio, is_banned, phone, email
           FROM users WHERE uid = ?""",
        (uid,)
    )

    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")

    if user["is_banned"]:
        raise HTTPException(status_code=403, detail="账号已被封禁")

    return dict(user)


def require_role(*roles: str):
    """
    角色校验依赖函数工厂

    生成一个FastAPI依赖函数，校验当前用户是否具有指定角色之一

    Args:
        *roles: 允许的角色列表，如 "admin", "organizer"

    Returns:
        FastAPI依赖函数，校验通过返回用户字典

    Usage:
        @router.get("/admin/users")
        async def admin_users(user: dict = Depends(require_role("admin"))):
            ...
    """
    async def role_checker(user: dict = Depends(get_current_user)) -> dict:
        # 基于 roles 集合校验权限，支持多角色共存
        user_roles = parse_roles(user)
        if not any(r in user_roles for r in roles):
            raise HTTPException(status_code=403, detail="权限不足")
        return user

    return role_checker