"""
标签数据访问层 - 标签查询与关联操作

职责：所有标签相关的数据库操作，全部使用参数化查询
"""

from typing import List
from backend.database import execute_query, execute_single, execute_mutate


async def list_all_tags() -> List[dict]:
    """查询所有标签"""
    rows = await execute_query("SELECT * FROM tags ORDER BY id")
    return [dict(r) for r in rows]


async def find_by_id(tag_id: int) -> dict:
    """按ID查询标签"""
    row = await execute_single("SELECT * FROM tags WHERE id = ?", (tag_id,))
    return dict(row) if row else None


async def find_by_name(name: str) -> dict:
    """按名称查询标签"""
    row = await execute_single("SELECT * FROM tags WHERE name = ?", (name,))
    return dict(row) if row else None


async def create_tag(name: str, color: str = "#3B82F6") -> int:
    """创建标签"""
    return await execute_mutate(
        "INSERT INTO tags (name, color) VALUES (?, ?)",
        (name, color)
    )


async def update_tag(tag_id: int, name: str = None, color: str = None) -> bool:
    """更新标签"""
    updates = {}
    if name is not None:
        updates["name"] = name
    if color is not None:
        updates["color"] = color
    if not updates:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [tag_id]
    rowid = await execute_mutate(
        f"UPDATE tags SET {set_clause} WHERE id = ?",
        tuple(values)
    )
    return rowid > 0


async def delete_tag(tag_id: int) -> bool:
    """删除标签"""
    rowid = await execute_mutate("DELETE FROM tags WHERE id = ?", (tag_id,))
    return rowid > 0


async def get_tags_for_activity(activity_id: int) -> List[dict]:
    """获取活动关联的标签"""
    rows = await execute_query(
        "SELECT t.* FROM tags t INNER JOIN activity_tags atg ON t.id = atg.tag_id WHERE atg.activity_id = ?",
        (activity_id,)
    )
    return [dict(r) for r in rows]


async def get_activities_by_tag(tag_id: int, limit: int = 20) -> List[dict]:
    """按标签查询活动"""
    rows = await execute_query(
        """SELECT a.* FROM activities a
           INNER JOIN activity_tags atg ON a.id = atg.activity_id
           WHERE atg.tag_id = ? AND a.status = 'active'
           ORDER BY a.start_date ASC LIMIT ?""",
        (tag_id, limit)
    )
    return [dict(r) for r in rows]