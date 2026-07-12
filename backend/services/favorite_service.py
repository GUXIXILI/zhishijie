"""
自选（收藏）服务层 - 自选业务逻辑封装

职责：
- 添加自选、取消自选
- 查询用户自选列表
- 判断某活动是否已自选
- 校验用户角色与活动存在性
"""

from backend.dal import favorite_dal, activity_dal

# 允许进行自选操作的角色集合
# admin 可选但非必须，这里同样放行
_ALLOWED_ROLES = {"student", "organizer", "admin"}


async def add_favorite(user_uid: str, activity_id: int, role: str) -> dict:
    """
    添加自选

    Args:
        user_uid: 用户UID
        activity_id: 活动ID
        role: 用户角色

    Returns:
        {"success": True}

    Raises:
        PermissionError: 角色无权限自选
        ValueError: 活动不存在
    """
    # 角色权限校验：仅学生、举办方、管理员可自选
    if role not in _ALLOWED_ROLES:
        raise PermissionError("当前角色不支持自选功能")

    # 校验活动是否存在
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    # 添加自选记录（INSERT OR IGNORE 避免重复）
    await favorite_dal.add_favorite(user_uid, activity_id)
    return {"success": True}


async def remove_favorite(user_uid: str, activity_id: int, role: str) -> dict:
    """
    取消自选

    Args:
        user_uid: 用户UID
        activity_id: 活动ID
        role: 用户角色

    Returns:
        {"success": True}

    Raises:
        PermissionError: 角色无权限操作
        ValueError: 活动不存在
    """
    if role not in _ALLOWED_ROLES:
        raise PermissionError("当前角色不支持自选功能")

    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    await favorite_dal.remove_favorite(user_uid, activity_id)
    return {"success": True}


async def list_favorites(user_uid: str, page: int = 1, page_size: int = 50) -> dict:
    """
    查询用户自选列表

    Args:
        user_uid: 用户UID
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": 活动列表, "total": 总数}
    """
    items = await favorite_dal.get_user_favorites(
        user_uid=user_uid,
        page=page,
        page_size=page_size
    )
    total = await favorite_dal.count_user_favorites(user_uid)
    return {"items": items, "total": total}


async def is_favorite(user_uid: str, activity_id: int) -> bool:
    """
    判断某活动是否已自选

    Args:
        user_uid: 用户UID
        activity_id: 活动ID

    Returns:
        True/False
    """
    return await favorite_dal.is_favorited(user_uid, activity_id)
