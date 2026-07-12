"""
数据库初始化模块 - 创建所有表并插入种子数据

职责：
- 创建核心数据表
- 插入默认标签、管理员、举办方、学生用户
- 插入默认大事件日历数据
- 插入示例评论和互动数据

所有表结构：
  users, activities, comments, tags, activity_tags, favorites,
  teams, team_members, messages, friendships, reputation_logs, reports,
  organizer_verifications, ai_search_logs, comment_likes
"""

import bcrypt
import logging
from datetime import datetime, timedelta

from backend.database import connect, disconnect, execute_query, execute_single, execute_mutate, execute_script
from backend.utils.uid_generator import generate_uid
from config.settings import (
    SEED_ADMIN_PASSWORD,
    SEED_ORGANIZER_PASSWORD,
    SEED_STUDENT_PASSWORD,
)

logger = logging.getLogger(__name__)

# 默认标签列表
DEFAULT_TAGS = [
    "计算机", "文科", "理科", "工科", "商科",
    "艺术", "语言", "证书", "竞赛", "志愿",
    "公益", "考研", "考公", "创新创业"
]

# 学生种子数据
STUDENTS_SEED = [
    {"username": "student_01", "school": "清华大学", "school_level": "C9", "province": "北京", "gaokao_score": 718, "reputation_score": 100, "skills": "Python,数学建模,机器学习"},
    {"username": "student_02", "school": "北京大学", "school_level": "C9", "province": "北京", "gaokao_score": 715, "reputation_score": 100, "skills": "数据分析,英语,写作"},
    {"username": "student_03", "school": "浙江大学", "school_level": "C9", "province": "浙江", "gaokao_score": 710, "reputation_score": 100, "skills": "Java,产品设计,演讲"},
    {"username": "student_04", "school": "南京大学", "school_level": "C9", "province": "江苏", "gaokao_score": 705, "reputation_score": 100, "skills": "Python,数学建模,数据分析"},
    {"username": "student_05", "school": "武汉大学", "school_level": "985", "province": "湖北", "gaokao_score": 695, "reputation_score": 100, "skills": "C++,算法竞赛,机器学习"},
    {"username": "student_06", "school": "华中科技大学", "school_level": "985", "province": "湖北", "gaokao_score": 690, "reputation_score": 100, "skills": "前端开发,UI设计,产品设计"},
    {"username": "student_07", "school": "上海交通大学", "school_level": "C9", "province": "上海", "gaokao_score": 712, "reputation_score": 50, "skills": "Python,数学建模,英语"},
    {"username": "student_08", "school": "某211大学", "school_level": "211", "province": "江苏", "gaokao_score": 650, "reputation_score": 60, "skills": "Java,数据分析,演讲"},
    {"username": "student_09", "school": "某普通大学", "school_level": "other", "province": "广东", "gaokao_score": 580, "reputation_score": 100, "skills": "写作,摄影,志愿者"},
    {"username": "student_10", "school": "复旦大学", "school_level": "C9", "province": "上海", "gaokao_score": 708, "reputation_score": 100, "skills": "英语,演讲,产品设计"},
]

