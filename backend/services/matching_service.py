"""
匹配服务 - 核心组队匹配逻辑

职责：
- 公平性校验（强制985时用户必须985/C9、强制同校时用户必须填了学校）
- 空字段降级处理
- 候选筛选（支持技能标签 required_tags）
- 为候选人生成推荐理由
- 按综合匹配度排序（同校、技能匹配、信誉分/高考分相近优先）

字段映射说明（前端 → 后端）：
- force_same_school → require_same_school
- force_985 → require_985
- required_tags: 技能标签列表或逗号分隔字符串
- same_region: 当前版本保留字段，暂不参与筛选逻辑
- score_min / score_max / min_reputation → 最低信誉分要求
- username / name → 用户名
- school / school_name → 学校
"""

from typing import List, Optional, Union
from backend.database import execute_query, execute_single
from backend.dal import user_dal, team_dal, team_member_dal, activity_dal

# 匹配条件缓存（简单实现，生产环境应使用Redis）
_matching_pool: dict = {}  # {activity_id: {user_uid: conditions}}


def _parse_tags(tags_value: Union[str, List[str], None]) -> List[str]:
    """
    将技能标签统一解析为去重后的列表

    支持：
    - 逗号分隔的字符串
    - 字符串列表
    - None / 空字符串（返回空列表）
    """
    if not tags_value:
        return []
    if isinstance(tags_value, str):
        tags = [tag.strip() for tag in tags_value.split(",") if tag.strip()]
    elif isinstance(tags_value, list):
        tags = [str(tag).strip() for tag in tags_value if str(tag).strip()]
    else:
        return []
    # 去重并保持顺序
    seen = set()
    result = []
    for tag in tags:
        if tag not in seen:
            seen.add(tag)
            result.append(tag)
    return result


def _calculate_match_score_and_reasons(
    current_user: dict,
    candidate: dict,
    required_tags: List[str]
) -> tuple:
    """
    计算候选人与当前用户的匹配分数和推荐理由

    匹配分规则（分值越高越靠前）：
    - 同校：+100
    - 每匹配一个技能标签：+30
    - 信誉分相近（差值 <= 10）：+20
    - 高考分数相近（差值 <= 20）：+20
    - 候选人为 985/C9 且当前用户也是 985/C9：+10
    - 基础信誉分加成：+信誉分 / 10

    Args:
        current_user: 当前用户完整信息
        candidate: 候选人完整信息
        required_tags: 当前用户要求的技能标签列表

    Returns:
        (match_score, recommend_reasons)
    """
    reasons = []
    score = 0

    current_school = current_user.get("school") or ""
    candidate_school = candidate.get("school") or ""

    # 同校
    if current_school and candidate_school and current_school == candidate_school:
        reasons.append("同校")
        score += 100

    # 技能标签匹配
    candidate_skills = _parse_tags(candidate.get("skills"))
    current_skills = _parse_tags(current_user.get("skills"))

    # 计算 required_tags 与候选人技能的交集
    matched_required = []
    for tag in required_tags:
        # 使用不区分大小写的包含匹配，提升容错
        if any(tag.lower() == skill.lower() for skill in candidate_skills):
            matched_required.append(tag)

    # 同时计算当前用户与候选人的技能交集（双向技能匹配）
    for skill in current_skills:
        if any(skill.lower() == cs.lower() for cs in candidate_skills):
            if skill not in matched_required:
                matched_required.append(skill)

    for tag in matched_required:
        reasons.append(f"技能标签匹配: {tag}")
        score += 30

    # 信誉分相近
    current_rep = current_user.get("reputation_score") or 100
    candidate_rep = candidate.get("reputation_score") or 100
    rep_diff = abs(current_rep - candidate_rep)
    if rep_diff <= 10:
        reasons.append("信誉分相近")
        score += 20

    # 高考分数相近
    current_score = current_user.get("gaokao_score") or 0
    candidate_score = candidate.get("gaokao_score") or 0
    if current_score > 0 and candidate_score > 0:
        score_diff = abs(current_score - candidate_score)
        if score_diff <= 20:
            reasons.append("高考分数相近")
            score += 20

    # 985/C9 同档次优先
    current_level = current_user.get("school_level") or ""
    candidate_level = candidate.get("school_level") or ""
    if current_level in ("C9", "985") and candidate_level in ("C9", "985"):
        reasons.append("985/C9院校")
        score += 10

    # 信誉分基础加成（高信誉者优先）
    score += candidate_rep / 10

    return score, reasons


async def enter_matching(activity_id: int, user_uid: str) -> dict:
    """
    进入匹配池

    Args:
        activity_id: 活动ID
        user_uid: 用户UID

    Returns:
        {"success": True, "in_pool": True}
    """
    # 检查活动是否存在
    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    if str(activity_id) not in _matching_pool:
        _matching_pool[str(activity_id)] = {}
    _matching_pool[str(activity_id)][user_uid] = {}

    return {"success": True, "in_pool": True}


