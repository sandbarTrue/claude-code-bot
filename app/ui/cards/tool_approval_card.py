"""Tool approval card builder.

Keep business payload (action.value) minimal and stable.
"""

from __future__ import annotations

import json
from typing import Any, Dict


def build_tool_confirmation_card(
    *,
    chat_id: str,
    expected_user_id: str,
    tool_use_id: str,
    tool_name: str,
    tool_input: Dict[str, Any] | None,
    is_dangerous: bool = False,
) -> Dict[str, Any]:
    input_text = (
        json.dumps(tool_input, ensure_ascii=False, indent=2) if tool_input else "无参数"
    )

    header_template = "red" if is_dangerous else "blue"
    header_title = "⚠️ 危险命令警告" if is_dangerous else "🛠️ 工具使用请求"

    elements: list[dict[str, Any]] = [
        {
            "tag": "markdown",
            "content": f"<at id={expected_user_id}></at> 请及时确认工具执行",
        },
        {
            "tag": "div",
            "text": {"tag": "lark_md", "content": f"**工具名称:** {tool_name}"},
        },
    ]

    if tool_input:
        elements.append(
            {
                "tag": "div",
                "text": {
                    "tag": "markdown",
                    "content": f"**输入参数:**\n```json\n{input_text[:500]}\n```",
                },
            }
        )

    if is_dangerous:
        elements.append(
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": "🔴 **警告:** 检测到潜在危险命令，请谨慎操作！",
                },
            }
        )

    # Action payload: minimal + authorization
    approve_value = {
        "action": "approve_tool",
        "chat_id": chat_id,
        "tool_use_id": tool_use_id,
        "expected_user_id": expected_user_id,
    }
    deny_value = {
        "action": "deny_tool",
        "chat_id": chat_id,
        "tool_use_id": tool_use_id,
        "expected_user_id": expected_user_id,
    }
    deny_reason_value = {
        "action": "deny_reason_input",
        "chat_id": chat_id,
        "tool_use_id": tool_use_id,
        "expected_user_id": expected_user_id,
    }

    elements.append(
        {
            "tag": "action",
            "actions": [
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "✅ 允许执行"},
                    "type": "primary",
                    "value": approve_value,
                },
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "❌ 拒绝执行"},
                    "type": "danger",
                    "value": deny_value,
                },
                {
                    "tag": "input",
                    "name": "deny_reason",
                    "placeholder": {
                        "tag": "plain_text",
                        "content": "如有拒绝理由请补充",
                    },
                    "input_type": "multiline_text",
                    "value": deny_reason_value,
                },
            ],
        }
    )

    return {
        "header": {
            "title": {"tag": "plain_text", "content": header_title},
            "template": header_template,
        },
        "elements": elements,
    }
