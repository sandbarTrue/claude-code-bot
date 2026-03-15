import re
from typing import List


def split_long_message(text: str, max_length: int) -> list:
    """
    将长文本按最大长度分割为多个子字符串

    :param text: 要分割的长文本
    :param max_length: 每个子字符串的最大长度（包括换行符）
    :return: 分割后的子字符串列表
    """
    if not text:
        return []

    if len(text) <= max_length:
        return [text]

    # 按行分割，保持行的完整性
    lines = text.split("\n")
    result = []
    current_part = ""

    for line in lines:
        # 如果单行就超过最大长度，需要强制分割
        if len(line) > max_length:
            # 先保存当前部分
            if current_part:
                result.append(current_part)
                current_part = ""

            # 对超长行进行强制分割
            for i in range(0, len(line), max_length):
                chunk = line[i : i + max_length]
                result.append(chunk)
        else:
            # 检查加上当前行是否会超过最大长度
            if len(current_part) + len(line) + (1 if current_part else 0) > max_length:
                # 如果会超过，先保存当前部分
                if current_part:
                    result.append(current_part)
                current_part = line
            else:
                # 否则添加到当前部分
                if current_part:
                    current_part += "\n" + line
                else:
                    current_part = line

    # 保存最后一部分
    if current_part:
        result.append(current_part)

    return result


def is_allowed_user(user_id: str) -> bool:
    """
    检查用户是否被允许使用机器人

    :param user_id: 要检查的用户ID
    :return: 如果用户被允许则返回True，否则返回False
    """
    from app.config import settings

    # 如果未启用用户白名单验证，则允许所有用户
    if not settings.ENABLE_USER_WHITELIST:
        return True

    # 检查用户ID是否在白名单中
    return user_id in settings.ALLOWED_USERS

