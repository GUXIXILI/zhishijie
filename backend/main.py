"""
主入口文件 - 知时节大学生活动日历平台

职责：FastAPI 应用初始化，路由注册，静态文件挂载，服务器启动
"""

import asyncio
import logging
import socket
from contextlib import asynccontextmanager
from typing import List

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import Scope, Receive, Send

from config.settings import (
    ROOT_DIR,
    SERVER_HOST,
    SERVER_PORT,
    DATABASE_PATH,
    LOG_LEVEL,
    STATIC_DIR
)
from backend.database import database, connect as db_connect
from backend.init_db import (
    initialize_database,
    _ensure_activity_columns,
    _ensure_ai_search_log_columns,
    _ensure_reputation_log_columns,
    _ensure_report_columns,
    _ensure_user_columns,
    _ensure_team_columns,
    _backfill_activity_defaults,
)
from backend.middleware.error_handler import register_error_handlers
from backend.utils.logger import setup_logger

# 初始化日志
logger = setup_logger(LOG_LEVEL)


class NoCacheStaticFiles(StaticFiles):
    """
    禁用浏览器缓存的静态文件服务

    开发/演示阶段静态资源（HTML/CSS/JS）频繁更新，
    默认 StaticFiles 会被浏览器长期缓存，导致用户看到过旧版本。
    通过为所有静态响应添加 Cache-Control: no-store 头，确保每次访问都获取最新文件。
    """

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        original_send = send

        async def no_cache_send(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"cache-control", b"no-store, no-cache, must-revalidate, max-age=0"))
                headers.append((b"pragma", b"no-cache"))
                headers.append((b"expires", b"0"))
                message["headers"] = headers
            await original_send(message)

        await super().__call__(scope, receive, no_cache_send)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化数据库，关闭时清理"""
    # 启动前初始化
    if not DATABASE_PATH.exists():
        logger.info("数据库文件不存在，正在初始化...")
        await initialize_database()
        logger.info("数据库初始化完成，种子数据已插入")
    else:
        logger.info(f"使用现有数据库: {DATABASE_PATH}")
        await db_connect()

        # 对已有数据库执行字段迁移，补齐新增列，避免旧库缺少 short_title 等字段导致接口异常
        logger.info("正在执行数据库字段迁移...")
        await _ensure_activity_columns()
        await _ensure_ai_search_log_columns()
        await _ensure_reputation_log_columns()
        await _ensure_report_columns()
        await _ensure_user_columns()
        await _ensure_team_columns()
        # 为旧版默认活动补齐 short_title / registration_end，确保首页与搜索演示数据完整
        await _backfill_activity_defaults()
        logger.info("数据库字段迁移完成")

    # 获取本机 IP 地址信息
    def get_lan_ips() -> List[str]:
        """获取本机所有局域网 IP 地址"""
        ips = []
        try:
            hostname = socket.gethostname()
            addr_info = socket.getaddrinfo(hostname, None)
            for addr in addr_info:
                ip = addr[4][0]
                # 过滤回环地址和IPv6
                if not ip.startswith('127.') and not ip.startswith('::'):
                    if ':' not in ip:  # IPv4 only
                        ips.append(ip)
            # 如果只有一个127开头，也加上
            if not ips:
                ips.append('127.0.0.1')
        except Exception:
            ips.append('127.0.0.1')
        return list(set(ips))

    # 打印访问地址
    print("\n" + "=" * 60)
    print("  知时节 SeasonSense - 大学生活动日历平台")
    print("=" * 60)
    print()
    lan_ips = get_lan_ips()
    print("访问地址:")
    for ip in lan_ips:
        print(f"  http://{ip}:{SERVER_PORT}")
    print()
    print("局域网其他主机请通过上方局域网 IP 访问")
    print("按 Ctrl+C 停止服务器")
    print()

    yield  # 应用运行

    # 关闭时清理
    # 当数据库未连接时（例如初始化后立即关闭），database 可能为 None，需要判空避免异常
    if database is not None:
        await database.disconnect()
    logger.info("服务器已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="知时节 SeasonSense",
    description="大学生活动日历 + 组队匹配 + 交流社区",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 配置（局域网访问需要）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册统一错误处理中间件
register_error_handlers(app)

# 导入路由
from backend.routes import (
    auth,
    activities,
    calendar,
    comments,
    matching,
    favorites,
    chat,
    friends,
    ai,
    admin,
    organizer_verifications,
    ai_search
)

# 注册路由
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(activities.router, prefix="/api/activities", tags=["活动管理"])
app.include_router(organizer_verifications.router, prefix="/api", tags=["举办方资格验证"])
app.include_router(calendar.router, prefix="/api/calendar", tags=["活动日历"])
app.include_router(comments.router, prefix="/api/comments", tags=["评论"])
app.include_router(matching.router, prefix="/api/matching", tags=["组队匹配"])
app.include_router(favorites.router, prefix="/api/favorites", tags=["自选活动"])
app.include_router(chat.router, prefix="/api/chat", tags=["聊天"])
app.include_router(friends.router, prefix="/api/friends", tags=["好友"])
app.include_router(ai.router, prefix="/api/ai", tags=["AI助手"])
app.include_router(ai_search.router, prefix="/api", tags=["AI搜索员"])
app.include_router(admin.router, prefix="/api/admin", tags=["后台管理"])

# 挂载静态文件（前端 HTML/CSS/JS），使用无缓存版本确保开发与演示阶段获取最新资源
if STATIC_DIR.exists():
    app.mount("/", NoCacheStaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    logger.warning(f"静态文件目录不存在: {STATIC_DIR}")


if __name__ == "__main__":
    """直接运行启动服务器"""
    try:
        uvicorn.run(
            "backend.main:app",
            host=SERVER_HOST,
            port=SERVER_PORT,
            reload=False,
            log_level=LOG_LEVEL.lower()
        )
    except KeyboardInterrupt:
        logger.info("收到退出信号，正在关闭...")