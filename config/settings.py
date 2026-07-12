"""
配置模块 - 应用全局配置

职责：集中管理所有可配置参数，包括端口、密钥、数据库路径等
安全说明：
- 所有敏感信息（密钥、数据库路径）优先从环境变量读取
- 禁止在代码中硬编码任何生产密钥或默认密码
- 本地开发通过 .env 文件加载，生产环境通过系统环境变量注入
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

# ========== 项目根目录 ==========
# 配置文件的父目录的父目录即为项目根目录，所有产物默认都放在项目目录内
ROOT_DIR = Path(__file__).resolve().parent.parent

# ========== 加载 .env 文件 ==========
# 优先从项目根目录的 .env 文件加载环境变量，便于本地开发
# 生产环境可忽略 .env 文件，直接由系统环境变量覆盖
_ENV_FILE = ROOT_DIR / ".env"
if _ENV_FILE.exists():
    load_dotenv(_ENV_FILE, override=False)

# ========== 服务器配置 ==========
# 服务监听地址，默认 0.0.0.0 允许局域网访问；生产建议配合反向代理使用
SERVER_HOST = os.environ.get("ZHISHIJIE_HOST", "0.0.0.0")
# 服务监听端口，可通过环境变量覆盖
SERVER_PORT = int(os.environ.get("ZHISHIJIE_PORT", "8000"))

# ========== 调试配置 ==========
# DEBUG 模式开关：默认为 False，仅可在开发环境通过 .env 设置为 true
# 生产环境必须保持 False，否则会暴露堆栈等敏感信息
DEBUG = os.environ.get("ZHISHIJIE_DEBUG", "false").lower() in ("true", "1", "yes", "on")

# ========== 安全配置 ==========
# JWT 签名密钥：必须优先从环境变量读取，禁止在代码中硬编码
# 未设置时 fallback 为空字符串，避免随机生成导致 token 重启后全部失效
SECRET_KEY = os.environ.get("ZHISHIJIE_SECRET_KEY", "")

# 启动时检测密钥长度
# 本地开发（DEBUG=True）仅告警，便于快速启动；生产环境（DEBUG=False）必须设置
# 长度 >= 32 的强随机字符串，否则直接抛出异常阻断启动，防止使用弱密钥上线。
if len(SECRET_KEY) < 32:
    if DEBUG:
        logging.warning(
            "【安全告警】ZHISHIJIE_SECRET_KEY 长度不足 32 位或未设置，"
            "JWT 签名安全性较低。请在 .env 文件中设置至少 32 位的随机密钥。"
        )
    else:
        raise RuntimeError(
            "【配置错误】生产环境必须设置 ZHISHIJIE_SECRET_KEY，"
            "且长度至少 32 位。请通过环境变量注入强随机字符串后再启动服务。"
        )

# Token 过期时间（分钟），可通过环境变量覆盖
default_expire = "120"
TOKEN_EXPIRE_MINUTES = int(os.environ.get("ZHISHIJIE_TOKEN_EXPIRE_MINUTES", default_expire))

# ========== 数据库配置 ==========
# SQLite 数据库目录与文件路径，均位于项目根目录下，避免写入系统临时目录
DATABASE_DIR = ROOT_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "zhishijie.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# ========== 目录配置 ==========
# 上传文件、日志、静态资源、文档目录均限定在项目根目录内
UPLOAD_DIR = ROOT_DIR / "uploads"
LOG_DIR = ROOT_DIR / "logs"
STATIC_DIR = ROOT_DIR / "static"
DOCS_DIR = ROOT_DIR / "docs"

# ========== 文件上传配置 ==========
# 允许的图片类型
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
# 允许的文档类型
ALLOWED_DOC_TYPES = {"application/pdf", "image/jpeg", "image/png"}
# 最大文件大小（字节）：5MB
MAX_UPLOAD_SIZE = 5 * 1024 * 1024

# ========== 日志配置 ==========
# 日志级别：DEBUG/INFO/WARNING/ERROR/CRITICAL，默认 INFO
LOG_LEVEL = os.environ.get("ZHISHIJIE_LOG_LEVEL", "INFO")
# 日志文件路径，位于项目根目录 logs/app.log
LOG_FILE = LOG_DIR / "app.log"

# ========== 信誉分配置 ==========
DEFAULT_REPUTATION_SCORE = 100  # 初始信誉分
REPUTATION_LIKE_BONUS = 1       # 被点赞加分
REPUTATION_REPORT_PENALTY = -10  # 被举报扣分（由管理员审核后执行）
REPUTATION_LOW_THRESHOLD = 60   # 低信誉分阈值

# ========== 匹配配置 ==========
MATCHING_POOL_SIZE = 50  # 单次匹配最多返回的候选人数

# ========== 种子数据配置（仅初始化数据库时使用）==========
# 种子账号密码优先从环境变量读取，禁止在生产环境使用默认弱密码
# 生产环境部署前请务必设置以下变量，否则 initialize_database 会创建默认账号
SEED_ADMIN_PASSWORD = os.environ.get("ZHISHIJIE_SEED_ADMIN_PASSWORD", "Test@12345")
SEED_ORGANIZER_PASSWORD = os.environ.get("ZHISHIJIE_SEED_ORGANIZER_PASSWORD", "Test@12345")
SEED_STUDENT_PASSWORD = os.environ.get("ZHISHIJIE_SEED_STUDENT_PASSWORD", "Student@12345")