# 默认大事件日历数据
DEFAULT_ACTIVITIES = [
    {
        "title": "2026年全国硕士研究生招生考试初试",
        "description": "全国统一组织的硕士研究生招生考试初试阶段，涵盖政治、英语、数学及专业课。",
        "start_date": "2026-12-26", "end_date": "2026-12-28",
        "location": "全国各考点", "tag_names": ["考研", "文科", "理科", "工科", "商科"]
    },
    {
        "title": "2026年国家公务员考试",
        "description": "中央机关及其直属机构考试录用公务员公共科目笔试。",
        "start_date": "2026-11-29", "end_date": "2026-11-29",
        "location": "全国各考点", "tag_names": ["考公", "文科"]
    },
    {
        "title": "2026年12月英语四六级考试",
        "description": "全国大学英语四级(CET-4)和六级(CET-6)考试。",
        "start_date": "2026-12-12", "end_date": "2026-12-12",
        "location": "各高校考点", "tag_names": ["语言", "证书"]
    },
    {
        "title": "2027年6月英语四六级考试",
        "description": "全国大学英语四级(CET-4)和六级(CET-6)考试。",
        "start_date": "2027-06-12", "end_date": "2027-06-12",
        "location": "各高校考点", "tag_names": ["语言", "证书"]
    },
    {
        "title": "2026年9月全国计算机等级考试",
        "description": "全国计算机等级考试(NCRE)，涵盖计算机基础、程序设计、数据库等科目。",
        "start_date": "2026-09-26", "end_date": "2026-09-28",
        "location": "全国各考点", "tag_names": ["计算机", "证书"]
    },
    {
        "title": "2026年3月全国计算机等级考试",
        "description": "全国计算机等级考试(NCRE)上半年考试。",
        "start_date": "2026-03-28", "end_date": "2026-03-30",
        "location": "全国各考点", "tag_names": ["计算机", "证书"]
    },
    {
        "title": "2026年11月教师资格证笔试",
        "description": "中小学教师资格考试笔试，包括综合素质、教育知识与能力等科目。",
        "start_date": "2026-11-07", "end_date": "2026-11-07",
        "location": "全国各考点", "tag_names": ["证书", "文科"]
    },
    {
        "title": "2026年3月教师资格证笔试",
        "description": "中小学教师资格考试上半年笔试。",
        "start_date": "2026-03-14", "end_date": "2026-03-14",
        "location": "全国各考点", "tag_names": ["证书", "文科"]
    },
    {
        "title": "2026年普通话等级考试",
        "description": "全国普通话水平测试(PSC)，评估应试人普通话规范程度和熟练程度。",
        "start_date": "2026-05-16", "end_date": "2026-05-16",
        "location": "各高校及测试站", "tag_names": ["语言", "证书"]
    },
    {
        "title": "2026年全国大学生英语竞赛",
        "description": "全国大学生英语竞赛(NECCS)，面向全国高校非英语专业和英语专业学生。",
        "start_date": "2026-04-12", "end_date": "2026-04-12",
        "location": "各高校考点", "tag_names": ["竞赛", "语言"]
    },
    {
        "title": "2026年挑战杯全国大学生课外学术科技作品竞赛",
        "description": "被誉为中国大学生科技创新创业的奥林匹克盛会，涵盖自然科学、科技发明、哲学社科等领域。",
        "start_date": "2026-03-01", "end_date": "2026-06-15",
        "location": "全国", "tag_names": ["竞赛", "创新创业", "工科", "理科", "文科"]
    },
    {
        "title": "2026年中国国际互联网+大学生创新创业大赛",
        "description": "中国最大规模的大学生创新创业赛事，推动高校创新创业教育改革。",
        "start_date": "2026-04-01", "end_date": "2026-10-15",
        "location": "全国", "tag_names": ["竞赛", "创新创业", "工科", "商科", "计算机"]
    },
    {
        "title": "2026年全国大学生数学建模竞赛",
        "description": "全国大学生数学建模竞赛(CUMCM)，三人组队，72小时内完成数学建模论文。",
        "start_date": "2026-09-10", "end_date": "2026-09-13",
        "location": "各高校", "tag_names": ["竞赛", "理科", "工科", "计算机"]
    },
    {
        "title": "2026年ACM-ICPC国际大学生程序设计竞赛",
        "description": "国际大学生程序设计竞赛(ACM-ICPC)，全球最具影响力的大学生程序设计竞赛。",
        "start_date": "2026-10-15", "end_date": "2026-10-15",
        "location": "各赛区", "tag_names": ["竞赛", "计算机", "工科"]
    },
    {
        "title": "2026年软考（上半年）",
        "description": "计算机技术与软件专业技术资格（水平）考试，包括程序员、软件设计师、系统分析师等。",
        "start_date": "2026-05-23", "end_date": "2026-05-23",
        "location": "全国各考点", "tag_names": ["计算机", "证书", "工科"]
    },
    {
        "title": "2026年软考（下半年）",
        "description": "计算机技术与软件专业技术资格（水平）考试下半年。",
        "start_date": "2026-11-07", "end_date": "2026-11-07",
        "location": "全国各考点", "tag_names": ["计算机", "证书", "工科"]
    },
    {
        "title": "2026年注册会计师考试",
        "description": "注册会计师全国统一考试(CPA)，包括会计、审计、财务成本管理、经济法、税法、公司战略等科目。",
        "start_date": "2026-08-28", "end_date": "2026-08-30",
        "location": "全国各考点", "tag_names": ["证书", "商科"]
    },
    {
        "title": "2026年法律职业资格考试",
        "description": "国家统一法律职业资格考试（法考），法律职业从业资格考试。",
        "start_date": "2026-09-19", "end_date": "2026-09-20",
        "location": "全国各考点", "tag_names": ["证书", "文科"]
    },
    {
        "title": "2026年公务员省考联考",
        "description": "全国多省份统一组织的公务员招录考试笔试。",
        "start_date": "2026-03-28", "end_date": "2026-03-28",
        "location": "各省考点", "tag_names": ["考公", "文科"]
    },
    {
        "title": "2026年全国大学生电子设计竞赛",
        "description": "全国大学生电子设计竞赛，涵盖模拟电子、数字电子、嵌入式系统等领域。",
        "start_date": "2026-08-05", "end_date": "2026-08-08",
        "location": "各赛区", "tag_names": ["竞赛", "工科", "计算机"]
    },
]

