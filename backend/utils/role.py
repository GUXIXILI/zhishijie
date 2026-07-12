"""
角色工具模块 - 支持多角色共存

职责：
- 将 roles 字段解析为角色集合
- 判断用户是否拥有指定角色
- 添加/移除角色
- 保持与单 role 字段的兼容
"""

from typing import List, Set


def parse_roles(user: dict) -> Set[str]:
    """
    解析用户的角色集合

    优先使用 roles 字段（逗号分隔），若为空则回退到单 role 字段。
    这样旧数据无需迁移即可兼容新权限体系。
    """
    roles_str = user.get("roles", "") if user else ""
    if roles_str:
        return set(r.strip() for r in roles_str.split(",") if r.strip())
    # 兼容旧数据：仅存在 role 字段
    single_role = user.get("role", "") if user else ""
    return {single_role} if single_role else set()


def has_role(user: dict, *roles: str) -> bool:
    """判断用户是否拥有任意一个指定角色"""
    user_roles = parse_roles(user)
    return any(r in user_roles for r in roles)


def add_role(user: dict, role: str) -> str:
    """
    为用户添加一个新角色，返回更新后的 roles 字符串

    如果用户已经拥有该角色，则不做变更。
    """
    roles = parse_roles(user)
    roles.add(role)
    return ",".join(sorted(roles))


def remove_role(user: dict, role: str) -> str:
    """
    从用户角色集合中移除指定角色，返回更新后的 roles 字符串
    """
    roles = parse_roles(user)
    roles.discard(role)
    return ",".join(sorted(roles))


def get_primary_role(user: dict) -> str:
    """
    获取用户的主角色

    优先返回 roles 集合中的第一个角色，若无则回退到 role 字段。
    """
    roles = parse_roles(user)
    if roles:
        return sorted(roles)[0]
    return user.get("role", "student") if user else "student"
