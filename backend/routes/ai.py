"""
AI助手路由 - AI对话接口

职责：
- POST /api/ai/chat - AI对话（当前返回固定提示）
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.middleware.auth import get_current_user

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="用户消息")


@router.post("/chat", summary="AI对话")
async def ai_chat(
    req: ChatRequest,
    user: dict = Depends(get_current_user)
):
    """AI对话接口（当前返回固定提示）"""
    return {
        "reply": "服务繁忙，请稍后再试",
        "success": True
    }