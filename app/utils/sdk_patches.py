"""
Claude Agent SDK 补丁模块

修复 SDK 中的已知问题，需要在应用启动时尽早调用 apply_all_patches()
"""

from app.utils.logger import get_logger

logger = get_logger(__name__)


def patch_thinking_block_signature():
    """
    修复 claude_agent_sdk 中 thinking 块缺少 signature 字段的问题

    问题描述:
        当 Claude API 返回的 thinking 块缺少 signature 字段时，
        SDK 的 message_parser.py 会抛出 KeyError，导致 MessageParseError。

    原因:
        - Claude API 的 clear_thinking beta 功能可能清除之前轮次的 thinking 内容
        - 会话恢复时之前的 thinking 块可能已被清理
        - Claude 4 模型返回 summarized thinking 时的边缘情况

    解决方案:
        对 SDK 的 parse_message 函数进行 monkey patch，
        为缺少 signature 的 thinking 块添加空 signature。

    参考:
        - GitHub Issue: https://github.com/anthropics/claude-agent-sdk-python/issues/443
    """
    try:
        from claude_agent_sdk._internal import message_parser

        original_parse_message = message_parser.parse_message

        def patched_parse_message(data):
            """
            补丁后的 parse_message 函数
            在解析前预处理数据，为缺少 signature 的 thinking 块添加空值
            """
            if isinstance(data, dict) and data.get("type") == "assistant":
                message = data.get("message", {})
                content = message.get("content", [])
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict):
                            if (
                                block.get("type") == "thinking"
                                and "signature" not in block
                            ):
                                block["signature"] = ""
                                logger.debug("已为 thinking 块补充空 signature 字段")
            return original_parse_message(data)

        # 应用补丁
        message_parser.parse_message = patched_parse_message
        return True

    except ImportError as e:
        logger.warning(f"无法导入 claude_agent_sdk，跳过补丁: {e}")
        return False
    except Exception as e:
        logger.error(f"应用 SDK 补丁失败: {e}", exc_info=True)
        return False


def apply_all_patches():
    """
    应用所有 SDK 补丁

    应该在应用启动时尽早调用此函数，在导入 claude_agent_sdk 的其他模块之前。
    """

    patches_applied = 0
    patches_failed = 0

    # 补丁列表
    patches = [
        ("thinking_block_signature", patch_thinking_block_signature),
    ]

    for name, patch_func in patches:
        try:
            if patch_func():
                patches_applied += 1
            else:
                patches_failed += 1
        except Exception as e:
            logger.error(f"补丁 {name} 执行异常: {e}", exc_info=True)
            patches_failed += 1

    return patches_failed == 0
