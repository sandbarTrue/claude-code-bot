import json
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import datetime


# preview 策略（工具参数/结果尽量粗略即可）
max_len_tool_param_preview: int = 80 * 5
max_len_tool_result_preview: int = 200
@dataclass
class RunCardConfig:
    title_running: str = "⏳ 推理执行中"
    title_success: str = "✅ 推理执行完成"
    title_partial_fail: str = "⚠️ 工具执行完成（含失败）"
    template_running: str = "blue"
    template_success: str = "green"
    template_fail: str = "orange"

    # 截断策略（你选择：错误更长）
    max_len_success: int = 200
    max_len_error: int = 1000

    # preview 策略（工具参数/结果尽量粗略即可）
    max_len_tool_param_preview: int = 80 * 5
    max_len_tool_result_preview: int = 200

    # 事件窗口（共享最近 N 条：text/thinking/tool）
    max_events: int = 8


    # 思考片段上限（如果写入卡片）
    max_len_thinking: int = 100


def _truncate(text: str, max_len: int) -> str:
    if max_len <= 0:
        return ""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "…"


def _pretty_json(data: Any) -> str:
    try:
        return json.dumps(data, ensure_ascii=False, indent=2)
    except Exception:
        return str(data)


def _format_tokens(n: Optional[int]) -> str:
    if n is None:
        return "-"
    if n < 1000:
        return str(n)
    if n < 1_000_000:
        val = n / 1_000
        s = f"{val:.1f}".rstrip("0").rstrip(".")
        return f"{s}k"
    if n < 1_000_000_000:
        val = n / 1_000_000
        s = f"{val:.2f}".rstrip("0").rstrip(".")
        return f"{s}M"
    val = n / 1_000_000_000
    s = f"{val:.2f}".rstrip("0").rstrip(".")
    return f"{s}B"


def _format_duration_ms(ms: Optional[int]) -> str:
    if ms is None:
        return "-"
    if ms < 1000:
        return f"{ms}ms"
    total_s = ms / 1000.0
    if total_s < 60:
        s = f"{total_s:.1f}".rstrip("0").rstrip(".")
        return f"{s}s"

    total_int_s = int(total_s)
    h = total_int_s // 3600
    m = (total_int_s % 3600) // 60
    s = total_int_s % 60
    if h > 0:
        return f"{h}h{m}m{s}s"
    return f"{m}m{s}s"


def _short_id(tool_call_id: str) -> str:
    if not tool_call_id:
        return ""
    if len(tool_call_id) <= 14:
        return tool_call_id
    return f"{tool_call_id[:6]}…{tool_call_id[-4:]}"


def _short_path(path: str, keep: int = 3) -> str:
    if not path:
        return ""
    path = path.replace("\\", "/")
    parts = [p for p in path.split("/") if p]
    if len(parts) <= keep:
        return "/".join(parts)
    return "…/" + "/".join(parts[-keep:])


def _tool_brief(tool_name: str, tool_input: Any) -> str:
    name = (tool_name or "").lower()
    try:
        if isinstance(tool_input, dict):
            if name in ("read", "read_file"):
                return f"path={_short_path(str(tool_input.get('file_path', '')))}"
            if name in ("write", "write_file"):
                return f"file={_short_path(str(tool_input.get('file_path', '')))}"
            if name == "edit":
                return f"file={_short_path(str(tool_input.get('file_path', '')))}"
            if name == "bash":
                cmd = str(tool_input.get("command", ""))
                return f"cmd={_truncate(cmd, max_len_tool_param_preview)}"
            if name == "task":
                return f"agent={tool_input.get('subagent_type','')} desc={_truncate(str(tool_input.get('description','')), max_len_tool_param_preview)}"
    except Exception:
        pass

    return _truncate(_pretty_json(tool_input), 60)




@dataclass
class ToolEntry:
    tool_call_id: str
    tool_name: str
    brief: str
    status: str  # running|success|error
    elapsed_ms: Optional[int] = None
    is_error: bool = False
    result_preview: str = ""


@dataclass
class EventEntry:
    kind: str  # text|thinking|tool
    key: str  # stable key for update (e.g. tool_call_id) or generated id
    content: str
    is_tool: bool = False
    is_tool_error: bool = False


