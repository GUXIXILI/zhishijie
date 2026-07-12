"""
AI 搜索任务调度器

职责：
- 手动或定时触发 AI 搜索任务
- 将解析后的活动草稿写入数据库（默认草稿状态）
- 记录 ai_search_logs 日志

说明：
当前版本不启用真实定时调度，仅提供 async 任务函数与手动触发入口，
所有 AI 调用均使用 mock_provider，不发起网络请求。
"""

import json
import logging
import time
from datetime import datetime
from typing import List

from backend.database import execute_single, execute_mutate
from backend.dal import tag_dal
from backend.services import activity_service
from backend.services.ai_search.mock_provider import search_competitions_mock
from backend.services.ai_search.parser import parse_search_results

logger = logging.getLogger(__name__)

# 默认搜索查询模板，可按需扩展为查询词生成器
_DEFAULT_QUERY_TEMPLATE = "{year} 大学生 竞赛"


async def _generate_query() -> str:
    """
    生成 AI 搜索查询关键词

    基于当前年份生成类似 "2026 大学生 竞赛" 的查询词。
    """
    year = datetime.now().year + 1
    return _DEFAULT_QUERY_TEMPLATE.format(year=year)


async def _resolve_tag_ids(tag_names: List[str]) -> List[int]:
    """
    将标签名称列表解析为标签 ID 列表

    若标签不存在则自动创建，保证 AI 搜索结果中的新标签也能被保存。
    """
    result_ids = []
    for name in tag_names:
        name = str(name).strip()
        if not name:
            continue
        tag = await tag_dal.find_by_name(name)
        if tag:
            result_ids.append(tag["id"])
        else:
            new_id = await tag_dal.create_tag(name)
            logger.info("[MOCK] 自动创建新标签: %s (id=%s)", name, new_id)
            result_ids.append(new_id)
    return result_ids


async def _find_ai_publisher_uid() -> str:
    """
    查找用于发布 AI 生成活动的发布者 UID

    优先使用管理员账号；若无管理员，则取数据库中任意用户。
    因为 activities.publisher_id 外键关联 users(uid)，必须存在真实用户。
    """
    admin = await execute_single(
        "SELECT uid FROM users WHERE role = 'admin' OR roles LIKE '%admin%' LIMIT 1"
    )
    if admin:
        return admin["uid"]

    any_user = await execute_single(
        "SELECT uid FROM users LIMIT 1"
    )
    if any_user:
        return any_user["uid"]

    raise RuntimeError("数据库中不存在可用用户，无法为 AI 搜索活动设置发布者")


