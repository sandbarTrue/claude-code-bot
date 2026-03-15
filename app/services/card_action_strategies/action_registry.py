"""Card action registry for managing action strategies."""

from typing import Dict, Optional

from app.services.card_action_strategies.base_action import BaseCardActionStrategy
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CardActionRegistry:
    """Registry for managing card action strategies."""

    def __init__(self) -> None:
        """Initialize the action registry."""
        self._actions: Dict[str, BaseCardActionStrategy] = {}
        self._register_default_actions()

    def _register_default_actions(self) -> None:
        """Register all default card actions."""
        # 延迟导入避免循环依赖
        from app.services.card_action_strategies.add_to_workspace_action import (
            AddToWorkspaceAction,
        )
        from app.services.card_action_strategies.approve_tool_action import (
            ApproveToolAction,
        )
        from app.services.card_action_strategies.browse_directory_action import (
            BrowseDirectoryAction,
        )
        from app.services.card_action_strategies.cancel_rewind_action import (
            CancelRewindAction,
        )
        from app.services.card_action_strategies.confirm_rewind_action import (
            ConfirmRewindAction,
        )
        from app.services.card_action_strategies.create_group_chat_action import (
            CreateGroupChatAction,
        )
        from app.services.card_action_strategies.deny_reason_input_action import (
            DenyReasonInputAction,
        )
        from app.services.card_action_strategies.deny_tool_action import DenyToolAction
        from app.services.card_action_strategies.execute_slash_command_action import (
            ExecuteSlashCommandAction,
        )
        from app.services.card_action_strategies.memory_actions import (
            ConfirmMemoryAllAction,
            ConfirmMemorySingleAction,
            RejectMemoryAllAction,
            RejectMemorySingleAction,
        )
        from app.services.card_action_strategies.multi_question_action import (
            CollectFormAnswersAction,
        )
        from app.services.card_action_strategies.navigate_back_action import (
            NavigateBackAction,
        )
        from app.services.card_action_strategies.remove_from_workspace_action import (
            RemoveFromWorkspaceAction,
        )
        from app.services.card_action_strategies.select_and_set_cwd_action import (
            SelectAndSetCwdAction,
        )
        from app.services.card_action_strategies.session_actions import (
            RefreshSessionsListAction,
            ResumeInCurrentChatAction,
            ResumeInNewGroupAction,
            ShowSessionDetailAction,
        )
        from app.services.card_action_strategies.session_pagination_actions import (
            SessionsPageNextAction,
            SessionsPagePreviousAction,
        )
        from app.services.card_action_strategies.switch_mode_action import (
            SwitchModeAction,
        )
        from app.services.card_action_strategies.select_global_model_action import (
            SelectGlobalModelAction,
        )

        actions = [
            BrowseDirectoryAction(),
            NavigateBackAction(),
            SelectAndSetCwdAction(),
            CreateGroupChatAction(),
            AddToWorkspaceAction(),
            RemoveFromWorkspaceAction(),
            ApproveToolAction(),
            DenyToolAction(),
            DenyReasonInputAction(),
            SwitchModeAction(),
            SelectGlobalModelAction(),
            CollectFormAnswersAction(),
            # 新增：会话管理相关动作
            ShowSessionDetailAction(),
            ResumeInCurrentChatAction(),
            ResumeInNewGroupAction(),
            RefreshSessionsListAction(),
            # 新增：会话列表分页动作
            SessionsPagePreviousAction(),
            SessionsPageNextAction(),
            # 新增：Memory 相关动作
            ConfirmMemoryAllAction(),
            RejectMemoryAllAction(),
            ConfirmMemorySingleAction(),
            RejectMemorySingleAction(),
            # 新增：执行 slash 命令动作
            ExecuteSlashCommandAction(),
            # 新增：撤回操作动作
            ConfirmRewindAction(),
            CancelRewindAction(),
        ]

        for action in actions:
            self.register_action(action)

    def register_action(self, action: BaseCardActionStrategy) -> None:
        """Register an action strategy."""
        self._actions[action.action_type] = action
        logger.info(f"已注册卡片动作: {action.action_type}")

    def get_action(self, action_type: str) -> Optional[BaseCardActionStrategy]:
        """Get an action strategy by type."""
        return self._actions.get(action_type)
