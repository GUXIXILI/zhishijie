"""
举办方资格验证服务 - 申请提交、查询、审核业务逻辑

职责：
- 普通用户提交举办方资格申请
- 查询当前用户的申请状态
- 管理员分页查看申请列表
- 管理员审核申请，通过后为用户添加 organizer 角色
"""

from backend.dal import organizer_verification_dal
from backend.services import auth_service
from backend.utils.role import has_role, parse_roles


# 合法的申请状态集合
_VALID_STATUSES = {"pending", "approved", "rejected"}

# 管理员可设置的审核结果集合
_REVIEW_STATUSES = {"approved", "rejected"}


async def submit_application(
    user: dict,
    organizer_name: str,
    contact_name: str = "",
    contact_info: str = "",
    qualification: str = "",
    id_card: str = ""
) -> dict:
    """
    提交举办方资格验证申请

    每个用户只能有一条申请记录：
    - 不存在记录：创建新申请
    - 已存在 pending：不可重复提交，返回错误
    - 已存在 rejected：允许重新提交，更新内容并重置为 pending
    - 已存在 approved：已具备举办方资格，提示无需再次申请

    Args:
        user: 当前登录用户信息
        organizer_name: 组织/机构名称
        contact_name: 联系人姓名
        contact_info: 联系方式
        qualification: 资质证明
        id_card: 身份证明

    Returns:
        {"success": True, "id": int}

    Raises:
        ValueError: 参数校验失败或状态不允许提交
    """
    if not organizer_name or not organizer_name.strip():
        raise ValueError("举办方名称不能为空")

    user_uid = user["uid"]
    existing = await organizer_verification_dal.find_by_user(user_uid)

    if existing:
        status = existing["status"]
        if status == "pending":
            raise ValueError("您已提交申请，请耐心等待审核")
        if status == "approved":
            raise ValueError("您已通过举办方资格审核，无需再次申请")

        # rejected 状态允许重新提交：更新原有记录
        await organizer_verification_dal.update_application(
            vid=existing["id"],
            organizer_name=organizer_name.strip(),
            contact_name=contact_name or "",
            contact_info=contact_info or "",
            qualification=qualification or "",
            id_card=id_card or ""
        )
        return {"success": True, "id": existing["id"]}

    # 首次提交：创建新记录
    vid = await organizer_verification_dal.create(
        user_uid=user_uid,
        organizer_name=organizer_name.strip(),
        contact_name=contact_name or "",
        contact_info=contact_info or "",
        qualification=qualification or "",
        id_card=id_card or ""
    )
    return {"success": True, "id": vid}


async def get_my_application(user: dict) -> dict:
    """
    获取当前用户的申请记录

    Args:
        user: 当前登录用户信息

    Returns:
        申请记录字典；若不存在返回 None
    """
    application = await organizer_verification_dal.find_by_user(user["uid"])
    return dict(application) if application else None


async def list_applications(
    user: dict,
    status: str = "pending",
    page: int = 1,
    page_size: int = 20
) -> dict:
    """
    管理员查看申请列表

    Args:
        user: 当前登录用户信息（需具备 admin 角色）
        status: 状态筛选
        page: 页码
        page_size: 每页数量

    Returns:
        {"total": int, "items": List[dict]}

    Raises:
        PermissionError: 当前用户不是管理员
        ValueError: 状态参数不合法
    """
    if not has_role(user, "admin"):
        raise PermissionError("权限不足，仅管理员可查看申请列表")

    if status not in _VALID_STATUSES:
        raise ValueError(f"无效的状态参数，可选值：{_VALID_STATUSES}")

    items = await organizer_verification_dal.list_by_status(
        status=status,
        page=page,
        page_size=page_size
    )
    total = await organizer_verification_dal.count_by_status(status)
    return {"total": total, "items": items}


async def review_application(
    user: dict,
    vid: int,
    status: str,
    review_note: str = ""
) -> dict:
    """
    管理员审核举办方资格申请

    审核通过后，会自动调用 auth_service.upgrade_role 为申请人添加 organizer 角色。

    Args:
        user: 当前登录用户信息（需具备 admin 角色）
        vid: 申请记录 ID
        status: 审核结果（approved/rejected）
        review_note: 审核意见

    Returns:
        {"success": True}

    Raises:
        PermissionError: 当前用户不是管理员
        ValueError: 状态参数不合法或申请不存在
    """
    if not has_role(user, "admin"):
        raise PermissionError("权限不足，仅管理员可审核申请")

    if status not in _REVIEW_STATUSES:
        raise ValueError(f"无效的审核结果，可选值：{_REVIEW_STATUSES}")

    application = await organizer_verification_dal.find_by_id(vid)
    if not application:
        raise ValueError("申请记录不存在")

    if application["status"] == status:
        raise ValueError(f"该申请已经是 {status} 状态")

    # 更新申请状态
    await organizer_verification_dal.update_status(
        vid=vid,
        status=status,
        review_note=review_note or "",
        handler_uid=user["uid"]
    )

    # 审核通过：为用户添加 organizer 角色
    if status == "approved":
        await auth_service.upgrade_role(application["user_uid"], "organizer")

    return {"success": True}


async def check_organizer_eligibility(user: dict) -> bool:
    """
    检查用户是否具备举办方资格

    判断依据：用户 roles 字段中包含 organizer 角色，或具备 admin 角色。

    Args:
        user: 当前登录用户信息

    Returns:
        是否具备举办方资格
    """
    return has_role(user, "organizer", "admin")
