"""
信誉分数据访问层兼容模块

职责：为保持旧代码向后兼容，将原有 reputation_dal 接口透传到新的
reputation_log_dal 实现。新业务代码建议直接使用 backend.dal.reputation_log_dal。
"""

# 透传新模块的所有公开函数，保证已有导入路径不报错
from backend.dal.reputation_log_dal import (
    add_log,
    get_logs_by_user,
    get_user_logs,
    get_all_logs,
    count_logs,
    count_user_logs,
)