async def _insert_search_log(
    operator_uid: str,
    query: str,
    result_count: int,
    generated_count: int,
    status: str,
    error_message: str = "",
    cost_ms: int = 0
) -> int:
    """
    写入 AI 搜索日志

    Args:
        operator_uid: 触发者 UID
        query: 搜索关键词
        result_count: 搜索结果条目数量
        generated_count: 成功生成的活动数量
        status: 任务状态（pending/success/failed）
        error_message: 错误信息
        cost_ms: 耗时（毫秒）

    Returns:
        日志记录 ID
    """
    result_summary = json.dumps({
        "query": query,
        "result_count": result_count,
        "generated_count": generated_count
    }, ensure_ascii=False)

    log_id = await execute_mutate(
        """INSERT INTO ai_search_logs (
            operator_uid, query, result_summary, result_count,
            generated_count, status, error_message, cost_ms
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            operator_uid, query, result_summary, result_count,
            generated_count, status, error_message, cost_ms
        )
    )
    logger.info("[MOCK] ai_search_logs 记录已写入，log_id=%s", log_id)
    return log_id


async def run_ai_search_job(operator_uid: str = "system") -> dict:
    """
    执行一次 AI 搜索任务

    流程：
    1. 生成查询关键词
    2. 调用 mock_provider.search_competitions_mock
    3. 调用 parser.parse_search_results
    4. 将解析后的活动以草稿状态插入数据库，source='ai_search'
    5. 写入 ai_search_logs

    Args:
        operator_uid: 触发者 UID，默认为 system

    Returns:
        {
            "success": bool,
            "created_count": int,
            "log_id": int,
            "error_message": str
        }
    """
    start_time = time.time()
    logger.info("[MOCK] AI 搜索任务开始，operator_uid=%s", operator_uid)

    try:
        # 1. 生成查询关键词
        query = await _generate_query()
        logger.info("[MOCK] 生成查询关键词: %s", query)

        # 2. 调用 mock AI 搜索
        raw_results = search_competitions_mock(query)
        result_count = len(raw_results.get("items", []))

        # 3. 解析搜索结果
        activities = parse_search_results(raw_results)
        logger.info("[MOCK] 解析得到 %d 个活动草稿", len(activities))

        # 4. 写入活动表（草稿状态）
        publisher_id = await _find_ai_publisher_uid()
        created_count = 0
        for activity in activities:
            tag_ids = await _resolve_tag_ids(activity.get("tag_names", []))
            try:
                await activity_service.create_activity(
                    title=activity["title"],
                    description=activity["description"],
                    activity_type="default",
                    start_date=activity["start_date"],
                    end_date=activity["end_date"],
                    publisher_id=publisher_id,
                    location=activity.get("location", ""),
                    tag_ids=tag_ids,
                    official_url=activity.get("official_url", ""),
                    awards=activity.get("awards", ""),
                    winners_count=activity.get("winners_count", 0),
                    prize_description=activity.get("prize_description", ""),
                    registration_url=activity.get("registration_url", ""),
                    organizer_unit=activity.get("organizer_unit", ""),
                    source="ai_search"
                )
                # 将活动标记为草稿状态
                # 注意：create_activity 默认 status='active'，因此需要单独更新为 draft
                created = await execute_single(
                    "SELECT id FROM activities WHERE title = ? AND source = 'ai_search' ORDER BY id DESC LIMIT 1",
                    (activity["title"],)
                )
                if created:
                    await execute_mutate(
                        "UPDATE activities SET status = 'draft' WHERE id = ?",
                        (created["id"],)
                    )
                    logger.info("[MOCK] 活动草稿已创建: id=%s, title=%s", created["id"], activity["title"])
                    created_count += 1
            except Exception as exc:
                logger.warning("[MOCK] 创建活动失败: %s, 错误: %s", activity["title"], exc)

        # 5. 记录搜索日志
        cost_ms = int((time.time() - start_time) * 1000)
        log_id = await _insert_search_log(
            operator_uid=operator_uid,
            query=query,
            result_count=result_count,
            generated_count=created_count,
            status="success",
            error_message="",
            cost_ms=cost_ms
        )

        logger.info(
            "[MOCK] AI 搜索任务完成，生成活动数=%d，耗时=%dms",
            created_count, cost_ms
        )
        return {
            "success": True,
            "created_count": created_count,
            "log_id": log_id,
            "error_message": ""
        }

    except Exception as exc:
        cost_ms = int((time.time() - start_time) * 1000)
        error_message = str(exc)
        logger.error("[MOCK] AI 搜索任务失败: %s", error_message)
        log_id = await _insert_search_log(
            operator_uid=operator_uid,
            query=await _generate_query(),
            result_count=0,
            generated_count=0,
            status="failed",
            error_message=error_message,
            cost_ms=cost_ms
        )
        return {
            "success": False,
            "created_count": 0,
            "log_id": log_id,
            "error_message": error_message
        }


async def trigger_search(operator_uid: str = "system") -> dict:
    """
    手动触发 AI 搜索任务

    Args:
        operator_uid: 触发者 UID，通常由路由层传入当前管理员 UID

    Returns:
        {"success": True, "created_count": int, "log_id": int}
    """
    logger.info("[MOCK] 手动触发 AI 搜索任务，operator_uid=%s", operator_uid)
    result = await run_ai_search_job(operator_uid=operator_uid)
    return {
        "success": result["success"],
        "created_count": result["created_count"],
        "log_id": result["log_id"]
    }
