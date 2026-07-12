"""
管理服务 - 后台管理业务逻辑

职责：
- 用户管理（封禁/解封/信誉分变更）
- 活动管理
- 举报处理
- 日历事件管理（管理员专属）
"""

from typing import Optional
from config.settings import REPUTATION_REPORT_PENALTY
from backend.dal import user_dal, activity_dal, tag_dal, report_dal, reputation_log_dal, comment_dal


async def list_users(role: str = "", page: int = 1, page_size: int = 20) -> dict:
    """
    管理员查询用户列表

    Args:
        role: 角色筛选
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": list, "total": int}
    """
    role = role if role else None
    items = await user_dal.list_users(role=role, page=page, page_size=page_size)
    total = await user_dal.count_users(role=role)

    # 为管理后台补充前端需要的字段别名，避免 admin.js 重复转换
    mapped_items = []
    for u in items:
        mapped_items.append({
            **u,
            "id": u["uid"],
            "name": u["username"],
            "school_name": u.get("school", ""),
            "school_region": u.get("province", "")
        })

    return {"items": mapped_items, "total": total}


async def update_user(uid: str, operator_uid: str, **kwargs) -> dict:
    """
    管理员更新用户信息

    Args:
        uid: 目标用户UID
        operator_uid: 操作者UID
        **kwargs: 要更新的字段

    Returns:
        {"success": True}
    """
    user = await user_dal.find_by_uid(uid)
    if not user:
        raise ValueError("用户不存在")

    # 禁止管理员操作自己的账号，避免误封禁/误删导致系统无管理员可用
    if uid == operator_uid:
        raise ValueError("不能操作自己的账号")

    if user["role"] == "admin":
        raise ValueError("不能修改管理员账号")

    allowed_fields = {"is_banned", "reputation_score", "school", "school_level", "province", "gaokao_score"}
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

    if "is_banned" in updates:
        if updates["is_banned"]:
            await user_dal.ban_user(uid)
        else:
            await user_dal.unban_user(uid)
        del updates["is_banned"]

    if "reputation_score" in updates:
        old_rep = user["reputation_score"]
        new_rep = updates["reputation_score"]
        change = new_rep - old_rep
        await user_dal.update_reputation(uid, change)
        await reputation_log_dal.add_log(
            uid, change, f"管理员手动调整信誉分 ({old_rep} -> {new_rep})", operator_uid
        )
        del updates["reputation_score"]

    if updates:
        await user_dal.update_user(uid, **updates)

    return {"success": True}


async def delete_user(uid: str, operator_uid: str) -> dict:
    """
    管理员删除用户（封禁）

    Args:
        uid: 目标用户UID
        operator_uid: 操作者UID

    Returns:
        {"success": True}
    """
    user = await user_dal.find_by_uid(uid)
    if not user:
        raise ValueError("用户不存在")

    # 禁止管理员删除自己的账号，避免误操作导致系统无管理员可用
    if uid == operator_uid:
        raise ValueError("不能操作自己的账号")

    if user["role"] == "admin":
        raise ValueError("不能删除管理员账号")

    await user_dal.ban_user(uid)
    return {"success": True}


async def list_all_activities(page: int = 1, page_size: int = 20) -> dict:
    """管理员查询所有活动"""
    items = await activity_dal.list_all_activities(page=page, page_size=page_size)
    total = await activity_dal.count_all_activities()

    # 为管理后台补充前端需要的字段别名
    mapped_items = []
    for a in items:
        mapped_items.append({
            **a,
            "type": a.get("activity_type", ""),
            "reward": a.get("reward_description", ""),
            "is_offline": a.get("status") == "cancelled"
        })

    return {"items": mapped_items, "total": total}


async def admin_update_activity(activity_id: int, **kwargs) -> dict:
    """
    管理员更新活动

    Args:
        activity_id: 活动ID
        **kwargs: 要更新的字段

    Returns:
        {"success": True}
    """
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    allowed_fields = {"title", "description", "activity_type", "start_date", "end_date", "location", "max_participants", "status"}
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

    if updates:
        await activity_dal.update_activity(activity_id, **updates)

    return {"success": True}


async def admin_delete_activity(activity_id: int) -> dict:
    """管理员删除活动"""
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    await activity_dal.delete_activity(activity_id)
    return {"success": True}


async def create_calendar_event(title: str, description: str, start_date: str, end_date: str,
                                publisher_id: str, tag_ids: list = None) -> dict:
    """
    管理员创建日历事件

    Args:
        title: 标题
        description: 描述
        start_date: 开始日期
        end_date: 结束日期
        publisher_id: 发布者UID
        tag_ids: 标签ID列表

    Returns:
        {"success": True, "id": int}
    """
    activity_id = await activity_dal.create_activity(
        title=title, description=description,
        activity_type="default", start_date=start_date, end_date=end_date,
        publisher_id=publisher_id
    )
    if tag_ids:
        await activity_dal.set_activity_tags(activity_id, tag_ids)
    return {"success": True, "id": activity_id}


