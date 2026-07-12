"""
聊天路由 - WebSocket实时通信与历史消息

职责：
- WebSocket /api/chat/ws - WebSocket连接
- GET /api/chat/history/{channel_type}/{channel_id} - 获取聊天历史
"""

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket
from typing import Optional

from backend.services import chat_service
from backend.middleware.auth import get_current_user
from backend.utils.auth import verify_token

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT Token"),
    channel_type: str = Query(..., description="频道类型：world/team/private"),
    channel_id: str = Query(..., description="频道ID")
):
    """
    WebSocket连接端点

    连接参数：
    - token: JWT认证令牌
    - channel_type: 频道类型（world: 世界频道, team: 组队频道, private: 私聊频道）
    - channel_id: 频道ID（世界频道用"world"，组队频道用队伍ID，私聊用"uid1_uid2"排序后拼接）
    """
    # 验证token
    payload = verify_token(token)
    if payload is None:
        await websocket.close(code=4001, reason="认证令牌无效或已过期")
        return

    user_uid = payload.get("uid")
    if not user_uid:
        await websocket.close(code=4001, reason="无效的认证令牌")
        return

    await chat_service.handle_websocket(websocket, user_uid, channel_type, channel_id)


@router.get("/history/{channel_type}/{channel_id}", summary="获取聊天历史")
async def get_chat_history(
    channel_type: str,
    channel_id: str,
    limit: int = Query(default=50, ge=1, le=100, description="返回数量"),
    before_id: Optional[int] = Query(default=None, description="翻页游标"),
    user: dict = Depends(get_current_user)
):
    """获取指定频道的聊天历史"""
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    messages = await chat_service.get_chat_history(
        channel_type=channel_type,
        channel_id=channel_id,
        limit=limit,
        before_id=before_id
    )
    return {"items": messages}