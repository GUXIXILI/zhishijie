"""
用户数据访问层 - 用户CRUD操作

职责：所有用户相关的数据库操作，全部使用参数化查询
"""

from typing import Optional, List
from backend.database import execute_query, execute_single, execute_mutate


async def find_by_uid(uid: str) -> Optional[dict]:
    """按UID查找用户"""
    row = await execute_single(
        "SELECT * FROM users WHERE uid = ?",
        (uid,)
    )
    return dict(row) if row else None


async def find_by_username(username: str) -> Optional[dict]:
    """按用户名查找用户"""
    row = await execute_single(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    )
    return dict(row) if row else None


async def find_by_phone(phone: str) -> Optional[dict]:
    """按手机号查找用户"""
    row = await execute_single(
        "SELECT * FROM users WHERE phone = ? AND phone != ''",
        (phone,)
    )
    return dict(row) if row else None


async def find_by_email(email: str) -> Optional[dict]:
    """按邮箱查找用户"""
    row = await execute_single(
        "SELECT * FROM users WHERE email = ? AND email != ''",
        (email,)
    )
    return dict(row) if row else None


async def create_user(uid: str, username: str, password: str, role: str = "student",
                      phone: str = "", email: str = "", school: str = "",
                      school_level: str = "", province: str = "",
                      gaokao_score: int = 0, roles: str = "",
                      is_guest: bool = False, profile_completed: bool = False) -> int:
    """
    创建用户，返回插入行ID

    roles 为空时默认与 role 一致，保证旧调用点无需修改。
    is_guest 与 profile_completed 用于支持游客注册与资料完整度标记。
    """
    roles_value = roles if roles else role
    return await execute_mutate(
        """INSERT INTO users (
            uid, username, password, role, roles, phone, email,
            school, school_level, province, gaokao_score,
            is_guest, profile_completed
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (uid, username, password, role, roles_value, phone, email,
         school, school_level, province, gaokao_score,
         int(is_guest), int(profile_completed))
    )


async def update_user(uid: str, **kwargs) -> bool:
    """更新用户信息，kwargs为要更新的字段"""
    if not kwargs:
        return False
    # 过滤掉未提供的字段，避免误更新为空
    valid_kwargs = {k: v for k, v in kwargs.items() if v is not None}
    if not valid_kwargs:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in valid_kwargs.keys())
    values = list(valid_kwargs.values()) + [uid]
    rowid = await execute_mutate(
        f"UPDATE users SET {set_clause}, updated_at = datetime('now', 'localtime') WHERE uid = ?",
        tuple(values)
    )
    return rowid > 0


async def update_roles(uid: str, roles: str) -> bool:
    """更新用户 roles 字段（逗号分隔的多角色列表）"""
    return await update_user(uid, roles=roles)


async def update_reputation(uid: str, change_amount: int) -> bool:
    """按相对值更新用户信誉分"""
    rowid = await execute_mutate(
        "UPDATE users SET reputation_score = MAX(0, reputation_score + ?), updated_at = datetime('now', 'localtime') WHERE uid = ?",
        (change_amount, uid)
    )
    return rowid > 0


async def update_password(uid: str, password: str) -> bool:
    """更新用户密码"""
    rowid = await execute_mutate(
        "UPDATE users SET password = ?, updated_at = datetime('now', 'localtime') WHERE uid = ?",
        (password, uid)
    )
    return rowid > 0


async def list_users(role: Optional[str] = None, page: int = 1, page_size: int = 20) -> List[dict]:
    """分页查询用户列表，可按角色筛选"""
    offset = (page - 1) * page_size
    if role:
        rows = await execute_query(
            "SELECT * FROM users WHERE role = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (role, page_size, offset)
        )
    else:
        rows = await execute_query(
            "SELECT * FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (page_size, offset)
        )
    return [dict(r) for r in rows]


async def count_users(role: Optional[str] = None) -> int:
    """统计用户数量"""
    if role:
        row = await execute_single(
            "SELECT COUNT(*) as cnt FROM users WHERE role = ?",
            (role,)
        )
    else:
        row = await execute_single("SELECT COUNT(*) as cnt FROM users")
    return row["cnt"] if row else 0


async def ban_user(uid: str) -> bool:
    """封禁用户"""
    rowid = await execute_mutate(
        "UPDATE users SET is_banned = 1, updated_at = datetime('now', 'localtime') WHERE uid = ?",
        (uid,)
    )
    return rowid > 0


async def unban_user(uid: str) -> bool:
    """解封用户"""
    rowid = await execute_mutate(
        "UPDATE users SET is_banned = 0, updated_at = datetime('now', 'localtime') WHERE uid = ?",
        (uid,)
    )
    return rowid > 0


async def search_users(keyword: str, limit: int = 20) -> List[dict]:
    """按UID或用户名搜索用户"""
    rows = await execute_query(
        "SELECT uid, username, role, school, school_level, province, reputation_score, avatar FROM users WHERE (uid LIKE ? OR username LIKE ?) AND is_banned = 0 LIMIT ?",
        (f"%{keyword}%", f"%{keyword}%", limit)
    )
    return [dict(r) for r in rows]


async def search_by_skills(skills: List[str], exclude_uid: str = "", limit: int = 50) -> List[dict]:
    """
    按技能标签搜索用户

    使用参数化 LIKE 匹配，避免 SQL 注入；返回同时包含 uid、skills 等完整字段，
    便于匹配服务计算推荐理由。

    Args:
        skills: 技能标签列表
        exclude_uid: 需要排除的用户UID（通常为当前用户）
        limit: 返回数量上限

    Returns:
        匹配技能的用户列表
    """
    if not skills:
        return []

    # 构造 OR 条件，每个技能使用独立参数，保证参数化
    conditions = []
    params = []
    for skill in skills:
        if not skill or not skill.strip():
            continue
        conditions.append("u.skills LIKE ?")
        params.append(f"%{skill.strip()}%")

    if not conditions:
        return []

    where_clause = " OR ".join(conditions)
    if exclude_uid:
        where_clause = f"({where_clause}) AND u.uid != ?"
        params.append(exclude_uid)

    # 排除封禁用户与学生角色之外的用户
    where_clause = f"{where_clause} AND u.is_banned = 0 AND u.role = 'student'"

    sql = f"""SELECT u.uid, u.username, u.school, u.school_level, u.province,
                     u.gaokao_score, u.reputation_score, u.avatar, u.bio, u.skills
              FROM users u
              WHERE {where_clause}
              ORDER BY u.reputation_score DESC
              LIMIT ?"""
    params.append(limit)

    rows = await execute_query(sql, tuple(params))
    return [dict(r) for r in rows]