def _normalize_conditions(conditions: dict) -> dict:
    """
    将前端匹配条件字段名统一转换为后端字段名

    支持：
    - force_same_school → require_same_school
    - force_985 → require_985
    - required_tags → 技能标签列表
    - score_min / min_reputation → min_reputation
    - same_region 保留但当前不参与筛选
    """
    normalized = {}
    normalized["require_985"] = conditions.get("force_985") or conditions.get("require_985") or False
    normalized["require_same_school"] = conditions.get("force_same_school") or conditions.get("require_same_school") or False

    # 技能标签：统一解析为列表
    normalized["required_tags"] = _parse_tags(conditions.get("required_tags"))

    # 信誉分要求：优先使用 min_reputation，否则使用 score_min
    min_rep = conditions.get("min_reputation")
    if min_rep is None:
        min_rep = conditions.get("score_min")
    normalized["min_reputation"] = int(min_rep) if min_rep is not None else 0

    return normalized


async def set_conditions(activity_id: int, user_uid: str,
                         require_985: bool = False,
                         require_same_school: bool = False,
                         min_reputation: int = 0,
                         required_tags: Optional[Union[str, List[str]]] = None,
                         # 兼容前端字段名
                         force_985: bool = False,
                         force_same_school: bool = False,
                         same_region: bool = False,
                         score_min: Optional[int] = None,
                         score_max: Optional[int] = None,
                         score_range: Optional[List[int]] = None,
                         **extra) -> dict:
    """
    设置匹配条件（985/同校/信誉分/技能标签）

    Args:
        activity_id: 活动ID
        user_uid: 用户UID
        require_985 / force_985: 是否强制要求985/C9
        require_same_school / force_same_school: 是否强制要求同校
        min_reputation / score_min: 最低信誉分要求
        required_tags: 技能标签要求（列表或逗号分隔字符串）
        same_region: 是否同地区（保留字段）
        score_range: 分数范围（保留字段）

    Returns:
        {"success": True}
    """
    # 字段归一化
    conditions = _normalize_conditions({
        "require_985": require_985,
        "require_same_school": require_same_school,
        "min_reputation": min_reputation,
        "required_tags": required_tags,
        "force_985": force_985,
        "force_same_school": force_same_school,
        "score_min": score_min,
        "score_max": score_max,
        "score_range": score_range,
        "same_region": same_region,
    })

    req_985 = conditions["require_985"]
    req_same_school = conditions["require_same_school"]
    min_rep = conditions["min_reputation"]
    req_tags = conditions["required_tags"]

    # 公平性校验
    if req_985:
        user = await user_dal.find_by_uid(user_uid)
        if user and user["school_level"] not in ("C9", "985"):
            raise ValueError("您不是985/C9高校学生，不能设置强制985条件")

    if req_same_school:
        user = await user_dal.find_by_uid(user_uid)
        if user and not user["school"]:
            raise ValueError("您未填写学校信息，不能设置同校条件")

    if str(activity_id) not in _matching_pool:
        _matching_pool[str(activity_id)] = {}
    if user_uid not in _matching_pool[str(activity_id)]:
        _matching_pool[str(activity_id)][user_uid] = {}

    _matching_pool[str(activity_id)][user_uid] = {
        "require_985": req_985,
        "require_same_school": req_same_school,
        "min_reputation": min_rep,
        "required_tags": req_tags
    }

    return {"success": True}


async def get_matching_result(activity_id: int, user_uid: str,
                              limit: int = 50) -> dict:
    """
    获取匹配结果

    筛选与排序逻辑：
    1. 获取当前用户信息
    2. 根据硬条件（985/同校/最低信誉分）筛选候选用户
    3. 为每个候选人计算综合匹配分与推荐理由
    4. 按匹配分降序排列（同校、技能匹配、信誉分/高考分相近、985/C9优先）

    Args:
        activity_id: 活动ID
        user_uid: 当前用户UID
        limit: 最多返回候选人数

    Returns:
        {"success": True, "candidates": list, "total": int}
    """
    current_user = await user_dal.find_by_uid(user_uid)
    if not current_user:
        raise ValueError("用户不存在")

    # 获取当前用户的匹配条件
    conditions = _matching_pool.get(str(activity_id), {}).get(user_uid, {})

    require_985 = conditions.get("require_985", False)
    require_same_school = conditions.get("require_same_school", False)
    min_reputation = conditions.get("min_reputation", 0)
    required_tags = conditions.get("required_tags", [])

    # 构建硬筛选查询条件
    query_conditions = ["u.uid != ?", "u.role = 'student'", "u.is_banned = 0"]
    params = [user_uid]

    if require_985:
        # 强制985/C9：候选人也必须是985/C9
        query_conditions.append("u.school_level IN ('C9', '985')")

    if require_same_school and current_user.get("school"):
        query_conditions.append("u.school = ?")
        params.append(current_user["school"])

    if min_reputation > 0:
        query_conditions.append("u.reputation_score >= ?")
        params.append(min_reputation)

    # 查询满足硬条件的候选人，同时取出 skills 用于推荐理由计算
    sql = f"""SELECT u.uid, u.username, u.school, u.school_level, u.province,
                     u.gaokao_score, u.reputation_score, u.avatar, u.bio, u.skills
              FROM users u
              WHERE {' AND '.join(query_conditions)}
              LIMIT ?"""
    params.append(limit * 3)  # 先多取一些，排序后再截断

    rows = await execute_query(sql, tuple(params))
    candidates = [dict(r) for r in rows]

    # 计算匹配分数和推荐理由
    scored_candidates = []
    for c in candidates:
        match_score, reasons = _calculate_match_score_and_reasons(
            current_user, c, required_tags
        )
        c["match_score"] = match_score
        c["recommend_reasons"] = reasons
        scored_candidates.append(c)

    # 按匹配分数降序排列
    scored_candidates.sort(key=lambda x: x["match_score"], reverse=True)

    # 截断到 limit
    scored_candidates = scored_candidates[:limit]

    # 增加前端字段别名，保证 activity.js / matching.js 正确展示
    result_candidates = []
    for c in scored_candidates:
        c["id"] = c["uid"]
        c["name"] = c["username"]
        c["school_name"] = c.get("school", "")
        c["school_level"] = c.get("school_level", "")
        c["reputation_score"] = c.get("reputation_score", 100)
        c["score_diff"] = abs(c.get("reputation_score", 100) - current_user.get("reputation_score", 100))
        # 将 skills 字段统一解析为列表返回给前端
        c["skills"] = _parse_tags(c.get("skills"))
        result_candidates.append(c)

    return {"success": True, "candidates": result_candidates, "total": len(result_candidates)}


