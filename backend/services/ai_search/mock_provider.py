"""
AI 搜索 mock 提供器

职责：
- 模拟调用外部 AI 搜索服务，返回竞赛相关活动数据
- 不发起任何真实网络请求，仅用于功能框架演示
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def search_competitions_mock(query: str) -> dict:
    """
    模拟 AI 搜索竞赛信息

    Args:
        query: 搜索关键词，例如 "2026 大学生 竞赛"

    Returns:
        包含搜索结果条目的字典，结构如下：
        {
            "items": [
                {
                    "title": "...",
                    "description": "...",
                    "start_date": "YYYY-MM-DD",
                    "end_date": "YYYY-MM-DD",
                    "location": "...",
                    "tags": ["..."],
                    "official_url": "...",
                    "organizer_unit": "...",
                    "awards": "...",
                    "winners_count": 0
                }
            ]
        }
    """
    logger.info("[MOCK] AI search called with query: %s", query)

    # 基于当前年份动态生成示例数据，使演示效果更贴近真实时间线
    current_year = datetime.now().year
    next_year = current_year + 1

    items = [
        {
            "title": f"{next_year}年全国大学生数学建模竞赛",
            "description": (
                f"{next_year}年全国大学生数学建模竞赛（CUMCM），三人组队，"
                "72小时内完成数学建模论文并提交。面向全国高校在校生，"
                "是规模最大、影响力最广的学科竞赛之一。"
            ),
            "start_date": f"{next_year}-09-10",
            "end_date": f"{next_year}-09-13",
            "location": "全国各高校",
            "tags": ["竞赛", "理科", "工科"],
            "official_url": "https://example.com/cumcm",
            "organizer_unit": "中国工业与应用数学学会",
            "awards": "国一/国二/国三",
            "winners_count": 1000
        },
        {
            "title": f"{next_year}年全国大学生电子设计竞赛",
            "description": (
                f"{next_year}年全国大学生电子设计竞赛，涵盖模拟电子、数字电子、"
                "嵌入式系统、人工智能硬件设计等方向，面向全国高校本科生。"
            ),
            "start_date": f"{next_year}-08-05",
            "end_date": f"{next_year}-08-08",
            "location": "各赛区",
            "tags": ["竞赛", "工科", "计算机"],
            "official_url": "https://example.com/nuedc",
            "organizer_unit": "教育部高等教育司",
            "awards": "国家一等奖/二等奖/三等奖",
            "winners_count": 800
        },
        {
            "title": f"{next_year}年中国国际互联网+大学生创新创业大赛",
            "description": (
                f"{next_year}年中国国际互联网+大学生创新创业大赛，"
                "覆盖高教主赛道、青年红色筑梦之旅赛道、职教赛道等，"
                "为大学生创业项目提供展示与投融资对接平台。"
            ),
            "start_date": f"{next_year}-04-01",
            "end_date": f"{next_year}-10-15",
            "location": "全国",
            "tags": ["竞赛", "创新创业", "工科", "商科", "计算机"],
            "official_url": "https://example.com/internetplus",
            "organizer_unit": "教育部等部委联合主办",
            "awards": "金奖/银奖/铜奖",
            "winners_count": 1500
        }
    ]

    logger.info("[MOCK] AI search returned %d items", len(items))
    return {"items": items}