# 为默认活动补充增强字段默认值，保证演示数据更完整
for _activity in DEFAULT_ACTIVITIES:
    _activity.setdefault("organizer_unit", "教育部/相关主办单位")
    _activity.setdefault("awards", "")
    _activity.setdefault("winners_count", 0)
    _activity.setdefault("prize_description", "")
    _activity.setdefault("poster_url", "")
    _activity.setdefault("registration_url", "")
    _activity.setdefault("target_school_levels", "不限")
    _activity.setdefault("source", "manual")
    # 任务 2：为默认活动生成短标题与报名截止日期
    _activity.setdefault(
        "short_title",
        _activity["title"]
        .replace("2026年", "")
        .replace("2027年", "")
        .replace("全国", "")
        .replace("（上半年）", "")
        .replace("（下半年）", "")
        .strip()
    )
    # 报名截止日默认设为开始日期前 30 天，若解析失败则回退到开始日期
    _start_date = _activity.get("start_date", "")
    if _start_date:
        try:
            _start_dt = datetime.strptime(_start_date, "%Y-%m-%d")
            _activity.setdefault(
                "registration_end",
                (_start_dt - timedelta(days=30)).strftime("%Y-%m-%d")
            )
        except Exception:
            _activity.setdefault("registration_end", _start_date)
    else:
        _activity.setdefault("registration_end", "")

# 为部分重点赛事填充奖项示例，增强演示效果
for _activity in DEFAULT_ACTIVITIES:
    if "挑战杯" in _activity["title"]:
        _activity["awards"] = "特等奖、一等奖、二等奖、三等奖"
        _activity["winners_count"] = 500
        _activity["prize_description"] = "荣誉证书及奖杯"
        _activity["organizer_unit"] = "共青团中央、中国科协、教育部、全国学联"
    elif "互联网+" in _activity["title"]:
        _activity["awards"] = "金奖、银奖、铜奖"
        _activity["winners_count"] = 1000
        _activity["prize_description"] = "奖金、证书、投融资对接机会"
        _activity["organizer_unit"] = "教育部、中央统战部、中央网信办、国家发改委等"
    elif "数学建模" in _activity["title"]:
        _activity["awards"] = "全国一等奖、全国二等奖、省一等奖、省二等奖"
        _activity["winners_count"] = 2000
        _activity["prize_description"] = "获奖证书"
        _activity["organizer_unit"] = "中国工业与应用数学学会"