async def create_team(activity_id: int, name: str, leader_uid: str,
                      max_members: int = 5) -> dict:
    """
    创建队伍

    Args:
        activity_id: 活动ID
        name: 队伍名称
        leader_uid: 队长UID
        max_members: 最大成员数

    Returns:
        {"success": True, "team_id": int}
    """
    if not name or not name.strip():
        raise ValueError("队伍名称不能为空")

    activity = await activity_dal.find_by_id(activity_id)
    if not activity:
        raise ValueError("活动不存在")

    team_id = await team_dal.create_team(activity_id, name.strip(), leader_uid, max_members)
    # 队长自动加入队伍
    await team_member_dal.add_member(team_id, leader_uid, "leader")

    # 返回完整队伍信息，便于前端直接渲染
    team = await get_team_detail(team_id)
    team["captain_id"] = team.get("leader_uid", "")
    return team


async def get_team_detail(team_id: int) -> dict:
    """获取队伍详情"""
    team = await team_dal.find_by_id(team_id)
    if not team:
        raise ValueError("队伍不存在")

    members = await team_dal.get_team_members(team_id)
    team["members"] = members
    return dict(team)


async def get_team_by_activity(activity_id: int, user_uid: str) -> Optional[dict]:
    """
    根据活动ID获取当前用户所属队伍

    前端 matching.js 在加载页面时通过 activity_id 查询用户是否已加入该活动的队伍
    """
    # 查询用户所在的所有 active 队伍
    user_teams = await team_dal.query_by_user(user_uid)
    for team in user_teams:
        if team.get("activity_id") == activity_id:
            members = await team_dal.get_team_members(team["id"])
            # 增加前端字段别名
            for m in members:
                m["id"] = m.get("user_uid", "")
                m["name"] = m.get("username", "")
            team["members"] = members
            # 增加 captain_id 别名，与前端 team.captain_id 对应
            team["captain_id"] = team.get("leader_uid", "")
            return dict(team)
    return None


async def join_team(team_id: int, user_uid: str) -> dict:
    """加入队伍"""
    team = await team_dal.find_by_id(team_id)
    if not team:
        raise ValueError("队伍不存在")

    if team["status"] != "active":
        raise ValueError("队伍已解散")

    if await team_member_dal.is_member(team_id, user_uid):
        raise ValueError("您已在队伍中")

    member_count = await team_dal.get_member_count(team_id)
    if member_count >= team["max_members"]:
        raise ValueError("队伍已满")

    await team_member_dal.add_member(team_id, user_uid)
    return {"success": True}


async def leave_team(team_id: int, user_uid: str) -> dict:
    """退出队伍"""
    team = await team_dal.find_by_id(team_id)
    if not team:
        raise ValueError("队伍不存在")

    if not await team_member_dal.is_member(team_id, user_uid):
        raise ValueError("您不在队伍中")

    role = await team_member_dal.get_member_role(team_id, user_uid)

    if role == "leader":
        raise ValueError("队长不能直接退出，请先转让队长或解散队伍")

    await team_member_dal.remove_member(team_id, user_uid)
    return {"success": True}


async def disband_team(team_id: int, user_uid: str) -> dict:
    """解散队伍（仅队长）"""
    team = await team_dal.find_by_id(team_id)
    if not team:
        raise ValueError("队伍不存在")

    if team["leader_uid"] != user_uid:
        raise PermissionError("只有队长可以解散队伍")

    await team_dal.delete_team(team_id)
    return {"success": True}
