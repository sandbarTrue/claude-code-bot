# 仓库重构拆解计划（自底向上）

> 你确认：**内存态状态管理是刻意设计**，无需覆盖“重启丢失”问题。本计划聚焦：**逻辑不一致 / 代码不整洁 / 设计混乱 / 重复代码**，并按“自底向上”（基础设施→抽象→业务）给出 **优先级** 与 **重构依赖顺序**。

## 状态标注规则

- **[P0][NOW]**：建议第一批做（高收益、低风险、能解锁后续）
- **[P1][NEXT]**：依赖 P0 完成后做
- **[P2][LATER]**：可延后（优化/收敛/体验类）

任务命名格式：`[P?][STATUS] <模块>: <目标>`，并附「依赖」与「验收」。

---

## 1. 基础层（最底层）：类型/契约/工具函数一致性

### 1.1 [P0][NOW] Lark 资源下载契约统一（async/enum/调用点）

**问题证据**
- `app/client/lark_http_api.py`: `download_resource` 为 `async def`
- `app/biz/lark_message_parsers/file_parser.py`: 未 `await download_resource(...)`
- `app/models/lark_models.py`: `ResourceType` 定义为 `file/image`，但调用处使用 `ResourceType.FILE`

**重构目标**
- 统一资源下载 API 形态（async）与 ResourceType 枚举使用规范（大小写/成员名一致）。

**依赖**：无

**建议改动点**
- `app/models/lark_models.py`
- `app/client/lark_http_api.py`
- `app/biz/lark_message_parsers/file_parser.py`
- `app/biz/lark_message_parsers/image_parser.py`

**验收**
- 文件/图片消息解析器对资源下载的调用风格一致
- 静态检查：全仓 `download_resource(` 调用点全部 await；`ResourceType.` 使用无不存在成员

---

### 1.2 [P0][NOW] Bot 信息获取与文本清洗的职责下沉/缓存（减少解析器耦合 IO）

**问题证据**
- `app/biz/lark_message_parsers/base_parser.py` 在 `is_at_bot`、`_cleaned_text` 内部频繁调用 `get_bot_info()`
- `get_bot_info()` 在 `app/client/lark_http_api.py` 走外部 API 请求

**重构目标**
- 解析器保持“纯解析/纯格式化”，将 bot_info 查询抽到更上层（MessageService）并注入；或提供缓存层。

**依赖**：1.1

**建议改动点**
- `app/biz/lark_message_parsers/base_parser.py`
- `app/client/lark_http_api.py`（加缓存或拆出 bot_info client）
- `app/services/message_service.py`（注入 bot identity/context）

**验收**
- 解析器不直接触发外部 http 请求（或至少 bot_info 有缓存策略）

---

## 2. 抽象层：Agent 框架与边界（减少双轨/重复状态/重复协议）

### 2.1 [P0][NOW] 新旧 Client 边界收敛：业务层只依赖 AgentClient

**问题证据**
- 新抽象：`app/client/agent_client/*` + `agent_client_facade.py`
- 旧层仍在：`app/client/claude_client.py`

**重构目标**
- 业务层（MessageService / Sessions / Hooks）只通过 `AgentClient` 交互
- `claude_client.py` 逐步降级为兼容层或退役

**依赖**：建议先做 1.1 再大范围改引用

**步骤**
1. 盘点哪些模块仍 `import claude_client`
2. 逐个替换为 `agent_client_facade.agent_client`
3. 将旧层仍需能力下沉到 adapter/service

**验收**
- 业务层不再依赖 `claude_client.py` 的类型/返回结构

---

### 2.2 [P0][NOW] Stop hook / session 映射：单一数据源

**问题证据**
- 新：`SessionRegistry`（adapter 用）
- 旧：`ClaudeClient._session_to_user`（旧 handler 用）

**重构目标**
- 保留一个 registry（建议 `SessionRegistry`）
- stop/memory_extraction 回调只查该 registry

**依赖**：2.1

**验收**
- 全仓只存在一套 session_id → (chat_id,user_id,cwd) 映射维护逻辑

---

## 3. 业务层：飞书交互式卡片（模板收敛、动作一致性）

### 3.1 [P0][NOW] 工具审批卡 payload schema 修复：禁止把 UI element 当业务字段回传

**问题证据**
- `hooks_service.send_tool_confirmation_card`：`tool_input` 变量被覆盖为 UI element dict，回调 `value.tool_input` 不再是真实 tool input

**重构目标**
- callback `value` 仅携带业务字段（如 `tool_call_id/tool_name/input_params摘要/decision`）
- UI 展示与业务 payload 分离

**依赖**：与 hooks 输入 schema 收敛强相关

**验收**
- 点击批准/拒绝后，回调可稳定拿到正确且最小的业务字段

---

### 3.2 [P0][NOW] 卡片模板集中化（CardBuilder 层）

**问题证据**
- `message_service.py`、`hooks_service.py`、`sessions_service.py` 多处手写 dict literal

**重构目标**
- 建立 `app/ui/cards/` 统一 builder（逐步替换，不要求一次性全量迁移）。

**验收**
- 新增卡片不再手写大段 dict
- header/config 等公共字段统一

---

## 4. 推荐推进节奏

1) **Phase A（打地基）**：1.1 → 2.1 → 2.2 → 3.1
2) **Phase B（卡片一致性）**：3.2 →（后续再做 action 体系收敛/表单校验等）

---

## 附：证据文件

- 飞书入口：`app/handler/lark_ws_handler.py`
- 消息处理：`app/services/message_service.py`
- HITL：`app/services/hooks_service.py`
- 飞书 API：`app/client/lark_http_api.py`
- Agent 抽象：`app/client/agent_client/*`
- Agent adapter：`app/client/agent_client/adapters/claude_code/client.py`
- legacy client：`app/client/claude_client.py`
