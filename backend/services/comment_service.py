"""
评论服务 - 评论发布/排序/点赞/举报业务逻辑

职责：
- 评论发布与删除
- 评论排序（hot/latest）
- 点赞/取消点赞
- 评论举报
"""

from config.settings import REPUTATION_LIKE_BONUS
from backend.dal import comment_dal, comment_like_dal, report_dal, user_dal, reputation_dal


async def create_comment(activity_id: int, user_uid: str, content: str, parent_id: int = 0) -> dict:
    """
    发布评论

    Args:
        activity_id: 活动ID
        user_uid: 用户UID
        content: 评论内容
        parent_id: 父评论ID（回复时使用）

    Returns:
        {"success": True, "id": int}
    """
    if not content or not content.strip():
        raise ValueError("评论内容不能为空")
    if len(content) > 1000:
        raise ValueError("评论内容不能超过1000个字符")

    comment_id = await comment_dal.create_comment(activity_id, user_uid, content.strip(), parent_id)
    return {"success": True, "id": comment_id}


async def get_comments(activity_id: int, sort: str = "latest",
                       page: int = 1, page_size: int = 20,
                       current_uid: str = None) -> dict:
    """
    获取活动评论列表

    Args:
        activity_id: 活动ID
        sort: 排序方式 - "latest"（最新）或 "hot"（最热）
        page: 页码
        page_size: 每页数量
        current_uid: 当前用户UID（用于查询点赞状态）

    Returns:
        {"items": list, "total": int}
    """
    if sort not in ("latest", "hot"):
        sort = "latest"

    comments = await comment_dal.query_by_activity(activity_id, sort, page, page_size)
    total = await comment_dal.count_by_activity(activity_id)

    # 批量查询点赞状态
    if current_uid and comments:
        comment_ids = [c["id"] for c in comments]
        liked_ids = await comment_like_dal.get_user_likes(current_uid, comment_ids)
        for c in comments:
            c["is_liked"] = c["id"] in liked_ids

    # 统一前端字段别名：
    # activity.js 使用 user_name / user_avatar / like_count / is_liked
    # comments.js 使用 nickname / likes / liked
    for c in comments:
        c["nickname"] = c.get("username", "匿名用户")
        c["user_name"] = c.get("username", "匿名用户")
        c["user_avatar"] = c.get("avatar", "")
        c["likes"] = c.get("likes", 0)
        c["like_count"] = c.get("likes", 0)
        c["liked"] = c.get("is_liked", False)

    # 返回 comments.js 与 activity.js 都能解析的结构
    return {"comments": comments, "total": total}


async def delete_comment(comment_id: int, user_uid: str, is_admin: bool = False) -> dict:
    """
    删除评论

    Args:
        comment_id: 评论ID
        user_uid: 用户UID
        is_admin: 是否为管理员

    Returns:
        {"success": True}
    """
    comment = await comment_dal.find_by_id(comment_id)
    if not comment:
        raise ValueError("评论不存在")

    if is_admin:
        await comment_dal.admin_delete_comment(comment_id)
    else:
        if comment["user_uid"] != user_uid:
            raise PermissionError("无权删除此评论")
        await comment_dal.delete_comment(comment_id, user_uid)

    return {"success": True}


async def like_comment(comment_id: int, user_uid: str) -> dict:
    """
    点赞评论

    Args:
        comment_id: 评论ID
        user_uid: 用户UID

    Returns:
        {"success": True, "liked": True}
    """
    comment = await comment_dal.find_by_id(comment_id)
    if not comment:
        raise ValueError("评论不存在")

    # 检查是否已点赞
    if await comment_like_dal.has_liked(comment_id, user_uid):
        return {"success": True, "liked": True}

    await comment_like_dal.like_comment(comment_id, user_uid)
    await comment_dal.increment_likes(comment_id)

    # 被点赞者信誉分+1
    if comment["user_uid"] != user_uid:
        await user_dal.update_reputation(comment["user_uid"], REPUTATION_LIKE_BONUS)
        await reputation_dal.add_log(
            comment["user_uid"], REPUTATION_LIKE_BONUS,
            f"评论被点赞 (评论ID: {comment_id})", user_uid
        )

    return {"success": True, "liked": True}


async def unlike_comment(comment_id: int, user_uid: str) -> dict:
    """
    取消点赞

    Args:
        comment_id: 评论ID
        user_uid: 用户UID

    Returns:
        {"success": True, "liked": False}
    """
    if not await comment_like_dal.has_liked(comment_id, user_uid):
        return {"success": True, "liked": False}

    await comment_like_dal.unlike_comment(comment_id, user_uid)
    await comment_dal.decrement_likes(comment_id)

    return {"success": True, "liked": False}


async def report_comment(comment_id: int, user_uid: str, reason: str, evidence: str = "") -> dict:
    """
    举报评论

    Args:
        comment_id: 评论ID
        user_uid: 举报人UID
        reason: 举报原因
        evidence: 举报证据/补充说明

    Returns:
        {"success": True, "report_id": int}
    """
    comment = await comment_dal.find_by_id(comment_id)
    if not comment:
        raise ValueError("评论不存在")

    if not reason or not reason.strip():
        raise ValueError("举报原因不能为空")

    # 检查是否已举报
    already = await report_dal.check_duplicate(user_uid, "comment", comment_id)
    if already:
        raise ValueError("您已举报过此评论，请等待处理")

    # 创建待审核举报记录，同时记录被举报人 UID 与关联活动 ID
    report_id = await report_dal.create_report(
        reporter_uid=user_uid,
        target_type="comment",
        target_id=comment_id,
        reason=reason.strip(),
        evidence=evidence.strip() if evidence else "",
        target_uid=comment.get("user_uid", ""),
        activity_id=comment.get("activity_id", 0)
    )
    await comment_dal.increment_reports(comment_id)

    # 举报流程改为“先记录，后审核”：
    # 此处仅创建 pending 状态举报记录并增加评论的举报计数，不立即扣除被举报者信誉分。
    # 扣分/封禁等处罚应由管理员在后台审核后执行，避免恶意举报导致误伤。
    # 后续可在 admin_service.review_report 中根据处理结果调用信誉分变更逻辑。

    return {"success": True, "report_id": report_id}