def get_create_tables_sql() -> str:
    """
    获取创建所有12张表的SQL语句

    Returns:
        完整的建表SQL脚本
    """
    return """
    CREATE TABLE IF NOT EXISTS users (
        uid TEXT PRIMARY KEY,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('admin', 'organizer', 'student')),
        -- roles 支持多角色共存，格式为逗号分隔的角色列表，如 "student,organizer"
        -- 保留单 role 字段用于旧数据兼容及默认主角色展示
        roles TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        email TEXT DEFAULT '',
        school TEXT DEFAULT '',
        school_level TEXT DEFAULT '' CHECK(school_level IN ('', 'C9', '985', '211', 'other')),
        province TEXT DEFAULT '',
        gaokao_score INTEGER DEFAULT 0,
        reputation_score INTEGER DEFAULT 100,
        avatar TEXT DEFAULT '',
        bio TEXT DEFAULT '',
        -- 技能标签，逗号分隔，用于组队匹配
        skills TEXT DEFAULT '',
        -- 资料是否完整：0=未完善（游客），1=已完善
        profile_completed INTEGER DEFAULT 0,
        -- 是否为游客：1=游客（未完善资料），0=普通用户
        is_guest INTEGER DEFAULT 0,
        is_banned INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        -- 活动短标题/简称，用于时间轴、卡片等位置展示，避免长标题截断
        short_title TEXT DEFAULT '',
        description TEXT DEFAULT '',
        publisher_id TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        registration_start TEXT DEFAULT '',
        registration_end TEXT DEFAULT '',
        official_url TEXT DEFAULT '',
        reward_description TEXT DEFAULT '',
        -- 活动内容完整性增强：奖项设置、获奖人数、奖品描述
        awards TEXT DEFAULT '',
        winners_count INTEGER DEFAULT 0,
        prize_description TEXT DEFAULT '',
        -- 活动海报、报名链接、主办单位、适合学校等级
        poster_url TEXT DEFAULT '',
        registration_url TEXT DEFAULT '',
        organizer_unit TEXT DEFAULT '',
        target_school_levels TEXT DEFAULT '',
        -- 活动来源：manual（手动发布）、ai_search（AI 搜索生成）
        source TEXT DEFAULT 'manual',
        -- 活动状态：active（已上线）、draft（草稿待审）、cancelled（已取消）
        status TEXT DEFAULT 'active' CHECK(status IN ('active', 'draft', 'cancelled')),
        thumbnail_url TEXT DEFAULT '',
        contact TEXT DEFAULT '',
        is_default INTEGER DEFAULT 0,
        location TEXT DEFAULT '',
        activity_type TEXT DEFAULT 'default',
        max_participants INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (publisher_id) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        activity_id INTEGER NOT NULL,
        user_uid TEXT NOT NULL,
        content TEXT NOT NULL,
        parent_id INTEGER DEFAULT 0,
        likes INTEGER DEFAULT 0,
        reports_count INTEGER DEFAULT 0,
        is_deleted INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS tags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        color TEXT DEFAULT '#3B82F6',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS activity_tags (
        activity_id INTEGER NOT NULL,
        tag_id INTEGER NOT NULL,
        PRIMARY KEY (activity_id, tag_id),
        FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
        FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uid TEXT NOT NULL,
        activity_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_uid, activity_id),
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE,
        FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        activity_id INTEGER NOT NULL,
        leader_uid TEXT NOT NULL,
        description TEXT DEFAULT '',
        -- 队伍所需技能标签，逗号分隔
        required_tags TEXT DEFAULT '',
        max_members INTEGER DEFAULT 5,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
        FOREIGN KEY (leader_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS team_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id INTEGER NOT NULL,
        user_uid TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'member',
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'accepted')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(team_id, user_uid),
        FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_uid TEXT NOT NULL,
        channel_type TEXT NOT NULL CHECK(channel_type IN ('world', 'team', 'private')),
        channel_id TEXT NOT NULL DEFAULT '',
        content TEXT NOT NULL,
        is_read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (sender_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS friendships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uid TEXT NOT NULL,
        friend_uid TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'accepted', 'rejected', 'blocked')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_uid, friend_uid),
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE,
        FOREIGN KEY (friend_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS reputation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uid TEXT NOT NULL,
        change_amount INTEGER NOT NULL,
        reason TEXT DEFAULT '',
        related_id INTEGER DEFAULT 0,
        operator_uid TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reporter_uid TEXT NOT NULL,
        -- 被举报对象类型：comment / user / activity
        target_type TEXT NOT NULL CHECK(target_type IN ('comment', 'user', 'activity')),
        -- 被举报对象 ID（如评论 ID、活动 ID）
        target_id INTEGER NOT NULL,
        -- 被举报人 UID（用于处罚时定位用户），comment/activity 举报时自动填充
        target_uid TEXT DEFAULT '',
        -- 关联活动 ID（comment 举报时自动填充）
        activity_id INTEGER DEFAULT 0,
        reason TEXT DEFAULT '',
        -- 举报证据/补充说明，后续可支持图片/截图 URL
        evidence TEXT DEFAULT '',
        -- 处理结果备注，说明管理员为何采纳或驳回
        handler_note TEXT DEFAULT '',
        -- 审核意见（与 handler_note 同义，优先使用 review_note）
        review_note TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected', 'resolved')),
        handler_uid TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (reporter_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    -- 举办方资格验证申请表
    CREATE TABLE IF NOT EXISTS organizer_verifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_uid TEXT NOT NULL,
        -- 组织/机构名称
        organizer_name TEXT NOT NULL,
        -- 联系人姓名
        contact_name TEXT DEFAULT '',
        -- 联系方式（手机/邮箱）
        contact_info TEXT DEFAULT '',
        -- 资质证明描述或 URL
        qualification TEXT DEFAULT '',
        -- 身份证明（举办方负责人）
        id_card TEXT DEFAULT '',
        -- 申请状态：pending/approved/rejected
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
        -- 管理员审核意见
        review_note TEXT DEFAULT '',
        handler_uid TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE,
        UNIQUE(user_uid)
    );

    -- AI 搜索日志表：记录每次 AI 搜索任务及生成的活动数量
    CREATE TABLE IF NOT EXISTS ai_search_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        -- 触发者 UID（管理员或定时任务 system）
        operator_uid TEXT DEFAULT 'system',
        -- 搜索关键词/查询条件
        query TEXT DEFAULT '',
        -- 搜索结果摘要（JSON 字符串）
        result_summary TEXT DEFAULT '',
        -- 搜索结果条目数量
        result_count INTEGER DEFAULT 0,
        -- 生成的活动数量
        generated_count INTEGER DEFAULT 0,
        -- 任务状态：pending/success/failed
        status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'success', 'failed')),
        -- 错误信息
        error_message TEXT DEFAULT '',
        -- 耗时（毫秒）
        cost_ms INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS comment_likes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        comment_id INTEGER NOT NULL,
        user_uid TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(comment_id, user_uid),
        FOREIGN KEY (comment_id) REFERENCES comments(id) ON DELETE CASCADE,
        FOREIGN KEY (user_uid) REFERENCES users(uid) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_activities_start_date ON activities(start_date);
    CREATE INDEX IF NOT EXISTS idx_activities_publisher ON activities(publisher_id);
    CREATE INDEX IF NOT EXISTS idx_comments_activity ON comments(activity_id);
    CREATE INDEX IF NOT EXISTS idx_comments_user ON comments(user_uid);
    CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_uid);
    CREATE INDEX IF NOT EXISTS idx_team_members_team ON team_members(team_id);
    CREATE INDEX IF NOT EXISTS idx_team_members_user ON team_members(user_uid);
    CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel_type, channel_id);
    CREATE INDEX IF NOT EXISTS idx_messages_sender ON messages(sender_uid);
    CREATE INDEX IF NOT EXISTS idx_friendships_user ON friendships(user_uid);
    CREATE INDEX IF NOT EXISTS idx_friendships_friend ON friendships(friend_uid);
    CREATE INDEX IF NOT EXISTS idx_reputation_logs_user ON reputation_logs(user_uid);
    CREATE INDEX IF NOT EXISTS idx_reports_target ON reports(target_type, target_id);
    CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status);
    CREATE INDEX IF NOT EXISTS idx_organizer_verifications_user ON organizer_verifications(user_uid);
    CREATE INDEX IF NOT EXISTS idx_organizer_verifications_status ON organizer_verifications(status);
    CREATE INDEX IF NOT EXISTS idx_ai_search_logs_created ON ai_search_logs(created_at);
    CREATE INDEX IF NOT EXISTS idx_comment_likes_comment ON comment_likes(comment_id);
    CREATE INDEX IF NOT EXISTS idx_comment_likes_user ON comment_likes(user_uid);
    """


