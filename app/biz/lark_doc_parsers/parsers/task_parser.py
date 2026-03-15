"""
任务块类型解析器
支持 TASK (35) 块类型的解析
"""

import asyncio
from typing import Optional

from lark_oapi.api.docx.v1 import Block

from app.biz.lark_doc_parsers.core.annotations import BlockType
from app.biz.lark_doc_parsers.models.lark_doc_enums import BlockTypeEnum
from app.biz.lark_doc_parsers.models.parse_models import BlockParseResult, ParseContext
from app.biz.lark_doc_parsers.parsers.common_element_parse import parse_text_element
from app.utils.logger import get_logger

logger = get_logger(__name__)


@BlockType(block_type=BlockTypeEnum.TASK.id, description="任务块", priority=10)
async def parse_task(block: Block, parse_context: ParseContext) -> BlockParseResult:
    """
    解析任务块

    数据结构：
    block.task = {
        "elements": [...],  # 任务描述文本（标准文本元素数组）
        "style": {
            "done": false,  # 完成状态：true已完成，false未完成
            "due_date": "2024-01-15",  # 截止日期，ISO格式
            "assignee": {
                "user_id": "123456",  # 负责人用户ID
                "user_name": "张三"   # 负责人姓名（可选）
            },
            "priority": "high",  # 优先级：high、medium、low
            "start_date": "2024-01-01",  # 开始日期（可选）
            "progress": 75  # 进度百分比（可选）
        }
    }
    """
    try:
        # 检查任务数据是否存在
        if not hasattr(block, "task") or block.task is None:
            return BlockParseResult(
                block_id=block.block_id,
                success=False,
                markdown_str="",
                error_message="任务块缺少task属性",
            )

        task_data = block.task
        task_content = ""

        # 1. 解析任务描述文本
        if hasattr(task_data, "elements") and task_data.elements:
            for element in task_data.elements:
                element_result = await parse_text_element(element)
                if element_result:
                    task_content += element_result

        task_description = task_content.strip()

        # 2. 获取任务状态和其他属性
        task_style = getattr(task_data, "style", None)
        if not task_style:
            # 没有样式信息，返回基础任务格式
            return BlockParseResult(
                block_id=block.block_id,
                success=True,
                markdown_str=f"- [ ] {task_description}\n" if task_description else "",
                error_message="",
            )

        # 3. 解析任务状态
        done = getattr(task_style, "done", False)
        progress = getattr(task_style, "progress", None)

        # 确定任务状态符号
        if done:
            status = "[x]"
            status_icon = "✅"
        elif progress is not None and progress < 100:
            status = "[-]"  # 部分完成状态
            status_icon = f"(进度: {progress}%)"
        else:
            status = "[ ]"
            status_icon = ""

        # 4. 解析优先级
        priority = getattr(task_style, "priority", None)
        priority_icon = ""
        priority_tag = ""

        if priority:
            if priority == "high":
                priority_icon = "🔴"
                priority_tag = " #高优先级"
            elif priority == "medium":
                priority_icon = "🟡"
                priority_tag = " #中优先级"
            elif priority == "low":
                priority_icon = "🟢"
                priority_tag = " #低优先级"

        # 5. 解析负责人
        assignee_info = getattr(task_style, "assignee", None)
        assignee_str = ""
        if assignee_info:
            # 优先使用用户名，如果没有则使用用户ID
            user_name = getattr(assignee_info, "user_name", None)
            user_id = getattr(assignee_info, "user_id", None)

            if user_name:
                assignee_str = f" @{user_name}"
            elif user_id:
                assignee_str = f" @{user_id}"

        # 6. 解析截止日期
        due_date = getattr(task_style, "due_date", None)
        due_date_str = ""
        if due_date:
            due_date_str = f" 📅 {due_date}"

        # 7. 构建最终的任务Markdown格式
        task_markdown = f"- {status}"

        # 添加优先级图标
        if priority_icon:
            task_markdown += f" {priority_icon}"

        # 添加任务描述
        if task_description:
            task_markdown += f" {task_description}"

        # 添加负责人
        task_markdown += assignee_str

        # 添加截止日期
        task_markdown += due_date_str

        # 添加状态图标（已完成任务）
        if done and status_icon:
            task_markdown += f" {status_icon}"
        elif progress is not None and progress < 100:
            task_markdown += f" {status_icon}"

        # 添加优先级标签
        task_markdown += priority_tag

        task_markdown += "\n"

        return BlockParseResult(
            block_id=block.block_id,
            success=True,
            markdown_str=task_markdown,
            error_message="",
        )

    except Exception as e:
        logger.error(f"解析任务块失败: {str(e)}", exc_info=True)
        return BlockParseResult(
            block_id=block.block_id,
            success=False,
            markdown_str="",
            error_message=f"解析任务块失败: {str(e)}",
        )
