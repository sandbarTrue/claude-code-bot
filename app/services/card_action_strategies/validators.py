"""Validators for card action strategies."""

import os
from typing import Optional

from app.config import settings
from app.services.card_action_strategies.base_action import CardActionResult


class CardActionValidator:
    """卡片动作验证工具类"""

    @staticmethod
    def validate_user_permission(
        user_id: str, chat_id: str
    ) -> Optional[CardActionResult]:
        """验证用户权限"""
        if user_id not in settings.ALLOWED_USERS:
            return CardActionResult(
                success=False, message="❌ 您没有权限执行此操作", need_send_message=True
            )
        return None

    @staticmethod
    def validate_path_exists(path: str, chat_id: str) -> Optional[CardActionResult]:
        """验证路径存在且为目录"""
        if not path or not os.path.exists(path) or not os.path.isdir(path):
            return CardActionResult(
                success=False, message=f"❌ 无效目录: {path}", need_send_message=True
            )
        return None

    @staticmethod
    def validate_required_fields(
        data: dict, required_fields: list, chat_id: str
    ) -> Optional[CardActionResult]:
        """验证必需字段"""
        missing_fields = []
        for field in required_fields:
            if field not in data or not data[field]:
                missing_fields.append(field)

        if missing_fields:
            return CardActionResult(
                success=False,
                message=f"❌ 缺少必要的参数: {', '.join(missing_fields)}",
                need_send_message=True,
            )
        return None
