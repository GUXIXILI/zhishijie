"""
认证路由 - 注册/登录/登出/个人信息

职责：
- POST /api/auth/register - 用户注册
- POST /api/auth/login - 用户登录
- POST /api/auth/logout - 用户登出
- GET /api/auth/me - 获取当前用户信息
- PUT /api/auth/profile - 更新个人信息
- POST /api/auth/upgrade-role - 升级/添加角色（如 student 升级为 organizer）

字段映射说明（前端 → 后端）：
- account / login_id → 登录标识
- name / nickname / username → username
- school_name → school
- school_region → province
- school_level 值 "其他" → "other"

响应统一采用 {"code": 0, "message": "...", "data": ...} 格式
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Union

from backend.services import auth_service
from backend.middleware.auth import get_current_user
from backend.utils.response import success_response

router = APIRouter()


# ========== 请求模型 ==========

class RegisterRequest(BaseModel):
    """注册请求体（兼容前端字段名）"""
    model_config = ConfigDict(extra="ignore")

    # 用户名：前端用 name，后端用 username
    name: Optional[str] = Field(default=None, description="账号名称（前端字段）")
    username: Optional[str] = Field(default=None, description="用户名（后端字段）")
    nickname: Optional[str] = Field(default=None, description="昵称")
    password: str = Field(..., min_length=8, max_length=128, description="密码")
    phone: str = Field(default="", description="手机号")
    email: str = Field(default="", description="邮箱")
    role: str = Field(default="student", description="角色")
    # 学校信息：前端字段名
    school_name: Optional[str] = Field(default=None, description="学校名称（前端字段）")
    school: Optional[str] = Field(default=None, description="学校（后端字段）")
    school_level: Optional[str] = Field(default=None, description="学校等级")
    school_region: Optional[str] = Field(default=None, description="学校地区（前端字段）")
    province: Optional[str] = Field(default=None, description="省份（后端字段）")
    region: Optional[str] = Field(default=None, description="地区（register.html 前端字段，兼容映射到 province）")
    score: Optional[int] = Field(default=None, description="高考分数（前端字段）")
    gaokao_score: Optional[int] = Field(default=None, description="高考分数（后端字段）")
    # 实名与举办方信息
    real_name: Optional[str] = Field(default=None, description="真实姓名")
    id_card: Optional[str] = Field(default=None, description="身份证号")
    organizer_name: Optional[str] = Field(default=None, description="举办方名称")
    contact: Optional[str] = Field(default=None, description="联系人")
    # 游客模式：前端跳过详细资料时可显式标记为游客注册
    is_guest: Optional[bool] = Field(default=True, description="是否为游客注册")


class LoginRequest(BaseModel):
    """登录请求体（同时兼容前端 account 与后端 login_id）"""
    model_config = ConfigDict(extra="ignore")

    account: Optional[str] = Field(default=None, description="登录账号（前端字段）")
    login_id: Optional[str] = Field(default=None, description="登录标识（后端字段）")
    password: str = Field(..., description="密码")


class ProfileUpdateRequest(BaseModel):
    """更新个人信息请求体（兼容前端字段名）"""
    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = Field(default=None, description="账号名称（前端字段）")
    username: Optional[str] = Field(default=None, description="用户名（后端字段）")
    school_name: Optional[str] = Field(default=None, description="学校名称（前端字段）")
    school: Optional[str] = Field(default=None, description="学校（后端字段）")
    school_level: Optional[str] = Field(default=None, description="学校等级")
    school_region: Optional[str] = Field(default=None, description="学校地区（前端字段）")
    province: Optional[str] = Field(default=None, description="省份（后端字段）")
    region: Optional[str] = Field(default=None, description="地区（register.html 前端字段，兼容映射到 province）")
    gaokao_score: Optional[int] = Field(default=None, description="高考分数")
    avatar: Optional[str] = Field(default=None, description="头像URL")
    bio: Optional[str] = Field(default=None, max_length=500, description="个人简介")
    skills: Optional[Union[str, List[str]]] = Field(default=None, description="技能标签（列表或逗号分隔）")
    phone: Optional[str] = Field(default=None, description="手机号")
    email: Optional[str] = Field(default=None, description="邮箱")
    old_password: Optional[str] = Field(default=None, description="当前密码")
    new_password: Optional[str] = Field(default=None, description="新密码")


class UpgradeRoleRequest(BaseModel):
    """角色升级请求体"""
    model_config = ConfigDict(extra="ignore")

    new_role: str = Field(..., description="目标角色，当前支持 organizer（举办方）")


# ========== 路由端点 ==========

@router.post("/register", summary="用户注册")
async def register(req: RegisterRequest):
    """注册新用户"""
    try:
        # 字段归一化：score / gaokao_score
        score = req.gaokao_score if req.gaokao_score is not None else req.score

        result = await auth_service.register(
            name=req.name,
            username=req.username,
            nickname=req.nickname,
            password=req.password,
            phone=req.phone,
            email=req.email,
            role=req.role,
            school_name=req.school_name,
            school=req.school,
            school_level=req.school_level,
            school_region=req.school_region,
            province=req.province,
            region=req.region,
            gaokao_score=score,
            real_name=req.real_name,
            id_card=req.id_card,
            organizer_name=req.organizer_name,
            contact=req.contact,
            is_guest=req.is_guest if req.is_guest is not None else True
        )
        # 注册成功后自动登录：返回 token 和 user
        return success_response(data=result, message="注册成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", summary="用户登录")
async def login(req: LoginRequest):
    """用户登录，返回JWT Token"""
    try:
        result = await auth_service.login(
            account=req.account,
            login_id=req.login_id,
            password=req.password
        )
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/logout", summary="用户登出")
async def logout(user: dict = Depends(get_current_user)):
    """用户登出（客户端删除token即可）"""
    return success_response(data={"success": True}, message="已登出")


@router.get("/me", summary="获取当前用户信息")
async def get_me(user: dict = Depends(get_current_user)):
    """获取当前登录用户的个人信息"""
    try:
        profile = await auth_service.get_profile(user["uid"])
        return success_response(data=profile)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/profile", summary="更新个人信息")
async def update_profile(req: ProfileUpdateRequest, user: dict = Depends(get_current_user)):
    """更新当前用户的个人信息"""
    try:
        updates = {k: v for k, v in req.model_dump().items() if v is not None}
        result = await auth_service.update_profile(user["uid"], **updates)
        return success_response(data=result, message="资料更新成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/upgrade-role", summary="升级/添加角色")
async def upgrade_role(req: UpgradeRoleRequest, user: dict = Depends(get_current_user)):
    """为当前用户升级或添加新角色（如学生升级为举办方），不支持升级为管理员"""
    try:
        result = await auth_service.upgrade_role(user["uid"], req.new_role)
        return success_response(data=result, message="角色升级成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
