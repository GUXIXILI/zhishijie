"""
AI 搜索结果解析器

职责：
- 将 mock_provider 返回的原始搜索结果转换为 activity_service.create_activity
  可接受的活动参数字典列表
- 统一字段默认值、日期格式与标签表述
"""

from typing import List


def parse_search_results(raw: dict) -> List[dict]:
    """
    解析 AI 搜索结果为活动草稿列表

    Args:
        raw: mock_provider 返回的字典，需包含 "items" 列表

    Returns:
        可直接传入 activity_service.create_activity 的参数字典列表，
        每个字典包含以下字段：
        title, description, start_date, end_date, location, tag_names,
        official_url, organizer_unit, awards, winners_count,
        prize_description, registration_url, source
    """
    if not isinstance(raw, dict):
        return []

    items = raw.get("items", [])
    if not isinstance(items, list):
        return []

    activities = []
    for item in items:
        if not isinstance(item, dict):
            continue

        # 提取并清洗字段，确保后续服务层不会因 None 值报错
        title = str(item.get("title") or "").strip()
        if not title:
            continue

        description = str(item.get("description") or "").strip()
        start_date = str(item.get("start_date") or "").strip()
        end_date = str(item.get("end_date") or "").strip()
        location = str(item.get("location") or "").strip()
        official_url = str(item.get("official_url") or "").strip()
        organizer_unit = str(item.get("organizer_unit") or "").strip()
        awards = str(item.get("awards") or "").strip()
        prize_description = str(item.get("prize_description") or "").strip()
        registration_url = str(item.get("registration_url") or official_url).strip()

        # 获奖人数兼容整数与字符串
        winners_count = item.get("winners_count", 0)
        try:
            winners_count = int(winners_count)
        except (ValueError, TypeError):
            winners_count = 0
        if winners_count < 0:
            winners_count = 0

        # 标签去重并过滤空值
        raw_tags = item.get("tags", []) or []
        tag_names = []
        seen = set()
        for tag in raw_tags:
            name = str(tag).strip()
            if name and name not in seen:
                tag_names.append(name)
                seen.add(name)

        activities.append({
            "title": title,
            "description": description,
            "start_date": start_date,
            "end_date": end_date,
            "location": location,
            "tag_names": tag_names,
            "official_url": official_url,
            "organizer_unit": organizer_unit,
            "awards": awards,
            "winners_count": winners_count,
            "prize_description": prize_description,
            "registration_url": registration_url,
            "source": "ai_search"
        })

    return activities
