"""
认证服务 - 注册/登录/登出业务逻辑

职责：
- 用户注册（校验唯一性、生成UID、bcrypt加密密码）
- 用户登录（验证密码、生成JWT token）
- 用户登出
- 个人信息查询与更新

字段映射说明（前端 → 后端）：
- name / nickname / username → username
- school_name → school
- school_region → province
- school_level 值 "其他" → "other"
- id / uid → uid
"""

import re
import bcrypt
from typing import Optional

from backend.dal import user_dal
from backend.utils.auth import create_access_token
from backend.utils.uid_generator import generate_uid
from backend.utils.validators import validate_phone, validate_email, validate_password_strength, validate_role
from backend.utils.role import parse_roles, add_role, get_primary_role


# 允许使用的 URL 协议白名单，防止 javascript: 等危险协议导致 XSS/属性注入
_ALLOWED_URL_SCHEMES = {"http", "https", "mailto", "data"}


def _sanitize_url(url: str) -> str:
    """
    过滤危险 URL 协议

    头像字段允许 data: 图片（前端可直接展示 base64），但禁止 javascript: 等危险协议。
    """
    if not url:
        return ""
    url = url.strip()
    match = re.match(r'^([a-zA-Z][a-zA-Z0-9+.-]*):', url)
    if match:
        scheme = match.group(1).lower()
        if scheme not in _ALLOWED_URL_SCHEMES:
            return ""
    return url


def _parse_skills(skills_value) -> list:
    """
    将逗号分隔的技能字符串解析为列表

    Args:
        skills_value: 逗号分隔的技能字符串或列表

    Returns:
        技能标签列表
    """
    if not skills_value:
        return []
    if isinstance(skills_value, list):
        return [str(s).strip() for s in skills_value if str(s).strip()]
    if isinstance(skills_value, str):
        return [s.strip() for s in skills_value.split(",") if s.strip()]
    return []


