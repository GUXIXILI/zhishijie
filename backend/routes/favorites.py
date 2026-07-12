"""
自选路由 - 用户自选活动 RESTful API

职责：
- POST   /api/favorites              添加自选（body: {activity_id}）
- DELETE /api/favorites/{activity_id} 取消自选
- GET    /api/favorites               获取当前用户自选列表
- GET    /api/favorites/{activity_id}/check 检查某活动是否已自选

所有响应均使用统一响应格式 {"code": 0, "message": "...", "data": ...}
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.services import favorite_service
from backend.middleware.auth import get_current_user
from backend.utils.response import success_response, error_response

router = APIRouter()


# ========== 请求模型 ==========

class AddFavoriteRequest(BaseModel):
    """添加自选请求体"""
    activity_id: int = Field(..., gt=0, description="活动ID")


# ========== 路由端点 ==========

@router.post("", summary="添加自选")
async def add_favorite(
    req: AddFavoriteRequest,
    user: dict = Depends(get_current_user)
):
    """
    将指定活动加入当前用户的自选列表
    """
    try:
        result = await favorite_service.add_favorite(
            user_uid=user["uid"],
            activity_id=req.activity_id,
            role=user["role"]
        )
        return success_response(data=result, message="添加自选成功")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{activity_id}", summary="取消自选")
async def remove_favorite(
    activity_id: int,
    user: dict = Depends(get_current_user)
):
    """
    将指定活动从当前用户的自选列表中移除
    """
    try:
        result = await favorite_service.remove_favorite(
            user_uid=user["uid"],
            activity_id=activity_id,
            role=user["role"]
        )
        return success_response(data=result, message="取消自选成功")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", summary="获取自选列表")
async def list_favorites(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=100, description="每页数量"),
    user: dict = Depends(get_current_user)
):
    """
    获取当前用户所有自选活动，支持分页
    """
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    result = await favorite_service.list_favorites(
        user_uid=user["uid"],
        page=page,
        page_size=page_size
    )
    return success_response(data=result)


@router.get("/{activity_id}/check", summary="检查是否已自选")
async def check_favorite(
    activity_id: int,
    user: dict = Depends(get_current_user)
):
    """
    检查指定活动是否已被当前用户自选
    """
    # 查询类接口不再捕获裸 Exception，统一由 error_handler 兜底
    is_fav = await favorite_service.is_favorite(
        user_uid=user["uid"],
        activity_id=activity_id
    )
    return success_response(data={"is_favorite": is_fav})
