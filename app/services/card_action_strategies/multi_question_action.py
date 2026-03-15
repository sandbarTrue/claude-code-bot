"""
多问题收集卡片操作策略
处理AskUserQuestion的分步问题收集流程
"""

import json
from pickle import FALSE

from app.services.card_action_strategies.base_action import (
    BaseCardActionStrategy,
    CardActionContext,
    CardActionResult,
)
from app.services.hooks_service import hooks_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CollectFormAnswersAction(BaseCardActionStrategy):
    """收集表单答案动作（一次性收集所有问题）"""

    @property
    def action_type(self) -> str:
        return "collect_form_answers"

    @property
    def description(self) -> str:
        return "一次性收集表单中的所有问题答案"

    async def execute(self, context: CardActionContext) -> CardActionResult:
        """执行收集表单答案"""
        try:
            tool_use_id = context.action_data.get("tool_use_id")
            total_questions = context.action_data.get("total_questions", 0)

            logger.info(
                f"收集表单答案 - tool_use_id: {tool_use_id}, total_questions: {total_questions}"
            )

            # 初始化收集数据
            collected_data = {}
            missing_required = []

            # 获取会话数据以检查问题配置
            questions = hooks_service.get_questions(tool_use_id)

            # 遍历所有问题，收集答案
            for idx in range(total_questions):
                # 获取问题配置（用于检查是否必填）
                question_config = questions[idx] if idx < len(questions) else {}
                is_required = question_config.get("required", False)

                # 获取答案
                answer_key = f"answer_{idx}"
                answer = context.action.form_value.get(answer_key, "")

                # 处理多选答案（可能是数组）
                if isinstance(answer, list):
                    answer = ", ".join(answer)

                # 检查必填字段
                if is_required and (not answer or not str(answer).strip()):
                    missing_required.append(f"问题 {idx + 1}")

                # 保存答案
                question_key = question_config["question"]
                collected_data[question_key] = str(answer).strip() if answer else ""

                # 获取补充内容（可选）
                supplement_key = f"supplement_{idx}"
                supplement = context.action.form_value.get(supplement_key, "")
                if supplement:
                    multi_select = question_config.get("multiSelect", False)
                    if multi_select:
                        sp = ", " if len(collected_data[f"{question_key}"]) > 1 else ""
                        collected_data[f"{question_key}"] = (
                            collected_data[f"{question_key}"]
                            + sp
                            + str(supplement).strip()
                        )
                    else:
                        collected_data[f"{question_key}"] = str(supplement).strip()

            logger.info(
                f"表单答案收集完成 - tool_use_id: {tool_use_id}, 收集了 {len(collected_data)} 个答案, collected_data: {json.dumps(collected_data, ensure_ascii=False)}"
            )

            # 通知hooks服务所有数据收集完成
            hooks_service.handle_question_responses(tool_use_id, collected_data)

            # 发送完成消息
            completion_message = f"✅ 所有 {total_questions} 个问题的答案已提交完成！"

            return CardActionResult(
                success=True, need_send_message=True, message=completion_message
            )

        except Exception as e:
            logger.error(f"收集表单答案失败: {e}", exc_info=True)
            return CardActionResult(
                success=False, error=str(e), message=f"❌ 提交失败: {str(e)}"
            )
