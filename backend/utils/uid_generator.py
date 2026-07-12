"""
UID 生成器 - 生成8位唯一数字UID

职责：
- 生成不重复的8位数字UID
- 确保不与数据库中已有UID冲突
"""

import random
from backend.database import execute_query


async def generate_uid() -> str:
    """
    生成8位唯一数字UID

    随机生成8位数字，检查数据库中是否已存在，若重复则重新生成

    Returns:
        8位数字字符串，如 "12345678"
    """
    while True:
        uid = str(random.randint(10000000, 99999999))
        existing = await execute_query(
            "SELECT uid FROM users WHERE uid = ?",
            (uid,)
        )
        if not existing:
            return uid


def generate_uid_sync() -> str:
    """
    同步版本的UID生成（用于非异步上下文）

    Returns:
        8位数字字符串
    """
    return str(random.randint(10000000, 99999999))