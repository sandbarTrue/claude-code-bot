"""
公共元素解析器

Note: system-side Feishu document/comment fetching has been removed. This parser module
is not used by the bot runtime anymore.
"""

from lark_oapi.api.docx.v1 import TextElement, TextRun


async def parse_comment_text(comment_id: str, doc_token: str) -> str:
    # Deprecated: no system-side comment fetching
    return ""


async def parse_text_element(element: TextElement) -> str:
    """
    解析单个文本元素

    Args:
        element: TextElement对象

    Returns:
        解析后的文本字符串
    """
    if element is None:
        return ""

    # 处理普通文本
    if element.text_run is not None:
        return parse_text_run(element.text_run)

    # 处理数学公式
    if element.equation is not None:
        equation = element.equation
        if equation.content:
            return f"${equation.content}$"
        return ""

    # 处理@文档
    if element.mention_doc is not None:
        mention_doc = element.mention_doc
        title = getattr(mention_doc, "title", "") or ""
        return f"@{title}"

    # 处理内联文件
    if element.file is not None:
        inline_file = element.file
        file_name = getattr(inline_file, "file_name", "") or ""
        return f"[{file_name}]"

    # 处理链接预览
    if element.link_preview is not None:
        link_preview = element.link_preview
        url = getattr(link_preview, "url", "") or ""
        return f"[{url}]"

    # 处理日期提醒
    if element.reminder is not None:
        reminder = element.reminder
        expire_time = getattr(reminder, "expire_time", "") or ""
        return f"📅{expire_time}"

    # 未支持的元素类型
    if element.undefined is not None:
        return "[未支持内容]"

    return ""


def parse_text_run(text_run: TextRun) -> str:
    """
    解析TextRun对象

    Args:
        text_run: TextRun对象

    Returns:
        解析后的文本字符串
    """
    if text_run is None:
        return ""

    content = text_run.content or ""

    # 如果没有样式信息，直接返回内容
    if text_run.text_element_style is None:
        return content

    style = text_run.text_element_style

    # 处理加粗
    if style.bold:
        content = f"**{content}**"

    # 处理斜体
    if style.italic:
        content = f"*{content}*"

    # 处理删除线
    if style.strikethrough:
        content = f"~~{content}~~"

    # 处理下划线
    if style.underline:
        content = f"<u>{content}</u>"

    # 处理行内代码
    if style.inline_code:
        content = f"`{content}`"

    # 处理链接
    if style.link is not None and style.link.url:
        url = style.link.url
        return f"[{content}]({url})"

    # 处理背景色
    if style.background_color is not None:
        # 背景色在Markdown中没有标准表示，使用HTML
        content = (
            f'<span style="background-color: {style.background_color}">{content}</span>'
        )

    # 处理文字颜色
    if style.text_color is not None:
        # 文字颜色在Markdown中没有标准表示，使用HTML
        content = f'<span style="color: {style.text_color}">{content}</span>'

    return content
