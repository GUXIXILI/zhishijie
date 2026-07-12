"""
日志工具模块 - 配置日志系统，提供敏感信息脱敏功能

职责：
- 配置全局日志格式和输出
- 提供手机号、身份证号等敏感信息脱敏方法
- 支持文件和控制台双输出
"""

import logging
import re
from typing import Optional
from config.settings import LOG_FILE, LOG_DIR


def desensitize_phone(phone: str) -> str:
    """
    手机号脱敏：保留前3位和后4位，中间用星号替换

    Args:
        phone: 原始手机号

    Returns:
        脱敏后的手机号，如果格式不对则返回原字符串
    """
    if not phone or len(phone) != 11:
        return phone
    return phone[:3] + '****' + phone[-4:]


def desensitize_id_card(id_card: str) -> str:
    """
    身份证号脱敏：保留前6位和后4位，中间用星号替换

    Args:
        id_card: 原始身份证号

    Returns:
        脱敏后的身份证号，如果格式不对则返回原字符串
    """
    if not id_card or len(id_card) not in (15, 18):
        return id_card
    return id_card[:6] + '*' * (len(id_card) - 10) + id_card[-4:]


def desensitize_email(email: str) -> str:
    """
    邮箱脱敏：保留用户名首字符和域名，中间用星号替换

    Args:
        email: 原始邮箱地址

    Returns:
        脱敏后的邮箱地址
    """
    if '@' not in email:
        return email
    username, domain = email.split('@', 1)
    if len(username) <= 1:
        return email
    return username[0] + '*' * (len(username) - 1) + '@' + domain


def desensitize_text(text: str) -> str:
    """
    自动识别并脱敏文本中的敏感信息

    Args:
        text: 原始文本

    Returns:
        脱敏后的文本
    """
    # 脱敏手机号（11位数字）
    text = re.sub(r'(\d{3})\d{4}(\d{4})', r'\1****\2', text)
    # 脱敏身份证号（18位）
    text = re.sub(r'(\d{6})\d{8}(\d{4})', r'\1********\2', text)
    # 脱敏身份证号（15位）
    text = re.sub(r'(\d{6})\d{5}(\d{4})', r'\1*****\2', text)
    return text


def setup_logger(log_level: str = "INFO") -> logging.Logger:
    """
    配置并初始化全局日志器

    Args:
        log_level: 日志级别，默认为INFO

    Returns:
        配置好的日志器实例
    """
    # 创建日志目录
    LOG_DIR.mkdir(exist_ok=True, parents=True)

    # 获取根日志器
    logger = logging.getLogger()
    logger.setLevel(log_level)

    # 避免重复添加处理器
    if logger.handlers:
        for handler in logger.handlers:
            logger.removeHandler(handler)

    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 控制台输出
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件输出
    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding='utf-8',
        mode='a'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    获取命名日志器

    Args:
        name: 日志器名称，默认为None返回根日志器

    Returns:
        日志器实例
    """
    return logging.getLogger(name)
