"""
评论路由 - 评论发布/查询/点赞/举报

职责：
- GET /api/comments/{activity_id} - 获取活动评论（原路径，保持兼容）
- GET /api/comments?activity_id=... - 获取活动评论（前端 comments.js 使用）
- POST /api/comments - 发布评论
- POST /api/comments/{id}/like - 点赞评论
- DELETE /api/comments/{id}/like - 取消点赞
- POST /api/comments/{id}/report - 举报评论

字段映射说明：
- 后端返回字段包含 username / nickname / user_name / user_avatar / likes / like_count / is_liked / liked
  以同时兼容 activity.js 与 comments.js 的展示需求
- sort 参数支持 latest / hot / new（new 会被映射为 latest）

响应统一采用 {"code": 0, "message": "...", "data": ...} 格式
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional

from backend.services import comment_service
from backend.middleware.auth import get_current_user
from backend.utils.response import success_response

router = APIRouter()


# ========== 请求模型 ==========

class CreateCommentRequest(BaseModel):
    activity_id: int = Field(..., description="活动ID")
    content: str = Field(..., min_length=1, max_length=1000, description="评论内容")
    parent_id: int = Field(default=0, description="父评论ID（回复时使用）")


class ReportCommentRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=500, description="举报原因")
    evidence: str = Field(default="", max_length=2000, description="举报证据/补充说明")


# ========== 辅助函数 ==========

def _normalize_sort(sort: str) -> str:
    """
    统一排序参数

    前端 comments.js 使用 hot/new，activity.js 使用 hot/latest
    这里将 new 映射为 latest，保证后端逻辑一致
    """
    if sort == "new":
        return "latest"
    return sort if sort in ("latest", "hot") else "latest"


async def _get_comments_response(activity_id: int, sort: str, page: int, page_size: int, current_uid: str):
    """公共的评论查询逻辑"""
    sort = _normalize_sort(sort)
    result = await comment_service.get_comments(
        activity_id=activity_id,
        sort=sort,
        page=page,
        page_size=page_size,
        current_uid=current_uid
    )
    return success_response(data=result)


# ========== 路由端点 ==========

@router.get("", summary="通过查询参数获取活动评论")
async def get_comments_by_query(
    activity_id: int = Query(..., description="活动ID"),
    sort: str = Query(default="latest", description="排序方式：latest/hot/new"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(get_current_user)
):
    """通过 ?activity_id=... 查询活动评论（兼容 comments.js）"""
    return await _get_comments_response(activity_id, sort, page, page_size, user["uid"])


@router.get("/{activity_id}", summary="获取活动评论")
async def get_comments(
    activity_id: int,
    sort: str = Query(default="latest", description="排序方式：latest/hot/new"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(get_current_user)
):
    """获取活动评论列表（兼容 activity.js）"""
    return await _get_comments_response(activity_id, sort, page, page_size, user["uid"])


@router.post("", summary="发布评论")
async def create_comment(
    req: CreateCommentRequest,
    user: dict = Depends(get_current_user)
):
    """发布评论"""
    try:
        result = await comment_service.create_comment(
            activity_id=req.activity_id,
            user_uid=user["uid"],
            content=req.content,
            parent_id=req.parent_id
        )
        return success_response(data=result, message="评论发布成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{comment_id}/like", summary="点赞评论")
async def like_comment(
    comment_id: int,
    user: dict = Depends(get_current_user)
):
    """点赞评论"""
    try:
        result = await comment_service.like_comment(comment_id, user["uid"])
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{comment_id}/like", summary="取消点赞")
async def unlike_comment(
    comment_id: int,
    user: dict = Depends(get_current_user)
):
    """取消点赞"""
    try:
        result = await comment_service.unlike_comment(comment_id, user["uid"])
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{comment_id}/report", summary="举报评论")
async def report_comment(
    comment_id: int,
    req: ReportCommentRequest,
    user: dict = Depends(get_current_user)
):
    """举报评论"""
    try:
        result = await comment_service.report_comment(
            comment_id=comment_id,
            user_uid=user["uid"],
            reason=req.reason,
            evidence=req.evidence
        )
        return success_response(data=result, message="举报已提交")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
