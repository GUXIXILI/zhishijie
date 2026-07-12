"""
数据库连接模块 - SQLite 异步连接管理

职责：提供全局数据库连接，支持外键约束，异步操作
"""

import aiosqlite
from typing import Optional
from contextlib import asynccontextmanager

from config.settings import DATABASE_PATH, DATABASE_DIR

# 全局连接对象
database: Optional[aiosqlite.Connection] = None


async def connect() -> aiosqlite.Connection:
    """连接数据库，启用外键约束、WAL 模式与 busy timeout"""
    global database
    DATABASE_DIR.mkdir(exist_ok=True, parents=True)
    conn = await aiosqlite.connect(DATABASE_PATH)
    await conn.execute("PRAGMA foreign_keys = ON")
    # WAL 模式提升并发读写能力；busy_timeout 避免瞬时锁冲突直接报错
    await conn.execute("PRAGMA journal_mode = WAL")
    await conn.execute("PRAGMA busy_timeout = 5000")
    await conn.commit()
    conn.row_factory = aiosqlite.Row
    database = conn
    return conn


async def disconnect():
    """断开数据库连接"""
    global database
    if database is not None:
        await database.close()
        database = None


@asynccontextmanager
async def get_db():
    """获取数据库连接的上下文管理器"""
    global database
    if database is None:
        await connect()
    yield database


async def execute_query(sql: str, params: tuple = ()) -> list:
    """执行查询并返回所有结果行（参数化查询）"""
    async with get_db() as db:
        async with db.execute(sql, params) as cursor:
            return await cursor.fetchall()


async def execute_single(sql: str, params: tuple = ()) -> Optional[aiosqlite.Row]:
    """执行查询并返回单行结果（参数化查询）"""
    async with get_db() as db:
        async with db.execute(sql, params) as cursor:
            return await cursor.fetchone()


async def execute_mutate(sql: str, params: tuple = ()) -> int:
    """执行变更操作（INSERT/UPDATE/DELETE），返回最后插入的行ID"""
    async with get_db() as db:
        cursor = await db.execute(sql, params)
        try:
            await db.commit()
            # 使用 SQLite 原生的 last_insert_rowid() 回查，避免 lastrowid 在并发或
            # 全局连接复用场景下不可靠；INSERT 时返回新行 ID，UPDATE/DELETE 时通常返回 0
            rowid_cursor = await db.execute("SELECT last_insert_rowid()")
            try:
                row = await rowid_cursor.fetchone()
                return row[0] if row else cursor.lastrowid
            finally:
                await rowid_cursor.close()
        finally:
            await cursor.close()


async def execute_script(sql: str):
    """执行SQL脚本（用于建表）"""
    async with get_db() as db:
        await db.executescript(sql)
        await db.commit()