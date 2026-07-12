"""
AI 搜索员服务模块

职责：
- 提供模拟的 AI 竞赛搜索能力（mock_provider）
- 将搜索结果解析为活动草稿（parser）
- 提供定时任务与手动触发入口（scheduler）

说明：
当前版本为功能框架，所有 AI 调用均为 mock，不发起真实网络请求。
"""

from backend.services.ai_search.mock_provider import search_competitions_mock
from backend.services.ai_search.parser import parse_search_results
from backend.services.ai_search.scheduler import run_ai_search_job, trigger_search

__all__ = [
    "search_competitions_mock",
    "parse_search_results",
    "run_ai_search_job",
    "trigger_search",
]