class RunExecutionCard:
    """单张 Run 执行卡：维护共享事件窗口，并按需重建 elements。"""

    def __init__(self, user_id: str, config: Optional[RunCardConfig] = None):
        self.user_id = user_id
        self.config = config or RunCardConfig()

        # 共享事件窗口（只渲染最近 N 条）
        self.events: List[EventEntry] = []

        # tool_call_id -> tool 状态（用于把开始/完成合并成一条）
        self.tools: Dict[str, ToolEntry] = {}

        # 工具计数（用于窗口外聚合；只统计工具）
        self.total_tool_count = 0
        self.total_tool_fail_count = 0
        self.omitted_tool_count = 0
        self.omitted_tool_fail_count = 0

        # 汇总 metrics（用于最终/过程展示）
        self.total_tokens: Optional[int] = None
        self.duration_ms: Optional[int] = None

        # 构建后的 elements（每次 render() 生成）
        self.elements: List[Dict[str, Any]] = []

    def _push_event(self, entry: EventEntry):
        self.events.append(entry)
        self._trim_events_if_needed()

    def _upsert_event_by_key(
        self,
        kind: str,
        key: str,
        content: str,
        *,
        is_tool: bool = False,
        is_tool_error: bool = False,
    ):
        for i in range(len(self.events) - 1, -1, -1):
            e = self.events[i]
            if e.kind == kind and e.key == key:
                self.events[i] = EventEntry(
                    kind=kind,
                    key=key,
                    content=content,
                    is_tool=is_tool,
                    is_tool_error=is_tool_error,
                )
                return
        self._push_event(EventEntry(kind=kind, key=key, content=content, is_tool=is_tool, is_tool_error=is_tool_error))

    def _trim_events_if_needed(self):
        max_events = max(1, int(self.config.max_events))
        if len(self.events) <= max_events:
            return

        overflow = len(self.events) - max_events
        removed = self.events[:overflow]
        self.events = self.events[overflow:]

        # 只对工具做聚合计数
        for e in removed:
            if e.is_tool:
                self.omitted_tool_count += 1
                if e.is_tool_error:
                    self.omitted_tool_fail_count += 1

    def build_card(self, status: str) -> Dict[str, Any]:
        # 先按最新状态重建 elements
        self.render(status=status)

        if status == "running":
            title, template = self.config.title_running, self.config.template_running
        elif status == "success":
            title, template = self.config.title_success, self.config.template_success
        else:
            title, template = self.config.title_partial_fail, self.config.template_fail

        return {
            "schema": "2.0",
            "config": {"wide_screen_mode": True, "enable_forward": True},
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": template,
            },
            "body": {
                "elements": self.elements,
            },
        }

    def render(self, status: str):
        els: List[Dict[str, Any]] = []
        els.append({"tag": "markdown", "content": "**执行日志：**"})

        # 省略摘要（只统计工具）
        if self.omitted_tool_count > 0:
            fail_part = f"（失败 {self.omitted_tool_fail_count}）" if self.omitted_tool_fail_count else ""
            els.append({"tag": "markdown", "content": f"_已省略工具：{self.omitted_tool_count}{fail_part}_"})

        els.append({"tag": "hr"})

        # 事件窗口
        for e in self.events:
            els.append({"tag": "markdown", "content": e.content})

        # 汇总
        els.append({"tag": "hr"})
        lines = []
        lines.append(f"- 工具调用：{self.total_tool_count}（失败 {self.total_tool_fail_count}）")
        if self.total_tokens is not None:
            lines.append(f"- Tokens：{_format_tokens(self.total_tokens)}")
        if self.duration_ms is not None:
            lines.append(f"- 耗时：{_format_duration_ms(self.duration_ms)}")

        els.append(
            {"tag": "markdown", "content": "**本轮汇总** \n" + "\n".join(lines)}
        )

        self.elements = els

    def append_text_chunk(self, text: str) -> Optional[str]:
        txt = (text or "").strip("\n")
        if not txt:
            return None
        key = str(time.time())
        self._push_event(EventEntry(kind="text", key=key, content=txt, is_tool=False))
        return key

    def now_str(self):
        current_datetime = datetime.datetime.now()
        formatted_datetime = current_datetime.strftime("%H:%M:%S")
        return "`"+formatted_datetime+"`"

    def append_thinking(self, thinking: str):
        txt = _truncate(thinking or "", self.config.max_len_thinking)
        if not txt:
            return
        self._push_event(EventEntry(kind="thinking", key=str(time.time()), content=f"🧠 {txt}", is_tool=False))

    def upsert_tool_start(self, tool_name: str, tool_call_id: str, tool_input: Any):
        self.total_tool_count += 1

        brief = _tool_brief(tool_name, tool_input)
        # 参数尽量粗略：仅 brief
        self.tools[tool_call_id] = ToolEntry(tool_call_id=tool_call_id, tool_name=tool_name, brief=brief, status="running")

        content = f"⏳ `{tool_name}` ({self.now_str()+" "+_short_id(tool_call_id)})\n> {brief}"
        self._upsert_event_by_key("tool", tool_call_id, content, is_tool=True, is_tool_error=False)

    def upsert_tool_result(self, tool_name: str, tool_call_id: str, content: str, is_error: bool, elapsed_ms: Optional[int]):
        if is_error:
            self.total_tool_fail_count += 1

        preview = _truncate(str(content or ""), self.config.max_len_tool_result_preview)
        elapsed_text = f" · {_format_duration_ms(elapsed_ms)}" if elapsed_ms is not None else ""
        icon = "❌" if is_error else "✅"

        brief = self.tools.get(tool_call_id).brief if tool_call_id in self.tools else ""
        header = f"{icon} `{tool_name}` ({self.now_str()+" "+_short_id(tool_call_id)}){elapsed_text}"
        body = f"```\n{preview}\n```" if preview else ""
        final = "\n".join([p for p in [header, (f"> {brief}" if brief else ""), body] if p])

        self.tools[tool_call_id] = ToolEntry(
            tool_call_id=tool_call_id,
            tool_name=tool_name,
            brief=brief,
            status="error" if is_error else "success",
            elapsed_ms=elapsed_ms,
            is_error=is_error,
            result_preview=preview,
        )

        self._upsert_event_by_key("tool", tool_call_id, final, is_tool=True, is_tool_error=is_error)

    def pop_event(self, *, kind: str, key: str) -> Optional[EventEntry]:
        """Remove one event by kind+key; returns removed event if found."""
        for i in range(len(self.events) - 1, -1, -1):
            e = self.events[i]
            if e.kind == kind and e.key == key:
                return self.events.pop(i)
        return None

    def pop_last_text_event(self, *, key: str) -> Optional[EventEntry]:
        """Remove the specific last text event that was appended.

        We remove by key rather than position to avoid accidentally deleting
        tool events that happened after the text.
        """
        return self.pop_event(kind="text", key=key)

    def set_metrics(self, *, total_tokens: Optional[int], duration_ms: Optional[int]):
        self.total_tokens = total_tokens
        self.duration_ms = duration_ms
