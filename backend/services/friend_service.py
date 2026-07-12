"""
好友服务 - 好友搜索/请求/接受/拒绝

职责：
- 好友搜索（按UID）
- 好友请求/接受/拒绝
- 好友列表查询
"""

from typing import List
from backend.dal import user_dal, friendship_dal


async def search_friends(keyword: str, limit: int = 20) -> List[dict]:
    """
    搜索用户（按UID或用户名）

    Args:
        keyword: 搜索关键词
        limit: 返回数量

    Returns:
        用户列表
    """
    if not keyword or not keyword.strip():
        return []
    return await user_dal.search_users(keyword.strip(), limit)


async def send_friend_request(user_uid: str, friend_uid: str) -> dict:
    """
    发送好友请求

    Args:
        user_uid: 当前用户UID
        friend_uid: 目标用户UID

    Returns:
        {"success": True}
    """
    if user_uid == friend_uid:
        raise ValueError("不能添加自己为好友")

    # 检查目标用户是否存在
    target = await user_dal.find_by_uid(friend_uid)
    if not target:
        raise ValueError("用户不存在")

    # 检查是否已是好友
    status = await friendship_dal.get_friendship_status(user_uid, friend_uid)
    if status == "accepted":
        raise ValueError("已经是好友了")
    if status == "pending":
        raise ValueError("已发送过好友请求，请等待对方确认")

    # 检查对方是否已向我发送请求
    reverse_status = await friendship_dal.get_friendship_status(friend_uid, user_uid)
    if reverse_status == "pending":
        raise ValueError("对方已向您发送好友请求，请直接接受")

    await friendship_dal.send_request(user_uid, friend_uid)
    return {"success": True}


async def accept_friend_request(user_uid: str, friend_uid: str) -> dict:
    """
    接受好友请求

    Args:
        user_uid: 当前用户UID（接收方）
        friend_uid: 请求方UID

    Returns:
        {"success": True}
    """
    # 检查是否有待处理的请求
    status = await friendship_dal.get_friendship_status(friend_uid, user_uid)
    if status != "pending":
        raise ValueError("没有待处理的好友请求")

    await friendship_dal.accept_request(user_uid, friend_uid)
    return {"success": True}


async def reject_friend_request(user_uid: str, friend_uid: str) -> dict:
    """
    拒绝好友请求

    Args:
        user_uid: 当前用户UID（接收方）
        friend_uid: 请求方UID

    Returns:
        {"success": True}
    """
    status = await friendship_dal.get_friendship_status(friend_uid, user_uid)
    if status != "pending":
        raise ValueError("没有待处理的好友请求")

    await friendship_dal.reject_request(user_uid, friend_uid)
    return {"success": True}


async def get_friends_list(user_uid: str) -> List[dict]:
    """获取好友列表"""
    return await friendship_dal.get_friends_list(user_uid)


async def get_pending_requests(user_uid: str) -> List[dict]:
    """获取待处理的好友请求"""
    return await friendship_dal.get_pending_requests(user_uid)