def _hash_password(password: str) -> str:
    """bcrypt加密密码"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def _verify_password(password: str, password_hash: str) -> bool:
    """验证密码"""
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))


def _normalize_school_level(level: str) -> str:
    """
    统一学校等级字段

    前端下拉框可能传 "其他"，需要映射为数据库存储的 "other"
    """
    if level == "其他":
        return "other"
    return level


def _is_profile_completed(role: str, school: str, school_level: str,
                          province: str, gaokao_score: Optional[int]) -> bool:
    """
    判断用户资料是否已完善

    学生需要填写学校、学校等级、地区以及高考分数；
    举办方需要填写举办方名称（映射为学校字段）。
    """
    school = (school or "").strip()
    province = (province or "").strip()
    if role == "student":
        return bool(
            school and school_level and province
            and gaokao_score is not None and gaokao_score > 0
        )
    if role == "organizer":
        return bool(school)
    return bool(school and province)


def _build_user_response(user: dict) -> dict:
    """
    构造返回给前端的用户对象

    同时提供前端字段（name/school_name/school_region/id）与后端字段（username/school/province/uid）
    保证 app.js、activity.js、matching.js 等地方都能正确解析
    """
    # 基于 roles 字段解析角色集合，为空时回退到单 role 字段
    user_roles = parse_roles(user)
    primary_role = get_primary_role(user)

    return {
        # 前端主要使用的字段
        "id": user["uid"],
        "name": user["username"],
        "school_name": user.get("school", ""),
        "school_region": user.get("province", ""),
        "school_level": user.get("school_level", ""),
        # role 保持主角色展示，roles 提供完整角色列表，便于前端判断多个身份
        "role": primary_role,
        "roles": sorted(user_roles),
        "gaokao_score": user.get("gaokao_score", 0),
        "reputation_score": user.get("reputation_score", 100),
        "avatar": user.get("avatar", ""),
        "bio": user.get("bio", ""),
        "skills": _parse_skills(user.get("skills", "")),
        "phone": user.get("phone", ""),
        "email": user.get("email", ""),
        "is_banned": user.get("is_banned", 0),
        "is_guest": user.get("is_guest", 0),
        "profile_completed": user.get("profile_completed", 0),
        "created_at": user.get("created_at", ""),
        # 后端原有字段，保持向后兼容
        "uid": user["uid"],
        "username": user["username"],
        "school": user.get("school", ""),
        "province": user.get("province", ""),
    }


async def register(name: str = "", password: str = "", phone: str = "",
                   email: str = "", role: str = "student",
                   school_name: str = "", school_level: str = "",
                   school_region: str = "", gaokao_score: Optional[int] = None,
                   # 兼容前端可能传入的原始字段
                   username: str = "", nickname: str = "",
                   school: str = "", province: str = "", region: str = "",
                   organizer_name: str = "", contact: str = "",
                   real_name: str = "", id_card: str = "",
                   is_guest: bool = True) -> dict:
    """
    用户注册

    Args:
        name / username / nickname: 用户名（前端用 name，后端用 username）
        password: 密码
        phone: 手机号
        email: 邮箱
        role: 角色，默认 student
        school_name / school: 学校（前端字段 school_name）
        school_level: 学校等级
        school_region / province: 省份（前端字段 school_region）
        gaokao_score: 高考分数
        organizer_name / contact: 举办方相关信息（当前仅做接收，不单独建字段）
        real_name / id_card: 实名信息（当前仅做接收，不单独建字段）
        is_guest: 是否为游客注册，默认 True；后端会根据资料完整度重新判定

    Returns:
        {"success": True, "uid": str, "token": str, "user": dict}

    Raises:
        ValueError: 参数校验失败
    """
    # 禁止通过注册接口创建管理员账号，防止普通用户绕过权限体系
    if role == "admin":
        raise ValueError("不允许注册管理员账号，仅支持 student 或 organizer")
    valid, msg = validate_role(role)
    if not valid:
        raise ValueError(msg)

    # 字段映射：name / nickname / username 统一为 username
    username_value = name or username or nickname
    if not username_value or len(username_value.strip()) < 2:
        raise ValueError("用户名至少需要2个字符")
    username_value = username_value.strip()

    # 学校信息映射
    school_value = school_name or school
    # register.html 使用 region，auth.js 使用 school_region；统一映射到后端 province
    province_value = school_region or province or region
    level_value = _normalize_school_level(school_level)

    # 举办方信息处理：若 role 为 organizer 且未填学校，可将 organizer_name 作为学校名称
    if role == "organizer" and not school_value and organizer_name:
        school_value = organizer_name

    # 根据资料完整度判定是否为游客以及资料是否完善
    profile_completed = _is_profile_completed(
        role, school_value, level_value, province_value, gaokao_score
    )
    is_guest = not profile_completed

    # 检查用户名唯一性
    existing = await user_dal.find_by_username(username_value)
    if existing:
        raise ValueError("用户名已存在")

    # 校验密码强度
    valid, msg = validate_password_strength(password)
    if not valid:
        raise ValueError(msg)

    # 校验手机号（如果提供）
    if phone:
        valid, msg = validate_phone(phone)
        if not valid:
            raise ValueError(msg)
        existing_phone = await user_dal.find_by_phone(phone)
        if existing_phone:
            raise ValueError("手机号已被注册")

    # 校验邮箱（如果提供）
    if email:
        valid, msg = validate_email(email)
        if not valid:
            raise ValueError(msg)
        existing_email = await user_dal.find_by_email(email)
        if existing_email:
            raise ValueError("邮箱已被注册")

    # 生成UID
    uid = await generate_uid()

    # 加密密码
    password_hash = _hash_password(password)

    # 创建用户：roles 初始与 role 一致，保证兼容性
    await user_dal.create_user(
        uid=uid,
        username=username_value,
        password=password_hash,
        role=role,
        roles=role,
        phone=phone,
        email=email,
        school=school_value,
        school_level=level_value,
        province=province_value,
        gaokao_score=int(gaokao_score) if gaokao_score is not None else 0,
        is_guest=is_guest,
        profile_completed=profile_completed
    )

    # 生成token（使用主角色）
    token = create_access_token(uid, role)

    # 构造用户响应对象
    user = await user_dal.find_by_uid(uid)
    return {
        "success": True,
        "uid": uid,
        "token": token,
        "username": username_value,
        "role": role,
        "roles": [role],
        "user": _build_user_response(user)
    }


async def login(login_id: str = "", account: str = "", password: str = "") -> dict:
    """
    用户登录

    支持用户名、手机号、邮箱登录
    同时兼容前端字段 account 与后端字段 login_id

    Args:
        login_id / account: 登录标识（用户名/手机号/邮箱）
        password: 密码

    Returns:
        {"success": True, "user": dict, "token": str}

    Raises:
        ValueError: 用户名或密码错误、账号被封禁
    """
    # 兼容前端 account 字段
    identifier = account or login_id
    if not identifier:
        raise ValueError("请输入账号")

    # 查找用户（按用户名、手机号、邮箱依次尝试）
    user = await user_dal.find_by_username(identifier)
    if not user:
        user = await user_dal.find_by_phone(identifier)
    if not user:
        user = await user_dal.find_by_email(identifier)

    if not user:
        raise ValueError("用户名或密码错误")

    # 检查是否被封禁
    if user.get("is_banned"):
        raise ValueError("账号已被封禁，请联系管理员")

    # 验证密码
    if not _verify_password(password, user["password"]):
        raise ValueError("用户名或密码错误")

    # 生成token（基于主角色，保持与旧数据兼容）
    primary_role = get_primary_role(user)
    token = create_access_token(user["uid"], primary_role)

    return {
        "success": True,
        "token": token,
        "user": _build_user_response(user)
    }


async def get_profile(uid: str) -> dict:
    """
    获取用户个人信息

    返回内容包含用户资料、角色集合以及信誉分历史日志，
    便于前端个人中心展示完整身份与信誉变动。
    """
    from backend.dal import reputation_log_dal

    user = await user_dal.find_by_uid(uid)
    if not user:
        raise ValueError("用户不存在")

    profile = _build_user_response(user)
    # 查询最近 20 条信誉分变动日志
    logs = await reputation_log_dal.get_logs_by_user(uid, limit=20)
    profile["reputation_logs"] = logs
    return profile


async def upgrade_role(uid: str, new_role: str) -> dict:
    """
    为用户升级/添加角色（用于举办方资格审核通过等场景）

    不允许将角色降级为 student，也不允许普通用户自行升级为 admin。
    """
    if new_role == "admin":
        raise ValueError("不允许自行升级为管理员")
    valid, msg = validate_role(new_role)
    if not valid:
        raise ValueError(msg)

    user = await user_dal.find_by_uid(uid)
    if not user:
        raise ValueError("用户不存在")

    updated_roles = add_role(user, new_role)
    await user_dal.update_roles(uid, updated_roles)
    return {"success": True, "roles": sorted(parse_roles({"roles": updated_roles}))}


async def update_profile(uid: str, **kwargs) -> dict:
    """
    更新用户个人信息

    Args:
        uid: 用户UID
        **kwargs: 要更新的字段
            - name / username: 用户名
            - school_name / school: 学校
            - school_region / province: 省份
            - school_level: 学校等级
            - gaokao_score: 高考分数
            - avatar: 头像URL
            - bio: 个人简介
            - phone: 手机号
            - email: 邮箱
            - old_password / new_password: 修改密码

    Returns:
        {"success": True}
    """
    # 字段映射：将前端字段名转换为后端字段名
    field_mapping = {
        "name": "username",
        "school_name": "school",
        "school_region": "province",
        "region": "province",
    }

    updates = {}
    old_password = None
    new_password = None

    for k, v in kwargs.items():
        if k == "old_password":
            old_password = v
            continue
        if k == "new_password":
            new_password = v
            continue

        mapped_key = field_mapping.get(k, k)
        if mapped_key == "school_level" and v:
            v = _normalize_school_level(v)
        updates[mapped_key] = v

    allowed_fields = {
        "username", "school", "school_level", "province", "gaokao_score",
        "avatar", "bio", "skills", "phone", "email", "is_guest", "profile_completed"
    }
    updates = {k: v for k, v in updates.items() if k in allowed_fields and v is not None}

    # skills 字段统一存储为逗号分隔字符串
    if "skills" in updates:
        updates["skills"] = ",".join(_parse_skills(updates["skills"]))

    # 对 URL 型字段进行安全过滤
    if "avatar" in updates:
        updates["avatar"] = _sanitize_url(updates["avatar"])

    # 处理密码修改
    if new_password:
        if not old_password:
            raise ValueError("修改密码需要提供当前密码")
        user = await user_dal.find_by_uid(uid)
        if not _verify_password(old_password, user["password"]):
            raise ValueError("当前密码错误")
        valid, msg = validate_password_strength(new_password)
        if not valid:
            raise ValueError(msg)
        updates["password"] = _hash_password(new_password)

    if "phone" in updates and updates["phone"]:
        valid, msg = validate_phone(updates["phone"])
        if not valid:
            raise ValueError(msg)
        existing = await user_dal.find_by_phone(updates["phone"])
        if existing and existing["uid"] != uid:
            raise ValueError("手机号已被其他用户使用")

    if "email" in updates and updates["email"]:
        valid, msg = validate_email(updates["email"])
        if not valid:
            raise ValueError(msg)
        existing = await user_dal.find_by_email(updates["email"])
        if existing and existing["uid"] != uid:
            raise ValueError("邮箱已被其他用户使用")

    if updates:
        # 资料发生变更时，重新计算游客状态与资料完整度
        user = await user_dal.find_by_uid(uid)
        role = user.get("role", "student")
        school = updates.get("school", user.get("school", ""))
        school_level = updates.get("school_level", user.get("school_level", ""))
        province = updates.get("province", user.get("province", ""))
        gaokao_score = updates.get("gaokao_score", user.get("gaokao_score", 0))
        profile_completed = _is_profile_completed(
            role, school, school_level, province, gaokao_score
        )
        updates["is_guest"] = not profile_completed
        updates["profile_completed"] = profile_completed

        await user_dal.update_user(uid, **updates)

    return {"success": True}
