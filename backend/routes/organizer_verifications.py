"""
举办方资格验证路由 - 申请提交、我的申请、管理员审核

职责：
- POST /api/organizer-verifications/apply — 提交申请（需要登录）
- GET /api/organizer-verifications/my — 查询我的申请（需要登录）
- GET /api/organizer-verifications/admin — 管理员查看申请列表（需要 admin 角色）
- POST /api/organizer-verifications/admin/{vid}/review — 管理员审核（需要 admin 角色）

响应统一采用 {"code": 0, "message": "...", "data": ...} 格式
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

from backend.services import organizer_verification_service
from backend.middleware.auth import get_current_user, require_role
from backend.utils.response import success_response

router = APIRouter(prefix="/organizer-verifications")


# ========== 请求模型 ==========

class ApplyRequest(BaseModel):
    """提交举办方资格验证申请请求体"""
    model_config = ConfigDict(extra="ignore")

    organizer_name: str = Field(..., min_length=1, description="组织/机构名称")
    contact_name: Optional[str] = Field(default="", description="联系人姓名")
    contact_info: Optional[str] = Field(default="", description="联系方式")
    qualification: Optional[str] = Field(default="", description="资质证明")
    id_card: Optional[str] = Field(default="", description="身份证明")


class ReviewRequest(BaseModel):
    """管理员审核申请请求体"""
    status: str = Field(..., description="审核结果：approved/rejected")
    review_note: Optional[str] = Field(default="", description="审核意见")


# ========== 路由端点 ==========

@router.post("/apply", summary="提交举办方资格验证申请")
async def apply(
    req: ApplyRequest,
    user: dict = Depends(get_current_user)
):
    """当前登录用户提交举办方资格验证申请"""
    try:
        result = await organizer_verification_service.submit_application(
            user=user,
            organizer_name=req.organizer_name,
            contact_name=req.contact_name or "",
            contact_info=req.contact_info or "",
            qualification=req.qualification or "",
            id_card=req.id_card or ""
        )
        return success_response(data=result, message="申请提交成功")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/my", summary="查询我的举办方资格验证申请")
async def get_my_application(user: dict = Depends(get_current_user)):
    """当前登录用户查询自己的举办方资格验证申请"""
    result = await organizer_verification_service.get_my_application(user)
    return success_response(data=result, message="查询成功")


@router.get("/admin", summary="管理员查看申请列表")
async def list_applications(
    status: str = Query(default="pending", description="状态筛选：pending/approved/rejected"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    user: dict = Depends(require_role("admin"))
):
    """管理员按状态分页查看举办方资格验证申请列表"""
    try:
        result = await organizer_verification_service.list_applications(
            user=user,
            status=status,
            page=page,
            page_size=page_size
        )
        return success_response(data=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/admin/{vid}/review", summary="管理员审核申请")
async def review_application(
    vid: int,
    req: ReviewRequest,
    user: dict = Depends(require_role("admin"))
):
    """管理员对指定申请进行审核（通过/驳回）"""
    try:
        result = await organizer_verification_service.review_application(
            user=user,
            vid=vid,
            status=req.status,
            review_note=req.review_note or ""
        )
        return success_response(data=result, message="审核完成")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