async def _ensure_activity_columns() -> None:
    """
    向后兼容：为已存在的 activities 表补充增强字段

    本函数通过 PRAGMA table_info 检查当前表结构，仅当字段不存在时才执行
    ALTER TABLE ADD COLUMN，避免重复添加导致的错误。

    任务 2 新增：short_title（活动短标题/简称）、registration_end（报名截止日期）。
    """
    columns_to_add = [
        ("short_title", "TEXT DEFAULT ''"),
        ("registration_end", "TEXT DEFAULT ''"),
        ("awards", "TEXT DEFAULT ''"),
        ("winners_count", "INTEGER DEFAULT 0"),
        ("prize_description", "TEXT DEFAULT ''"),
        ("poster_url", "TEXT DEFAULT ''"),
        ("registration_url", "TEXT DEFAULT ''"),
        ("organizer_unit", "TEXT DEFAULT ''"),
        ("target_school_levels", "TEXT DEFAULT ''"),
        ("source", "TEXT DEFAULT 'manual'"),
    ]

    rows = await execute_query("PRAGMA table_info(activities)")
    existing_columns = {row["name"] for row in rows}

    for column_name, column_def in columns_to_add:
        if column_name not in existing_columns:
            await execute_mutate(
                f"ALTER TABLE activities ADD COLUMN {column_name} {column_def}"
            )
            logger.info(f"activities 表新增字段: {column_name}")


