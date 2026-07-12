"""
AI 搜索员路由

职责：
- POST /api/ai-search/trigger — 管理员手动触发 AI 搜索任务
- GET /api/ai-search/logs — 管理员查看 AI 搜索日志

说明：
当前所有 AI 搜索均为 mock，不发起真实网络请求。
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import Optional

from backend.database import execute_query
from backend.middleware.auth import require_role
from backend.services.ai_search.scheduler import trigger_search
from backend.utils.response import success_response

router = APIRouter(prefix="/ai-search")


class TriggerSearchResponse(BaseModel):
    """触发搜索响应模型"""
    success: bool
    created_count: int
    log_id: int


@router.post("/trigger", summary="手动触发 AI 搜索")
async def trigger_ai_search(user: dict = Depends(require_role("admin"))):
    """
    管理员手动触发一次 AI 搜索任务

    任务完成后会返回生成的活动数量与日志 ID。
    """
    result = await trigger_search(operator_uid=user["uid"])
    return success_response(data=result, message="AI 搜索任务执行完成")


@router.get("/logs", summary="查看 AI 搜索日志")
async def list_ai_search_logs(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(require_role("admin"))
):
    """
    管理员分页查看 AI 搜索日志

    返回日志列表与总数。
    """
    offset = (page - 1) * page_size

    # 使用参数化查询防止 SQL 注入
    rows = await execute_query(
        """SELECT id, operator_uid, query, result_summary, result_count,
                  generated_count, status, error_message, cost_ms,
                  created_at, updated_at
           FROM ai_search_logs
           ORDER BY created_at DESC
           LIMIT ? OFFSET ?""",
        (page_size, offset)
    )

    total_row = await execute_query(
        "SELECT COUNT(*) as cnt FROM ai_search_logs"
    )
    total = total_row[0]["cnt"] if total_row else 0

    logs = [dict(row) for row in rows]
    return success_response(
        data={"items": logs, "total": total},
        message="获取 AI 搜索日志成功"
    )
