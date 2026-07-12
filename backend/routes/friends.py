"""
好友路由 - 好友搜索/请求/接受/拒绝/列表

职责：
- GET /api/friends/search - 搜索用户
- POST /api/friends/request - 发送好友请求
- POST /api/friends/accept - 接受好友请求
- POST /api/friends/reject - 拒绝好友请求
- GET /api/friends/list - 获取好友列表
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.services import friend_service
from backend.middleware.auth import get_current_user

router = APIRouter()


# ========== 请求模型 ==========

class FriendRequest(BaseModel):
    friend_uid: str = Field(..., min_length=8, max_length=8, description="目标用户UID")


# ========== 路由端点 ==========

@router.get("/search", summary="搜索用户")
async def search_friends(
    keyword: str = Query(..., min_length=1, description="搜索关键词（UID或用户名）"),
    limit: int = Query(default=20, ge=1, le=50, description="返回数量"),
    user: dict = Depends(get_current_user)
):
    """按UID或用户名搜索用户"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    results = await friend_service.search_friends(keyword, limit)
    return {"items": results}


@router.post("/request", summary="发送好友请求")
async def send_friend_request(
    req: FriendRequest,
    user: dict = Depends(get_current_user)
):
    """发送好友请求"""
    try:
        result = await friend_service.send_friend_request(user["uid"], req.friend_uid)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/accept", summary="接受好友请求")
async def accept_friend_request(
    req: FriendRequest,
    user: dict = Depends(get_current_user)
):
    """接受好友请求"""
    try:
        result = await friend_service.accept_friend_request(user["uid"], req.friend_uid)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reject", summary="拒绝好友请求")
async def reject_friend_request(
    req: FriendRequest,
    user: dict = Depends(get_current_user)
):
    """拒绝好友请求"""
    try:
        result = await friend_service.reject_friend_request(user["uid"], req.friend_uid)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/list", summary="获取好友列表")
async def get_friends_list(
    user: dict = Depends(get_current_user)
):
    """获取当前用户的好友列表"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    friends = await friend_service.get_friends_list(user["uid"])
    pending = await friend_service.get_pending_requests(user["uid"])
    return {"friends": friends, "pending_requests": pending}