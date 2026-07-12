"""
输入校验工具模块 - 提供各种输入格式校验函数

职责：
- 校验手机号、邮箱、密码强度、身份证号格式
- 校验字符串长度和特殊字符
- 校验学校等级、角色等枚举值
- 所有校验函数返回 (bool, str) 元组：(是否有效, 错误提示)
"""

import re
from typing import Tuple


def validate_phone(phone: str) -> Tuple[bool, str]:
    """
    校验手机号格式：中国大陆手机号，11位数字，以1开头

    Args:
        phone: 待校验的手机号字符串

    Returns:
        (是否有效, 错误提示)
    """
    if not phone:
        return False, "手机号不能为空"
    if not isinstance(phone, str):
        return False, "手机号格式错误"
    if len(phone) != 11:
        return False, "手机号长度必须为11位"
    if not phone.isdigit():
        return False, "手机号必须全部为数字"
    if not phone.startswith('1'):
        return False, "手机号必须以1开头"
    pattern = re.compile(r'^1[3-9]\d{9}$')
    if not pattern.match(phone):
        return False, "手机号格式不正确"
    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """
    校验邮箱格式

    Args:
        email: 待校验的邮箱字符串

    Returns:
        (是否有效, 错误提示)
    """
    if not email:
        return False, "邮箱不能为空"
    if len(email) > 255:
        return False, "邮箱长度不能超过255个字符"
    pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    if not pattern.match(email):
        return False, "邮箱格式不正确"
    return True, ""


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    校验密码强度：至少8位，包含大小写字母、数字和特殊字符

    Args:
        password: 待校验的密码字符串

    Returns:
        (是否有效, 错误提示)
    """
    if not password:
        return False, "密码不能为空"
    if len(password) < 8:
        return False, "密码长度至少为8位"
    if len(password) > 128:
        return False, "密码长度不能超过128位"
    if not re.search(r'[A-Z]', password):
        return False, "密码必须包含大写字母"
    if not re.search(r'[a-z]', password):
        return False, "密码必须包含小写字母"
    if not re.search(r'\d', password):
        return False, "密码必须包含数字"
    if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>/?\\|`~]', password):
        return False, "密码必须包含特殊字符"
    return True, ""


def validate_id_card(id_card: str) -> Tuple[bool, str]:
    """
    校验身份证号格式：15位或18位

    Args:
        id_card: 待校验的身份证号字符串

    Returns:
        (是否有效, 错误提示)
    """
    if not id_card:
        return False, "身份证号不能为空"
    if len(id_card) not in (15, 18):
        return False, "身份证号长度必须为15位或18位"
    if len(id_card) == 18:
        if not id_card[:17].isdigit():
            return False, "身份证号前17位必须为数字"
        if not (id_card[17].isdigit() or id_card[17].upper() == 'X'):
            return False, "身份证号最后一位必须为数字或X"
    elif len(id_card) == 15:
        if not id_card.isdigit():
            return False, "15位身份证号必须全部为数字"
    return True, ""


def validate_string_length(
    value: str,
    min_length: int = 1,
    max_length: int = 255,
    field_name: str = "值"
) -> Tuple[bool, str]:
    """
    校验字符串长度

    Args:
        value: 待校验的字符串
        min_length: 最小长度
        max_length: 最大长度
        field_name: 字段名称，用于错误提示

    Returns:
        (是否有效, 错误提示)
    """
    if not value:
        return False, f"{field_name}不能为空"
    if len(value) < min_length:
        return False, f"{field_name}长度不能少于{min_length}个字符"
    if len(value) > max_length:
        return False, f"{field_name}长度不能超过{max_length}个字符"
    return True, ""


def validate_role(role: str) -> Tuple[bool, str]:
    """
    校验用户角色

    Args:
        role: 角色字符串

    Returns:
        (是否有效, 错误提示)
    """
    valid_roles = {"admin", "organizer", "student"}
    if role not in valid_roles:
        return False, f"角色必须是以下之一：{', '.join(sorted(valid_roles))}"
    return True, ""


def validate_school_level(level: str) -> Tuple[bool, str]:
    """
    校验学校等级

    Args:
        level: 学校等级字符串

    Returns:
        (是否有效, 错误提示)
    """
    valid_levels = {"C9", "985", "211", "other"}
    if level not in valid_levels:
        return False, f"学校等级必须是以下之一：C9, 985, 211, other"
    return True, ""


def validate_gaokao_score(score) -> Tuple[bool, str]:
    """
    校验高考分数：整数，0-750

    Args:
        score: 分数值（可能是字符串或整数）

    Returns:
        (是否有效, 错误提示)
    """
    if score is None:
        return True, ""  # 分数可选
    try:
        score = int(score)
    except (ValueError, TypeError):
        return False, "高考分数必须是整数"
    if score < 0 or score > 750:
        return False, "高考分数范围必须在0-750之间"
    return True, ""


def validate_uid(uid: str) -> Tuple[bool, str]:
    """
    校验UID格式：8位数字字符串

    Args:
        uid: UID字符串

    Returns:
        (是否有效, 错误提示)
    """
    if not uid:
        return False, "UID不能为空"
    if len(uid) != 8:
        return False, "UID必须为8位数字"
    if not uid.isdigit():
        return False, "UID必须全部为数字"
    return True, ""


def sanitize_string(value: str, max_length: int = 1000) -> str:
    """
    清理字符串：去除首尾空白，截断超长字符串

    Args:
        value: 原始字符串
        max_length: 最大长度

    Returns:
        清理后的字符串
    """
    if not value or not isinstance(value, str):
        return ""
    return value.strip()[:max_length]