async def _ensure_ai_search_log_columns() -> None:
    """
    向后兼容：为已存在的 ai_search_logs 表补充任务 5 所需字段

    若旧数据库中该表缺少 result_count / error_message / updated_at 等字段，
    则通过 ALTER TABLE ADD COLUMN 补齐，避免重建数据库。
    """
    columns_to_add = [
        ("operator_uid", "TEXT DEFAULT 'system'"),
        ("result_summary", "TEXT DEFAULT ''"),
        ("result_count", "INTEGER DEFAULT 0"),
        ("generated_count", "INTEGER DEFAULT 0"),
        ("error_message", "TEXT DEFAULT ''"),
        ("cost_ms", "INTEGER DEFAULT 0"),
        ("updated_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
    ]

    rows = await execute_query("PRAGMA table_info(ai_search_logs)")
    existing_columns = {row["name"] for row in rows}

    for column_name, column_def in columns_to_add:
        if column_name not in existing_columns:
            await execute_mutate(
                f"ALTER TABLE ai_search_logs ADD COLUMN {column_name} {column_def}"
            )
            logger.info(f"ai_search_logs 表新增字段: {column_name}")


async def _ensure_reputation_log_columns() -> None:
    """
    向后兼容：为已存在的 reputation_logs 表补充任务 6 所需字段

    若旧数据库中该表缺少 related_report_id 字段，则通过 ALTER TABLE ADD COLUMN 补齐。
    """
    columns_to_add = [
        ("related_report_id", "INTEGER DEFAULT 0"),
    ]

    rows = await execute_query("PRAGMA table_info(reputation_logs)")
    existing_columns = {row["name"] for row in rows}

    for column_name, column_def in columns_to_add:
        if column_name not in existing_columns:
            await execute_mutate(
                f"ALTER TABLE reputation_logs ADD COLUMN {column_name} {column_def}"
            )
            logger.info(f"reputation_logs 表新增字段: {column_name}")


async def _ensure_report_columns() -> None:
    """
    向后兼容：为已存在的 reports 表补充任务 6 所需字段

    若旧数据库中该表缺少 target_uid / activity_id / review_note 等字段，
    则通过 ALTER TABLE ADD COLUMN 补齐，避免重建数据库。
    """
    columns_to_add = [
        ("target_uid", "TEXT DEFAULT ''"),
        ("activity_id", "INTEGER DEFAULT 0"),
        ("review_note", "TEXT DEFAULT ''"),
    ]

    rows = await execute_query("PRAGMA table_info(reports)")
    existing_columns = {row["name"] for row in rows}

    for column_name, column_def in columns_to_add:
        if column_name not in existing_columns:
            await execute_mutate(
                f"ALTER TABLE reports ADD COLUMN {column_name} {column_def}"
            )
            logger.info(f"reports 表新增字段: {column_name}")


async def _ensure_user_columns() -> None:
    """
    向后兼容：为已存在的 users 表补充技能标签字段及任务 2 游客相关字段

    任务 7 新增 skills 字段（逗号分隔）。
    任务 2 新增 profile_completed（资料是否完整）、is_guest（是否为游客）。
    若旧数据库不存在则通过 ALTER TABLE ADD COLUMN 补齐。
    """
    rows = await execute_query("PRAGMA table_info(users)")
    existing_columns = {row["name"] for row in rows}

    columns_to_add = [
        ("skills", "TEXT DEFAULT ''"),
        ("profile_completed", "INTEGER DEFAULT 0"),
        ("is_guest", "INTEGER DEFAULT 0"),
    ]

    for column_name, column_def in columns_to_add:
        if column_name not in existing_columns:
            await execute_mutate(
                f"ALTER TABLE users ADD COLUMN {column_name} {column_def}"
            )
            logger.info(f"users 表新增字段: {column_name}")


async def _ensure_team_columns() -> None:
    """
    向后兼容：为已存在的 teams 表补充所需技能标签字段

    任务 7 新增 required_tags 字段（逗号分隔），若旧数据库不存在则通过
    ALTER TABLE ADD COLUMN 补齐。
    """
    rows = await execute_query("PRAGMA table_info(teams)")
    existing_columns = {row["name"] for row in rows}

    if "required_tags" not in existing_columns:
        await execute_mutate(
            "ALTER TABLE teams ADD COLUMN required_tags TEXT DEFAULT ''"
        )
        logger.info("teams 表新增字段: required_tags")


async def _backfill_activity_defaults() -> None:
    """
    向后兼容：为已存在的默认活动数据补齐 short_title 与 registration_end

    旧数据库中默认活动可能缺少增强字段，导致首页、搜索页、日历时间轴展示异常。
    本函数仅更新 is_default=1 且字段为空的活动，避免覆盖用户手动发布的数据。
    """
    rows = await execute_query(
        """SELECT id, title, start_date FROM activities
           WHERE is_default = 1
             AND (short_title = '' OR short_title IS NULL
                  OR registration_end = '' OR registration_end IS NULL)"""
    )
    for row in rows:
        activity_id = row["id"]
        title = row["title"] or ""
        start_date = row["start_date"] or ""

        short_title = (
            title
            .replace("2026年", "")
            .replace("2027年", "")
            .replace("全国", "")
            .replace("（上半年）", "")
            .replace("（下半年）", "")
            .strip()
        )

        registration_end = start_date
        if start_date:
            try:
                start_dt = datetime.strptime(start_date, "%Y-%m-%d")
                registration_end = (start_dt - timedelta(days=30)).strftime("%Y-%m-%d")
            except Exception:
                pass

        await execute_mutate(
            "UPDATE activities SET short_title = ?, registration_end = ? WHERE id = ?",
            (short_title, registration_end, activity_id)
        )
        logger.info(f"默认活动数据补齐: id={activity_id}, short_title={short_title}")


async def initialize_database() -> None:
    """
    初始化数据库：
    1. 连接数据库
    2. 创建所有表
    3. 插入种子数据（管理员、举办方、学生、标签、默认活动）
    4. 断开数据库连接
    """
    logger.info("开始初始化数据库...")

    await connect()

    try:
        logger.info("正在创建数据库表...")
        create_sql = get_create_tables_sql()
        await execute_script(create_sql)
        logger.info("数据库表创建完成")

        # 向后兼容：确保旧数据库也包含活动内容增强字段
        await _ensure_activity_columns()
        logger.info("activities 表字段校验完成")

        # 向后兼容：确保 ai_search_logs 表包含任务 5 所需字段
        await _ensure_ai_search_log_columns()
        logger.info("ai_search_logs 表字段校验完成")

        # 向后兼容：确保 reputation_logs / reports 表包含任务 6 所需字段
        await _ensure_reputation_log_columns()
        logger.info("reputation_logs 表字段校验完成")
        await _ensure_report_columns()
        logger.info("reports 表字段校验完成")

        # 向后兼容：确保 users 表包含任务 7 所需 skills 字段
        await _ensure_user_columns()
        logger.info("users 表字段校验完成")

        # 向后兼容：确保 teams 表包含任务 7 所需 required_tags 字段
        await _ensure_team_columns()
        logger.info("teams 表字段校验完成")

        await insert_seed_data()
        logger.info("种子数据插入完成")

    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        raise
    finally:
        await disconnect()


async def insert_seed_data() -> None:
    """
    插入种子数据：标签、管理员、举办方、学生、默认活动
    """
    logger.info("正在插入默认标签...")
    for tag_name in DEFAULT_TAGS:
        existing = await execute_single(
            "SELECT id FROM tags WHERE name = ?",
            (tag_name,)
        )
        if not existing:
            await execute_mutate(
                "INSERT INTO tags (name) VALUES (?)",
                (tag_name,)
            )

    logger.info("正在插入管理员用户...")
    admin_uid = await _insert_user_if_not_exists(
        username="admin",
        password=SEED_ADMIN_PASSWORD,
        role="admin",
        phone="13800000001",
        email="admin@zhishijie.com",
        school="知时节平台",
        school_level="",
        province="北京",
        gaokao_score=0,
        reputation_score=100
    )

    logger.info("正在插入举办方用户...")
    organizer_uid = await _insert_user_if_not_exists(
        username="organizer_test",
        password=SEED_ORGANIZER_PASSWORD,
        role="organizer",
        phone="13800000002",
        email="organizer@zhishijie.com",
        school="知时节认证机构",
        school_level="",
        province="北京",
        gaokao_score=0,
        reputation_score=100,
        roles="organizer"
    )
    # 为举办方测试账号自动插入一条已通过的资格验证记录，方便演示
    existing_verification = await execute_single(
        "SELECT id FROM organizer_verifications WHERE user_uid = ?",
        (organizer_uid,)
    )
    if not existing_verification:
        await execute_mutate(
            """INSERT INTO organizer_verifications (
                user_uid, organizer_name, contact_name, contact_info,
                qualification, status, review_note, handler_uid
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                organizer_uid, "知时节认证机构", "测试举办方",
                "13800000002", "平台认证测试机构", "approved",
                "种子数据自动通过", admin_uid
            )
        )

    logger.info("正在插入学生用户...")
    student_uids = []
    for student in STUDENTS_SEED:
        uid = await _insert_user_if_not_exists(
            username=student["username"],
            password=SEED_STUDENT_PASSWORD,
            role="student",
            phone="",
            email="",
            school=student["school"],
            school_level=student["school_level"],
            province=student["province"],
            gaokao_score=student["gaokao_score"],
            reputation_score=student["reputation_score"],
            skills=student.get("skills", "")
        )
        student_uids.append(uid)

    logger.info("正在插入默认活动日历...")
    for activity in DEFAULT_ACTIVITIES:
        await _insert_activity_if_not_exists(
            title=activity["title"],
            description=activity["description"],
            publisher_id=admin_uid,
            start_date=activity["start_date"],
            end_date=activity["end_date"],
            is_default=1,
            location=activity["location"],
            tag_names=activity["tag_names"],
            source=activity.get("source", "manual"),
            awards=activity.get("awards", ""),
            winners_count=activity.get("winners_count", 0),
            prize_description=activity.get("prize_description", ""),
            poster_url=activity.get("poster_url", ""),
            registration_url=activity.get("registration_url", ""),
            organizer_unit=activity.get("organizer_unit", ""),
            target_school_levels=activity.get("target_school_levels", ""),
            short_title=activity.get("short_title", ""),
            registration_end=activity.get("registration_end", "")
        )

    # 插入示例举报记录（用于演示管理员审核扣分流程）
    existing_report = await execute_single(
        "SELECT id FROM reports WHERE reporter_uid = ? AND target_id = ? AND target_type = 'comment'",
        (admin_uid, 9999)
    )
    if not existing_report:
        await execute_mutate(
            """INSERT INTO reports (
                reporter_uid, target_type, target_id, target_uid, activity_id,
                reason, evidence, status, handler_uid, handler_note, review_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                admin_uid, "comment", 9999, "", 0,
                "示例举报：垃圾广告", "包含外部链接", "pending", "", "", ""
            )
        )

    logger.info(f"种子数据插入完成: 管理员={admin_uid}, 举办方={organizer_uid}, 学生={len(student_uids)}人")


async def _insert_user_if_not_exists(
    username: str,
    password: str,
    role: str,
    phone: str,
    email: str,
    school: str,
    school_level: str,
    province: str,
    gaokao_score: int,
    reputation_score: int,
    roles: str = "",
    skills: str = "",
    profile_completed: int = 1,
    is_guest: int = 0
) -> str:
    """
    插入用户（如果不存在），生成唯一UID

    Args:
        username: 用户名
        password: 明文密码（将使用bcrypt加密）
        role: 角色
        phone: 手机号
        email: 邮箱
        school: 学校
        school_level: 学校等级
        province: 省份
        gaokao_score: 高考分数
        reputation_score: 信誉分
        roles: 多角色列表（逗号分隔），为空时默认使用单 role
        skills: 技能标签（逗号分隔）
        profile_completed: 资料是否完整（1=完整，0=未完善）
        is_guest: 是否为游客（1=游客，0=普通用户）

    Returns:
        用户的UID
    """
    existing = await execute_single(
        "SELECT uid FROM users WHERE username = ?",
        (username,)
    )
    if existing:
        return existing["uid"]

    # 使用统一的 UID 生成器（内部已做唯一性检查），避免此处重复实现冲突检测逻辑
    uid = await generate_uid()

    hashed_password = bcrypt.hashpw(
        password.encode('utf-8'),
        bcrypt.gensalt()
    ).decode('utf-8')

    # roles 为空时，默认与 role 保持一致，保证兼容性
    roles_value = roles if roles else role

    await execute_mutate(
        """INSERT INTO users (
            uid, username, password, role, roles, phone, email,
            school, school_level, province, gaokao_score, reputation_score,
            skills, profile_completed, is_guest
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            uid, username, hashed_password, role, roles_value, phone, email,
            school, school_level, province, gaokao_score, reputation_score,
            skills, profile_completed, is_guest
        )
    )
    return uid


async def _insert_activity_if_not_exists(
    title: str,
    description: str,
    publisher_id: str,
    start_date: str,
    end_date: str,
    is_default: int,
    location: str,
    tag_names: list,
    source: str = "manual",
    status: str = "active",
    awards: str = "",
    winners_count: int = 0,
    prize_description: str = "",
    poster_url: str = "",
    registration_url: str = "",
    organizer_unit: str = "",
    target_school_levels: str = "",
    short_title: str = "",
    registration_end: str = ""
) -> int:
    """
    插入活动（如果不存在），并关联合适的标签

    Args:
        title: 活动标题
        description: 活动描述
        publisher_id: 发布者UID
        start_date: 开始日期
        end_date: 结束日期
        is_default: 是否为默认活动
        location: 地点
        tag_names: 标签名称列表
        source: 活动来源（manual / ai_search）
        status: 活动状态
        awards: 奖项设置
        winners_count: 获奖人数
        prize_description: 奖品描述
        poster_url: 活动海报 URL
        registration_url: 报名链接
        organizer_unit: 主办单位
        target_school_levels: 适合学校等级（逗号分隔）
        short_title: 活动短标题/简称
        registration_end: 报名截止日期

    Returns:
        活动ID
    """
    existing = await execute_single(
        "SELECT id FROM activities WHERE title = ? AND is_default = 1",
        (title,)
    )
    if existing:
        return existing["id"]

    activity_id = await execute_mutate(
        """INSERT INTO activities (
            title, short_title, description, publisher_id, start_date, end_date,
            registration_end, is_default, location, source, status,
            awards, winners_count, prize_description, poster_url,
            registration_url, organizer_unit, target_school_levels
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            title, short_title, description, publisher_id, start_date, end_date,
            registration_end, is_default, location, source, status,
            awards, winners_count, prize_description, poster_url,
            registration_url, organizer_unit, target_school_levels
        )
    )

    for tag_name in tag_names:
        tag = await execute_single(
            "SELECT id FROM tags WHERE name = ?",
            (tag_name,)
        )
        if tag:
            await execute_mutate(
                "INSERT OR IGNORE INTO activity_tags (activity_id, tag_id) VALUES (?, ?)",
                (activity_id, tag["id"])
            )

    return activity_id