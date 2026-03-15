"""Base classes for card action strategies."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from lark_oapi.event.callback.model.p2_card_action_trigger import CallBackAction
from pydantic import BaseModel


class CardActionContext(BaseModel):
    """卡片动作执行上下文"""

    model_config = {"arbitrary_types_allowed": True}

    chat_id: str
    user_id: Optional[str] = None
    action_data: Dict[str, Any]
    action: CallBackAction  # 原始动作对象


class CardActionResult(BaseModel):
    """卡片动作执行结果"""

    success: bool = True
    message: Optional[str] = None
    error: Optional[str] = None
    need_send_message: bool = True  # 是否需要发送消息


class BaseCardActionStrategy(ABC):
    """卡片动作策略基类"""

    @property
    @abstractmethod
    def action_type(self) -> str:
        """返回动作类型"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """返回动作描述"""
        pass

    @abstractmethod
    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行卡片动作"""
        pass

    def validate_required_params(
        self, context: CardActionContext, required_params: List[str]
    ) -> Optional[CardActionResult]:
        """验证必需参数"""
        missing_params = []
        for param in required_params:
            if param not in context.action_data or not context.action_data[param]:
                missing_params.append(param)

        if missing_params:
            return CardActionResult(
                success=False,
                error=f"缺少必要的参数: {', '.join(missing_params)}",
                message=f"❌ 缺少必要的参数: {', '.join(missing_params)}",
            )
        return None