async def update_calendar_event(activity_id: int, **kwargs) -> dict:
    """管理员更新日历事件"""
    return await admin_update_activity(activity_id, **kwargs)


async def delete_calendar_event(activity_id: int) -> dict:
    """管理员删除日历事件"""
    return await admin_delete_activity(activity_id)


async def list_reports(status: str = "pending", page: int = 1, page_size: int = 20) -> dict:
    """
    查询举报列表

    Args:
        status: 状态筛选（pending/resolved/rejected）
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": list, "total": int}
    """
    items = await report_dal.query_by_status(status=status, page=page, page_size=page_size)
    total = await report_dal.count_by_status(status=status)

    # 为管理后台补充展示字段：被举报内容、是否已处理
    mapped_items = []
    for r in items:
        content = ""
        if r.get("target_type") == "comment":
            comment = await comment_dal.find_by_id(r["target_id"])
            if comment:
                content = comment.get("content", "")
        mapped_items.append({
            **r,
            "content": content,
            "handled": r.get("status") != "pending"
        })

    return {"items": mapped_items, "total": total}


async def _resolve_report_target_uid(report: dict) -> Optional[str]:
    """
    根据举报记录解析被举报人 UID

    优先使用 report['target_uid']；针对评论举报，会回查评论作者 UID；
    针对活动举报，会回查活动发布者 UID。
    """
    target_uid = report.get("target_uid") or ""
    if target_uid:
        return target_uid

    target_type = report.get("target_type")
    target_id = report.get("target_id")

    if target_type == "comment" and target_id:
        comment = await comment_dal.find_by_id(target_id)
        if comment:
            return comment.get("user_uid", "")

    if target_type == "activity" and target_id:
        activity = await activity_dal.find_by_id(target_id)
        if activity:
            return activity.get("publisher_id", "")

    return None


async def review_report(report_id: int, status: str, review_note: str,
                        admin_user: dict) -> dict:
    """
    审核举报（任务 6 新增）

    Args:
        report_id: 举报ID
        status: 处理结果（approved/rejected）
        review_note: 审核意见
        admin_user: 当前管理员用户信息字典，需包含 uid

    Returns:
        {"success": True}
    """
    if status not in ("approved", "rejected"):
        raise ValueError("处理状态必须是 approved 或 rejected")

    report = await report_dal.find_by_id(report_id)
    if not report:
        raise ValueError("举报记录不存在")

    if report["status"] != "pending":
        raise ValueError("该举报已处理")

    handler_uid = admin_user.get("uid", "")

    if status == "approved":
        # 定位被举报人 UID
        target_uid = await _resolve_report_target_uid(report)
        if not target_uid:
            raise ValueError("无法确定被举报人，审核失败")

        # 扣除被举报人信誉分，并记录变动日志（关联举报 ID）
        await user_dal.update_reputation(target_uid, REPUTATION_REPORT_PENALTY)
        await reputation_log_dal.add_log(
            user_uid=target_uid,
            change_amount=REPUTATION_REPORT_PENALTY,
            reason=f"举报审核通过，扣除信誉分（举报ID: {report_id}）",
            operator_uid=handler_uid,
            related_report_id=report_id
        )

    await report_dal.review_report(report_id, handler_uid, status, review_note)

    return {"success": True}


async def handle_report(report_id: int, handler_uid: str, status: str) -> dict:
    """
    处理举报（旧接口兼容）

    新的审核逻辑请使用 review_report。本函数将 resolved 映射为 approved，
    以保持旧调用点行为一致。
    """
    mapped_status = "approved" if status == "resolved" else status
    return await review_report(
        report_id=report_id,
        status=mapped_status,
        review_note="",
        admin_user={"uid": handler_uid}
    )


async def get_user_reputation_logs(user_uid: str, page: int = 1, page_size: int = 20) -> dict:
    """
    查询用户信誉分变动历史

    Args:
        user_uid: 用户UID
        page: 页码
        page_size: 每页数量

    Returns:
        {"items": list, "total": int}
    """
    items = await reputation_log_dal.get_user_logs(user_uid, page=page, page_size=page_size)

    # 为管理后台补充前端字段别名
    mapped_items = []
    for r in items:
        mapped_items.append({
            **r,
            "change": r.get("change_amount", 0)
        })

    # 统计总数：从数据库获取真实记录数，避免返回当前页数量导致分页总页数错误
    total = await reputation_log_dal.count_user_logs(user_uid)
    return {"items": mapped_items, "total": total}