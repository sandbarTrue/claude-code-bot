# Changelog

所有重要的变更都会记录在这个文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

### 新增
- **Claude 模型选择功能**
  - 支持 opus/sonnet/haiku 三种 Claude 模型切换
  - 新增 `/model` 命令：通过交互式卡片选择全局使用的模型
  - 支持 `@model:` 前缀：在消息中临时指定使用的模型（如 `@model:opus 你的问题`）
  - 配置项：`CLAUDE_DEFAULT_MODEL` 设置默认模型
  - 实现者：liuan.1205@bytedance.com

- **服务管理脚本**
  - 新增 restart.sh：重启服务（拉取最新代码并重启）
  - 新增 restart-quick.sh：快速重启（不拉取代码）
  - 新增 restart-daemon.sh：后台守护模式重启
  - 新增 stop.sh：停止服务
  - 新增 status.sh：查看服务状态
  - 实现者：liuan.1205@bytedance.com

- **硬撤回当前未提交 Git 变更命令**
  - 新增 `/rewind`：展示当前会话工作目录的未提交变更，并在二次确认后执行硬撤回（包含 staged/unstaged/untracked）
  - 实现者：shihu@bytedance.com

### 变更
- **执行过程交互体验调整**
  - 执行结束时，@mention 不再出现在“本轮汇总”中，而是作为独立元素插入到最后一条事件之前
  - 实现者：shihu@bytedance.com

### 优化
- **交互卡片显示优化**
  - /model 命令卡片支持宽屏模式，提升显示效果
  - 实现者：liuan.1205@bytedance.com

- **异步任务异常处理**
  - fire-and-forget 异步任务添加异常回调，防止 "Task exception was never retrieved" 警告
  - 实现者：liuan.1205@bytedance.com

### 修复
- **工具参数长度调整**
  - 调整工具参数长度限制，降低超长参数导致的失败概率
  - 实现者：shihu@bytedance.com

- **群聊 no-permission 提示触发条件修复**
  - 仅在群聊中被 @mention 时才展示 no-permission 提示
  - 实现者：shihu@bytedance.com

- **@mention 识别问题修复**
  - 修复部分场景下未正确识别 @ 的问题
  - 实现者：shihu@bytedance.com

- **工具权限规则处理修复（Feishu MCP）**
  - 修复工具权限规则在 `tool_handlers/base.py` 中的处理逻辑
  - 实现者：chenjiaxin.259@bytedance.com

- **启动异常修复**
  - 修复 `ResourceType` 未导入导致的启动阶段 NameError
  - 实现者：shihu@bytedance.com

## [0.4.0] - 2026-01-25

### 新增
- **会话上下文导出命令**
  - 新增 `/export`：支持导出当前 Claude 会话上下文
  - 实现者： wangzixin.wayzinx@bytedance.com

## [0.3.0] - 2026-01-18

### 变更
- **记忆管理命令调整**
  - `/memory` 更名为 `/notes`
  - 支持 `/notes`、`/notes list`、`/notes delete <memory_id>` 管理记忆

### 新增
- **Claude 内置 Slash 命令执行**
  - 新增 `/slash`：以交互卡片方式选择并执行 Claude SDK 内置 slash commands
  - `/help` 会展示 Claude 内置命令列表（自动探测并缓存）

- **MCP 配置查看命令**
  - 新增 `/mcp`：查看当前会话加载的 MCP servers 配置

- **硬撤回未提交变更**
  - 新增 `/rewind`：展示未提交 Git 变更并二次确认后执行硬撤回

### 优化
- **群聊命令体验**
  - 群聊中以 `/` 开头的命令消息默认处理（无需 @）

- **执行结束提示**
  - 增加 token 消耗与耗时展示

- **工具拒绝理由输入**
  - 工具确认卡片的拒绝理由输入框支持多行

- **日志可读性**
  - 交互卡片日志输出保留中文（`ensure_ascii=False`）

### 修复
- 修复 `/mcp` 的空配置示例 JSON 格式
- 修复 Claude 客户端对 content blocks/未知块的兼容处理

## [0.2.0] - 2026-01-11

### 新增
- **【实验性】记忆管理功能**
  - 支持记忆的持久化存储
  - 可记录 Claude 的命令和操作历史
  - 默认开关关闭（`MEMORY_CONFIG__ENABLED=false`）
  - 通过 `/memory` 命令管理记忆
  - 注意：此功能为实验性质，目前仅实现基础存储功能
  - 实现者: shihu@bytedance.com
  - 状态: 🧪 实验中 - 功能尚不稳定，Prompt 控制需要持续优化

- **MCP 配置自动加载功能**
  - 支持从项目目录自动加载 CLAUDE.md 配置
  - 多级目录查找机制（当前目录 → 子目录 → 父目录）
  - 自动注入 MCP 服务器配置
  - 实现者: wangzixin.wayzinx@bytedance.com

- **会话列表分页功能**
  - 支持大量会话的分页展示和管理
  - 优化会话卡片交互体验
  - 实现者: fufangjian@bytedance.com

- **系统重启命令**
  - 新增 `/restart` 系统命令
  - 支持服务热更新
  - 启动脚本分离优化（main.py → run.py）
  - 实现者: shihu@bytedance.com

- **工具处理器架构重构**
  - 使用工厂模式创建工具处理器
  - 模块化权限处理器（Bash、Edit、Write、AskUserQuestion、ExitPlan）
  - 提高代码可扩展性和维护性
  - Claude 客户端代码简化（-115 行）
  - 实现者: shihu@bytedance.com

- **自动化测试工作流引擎**
  - 新增完整的工作流引擎系统
  - 支持创建分支、拉取代码、编写代码、运行测试、提交代码等步骤
  - 新增 `/autotest` 自动化测试命令
  - 新增端到端测试用例框架
  - 实现者: wangzixin.wayzinx@bytedance.com

- **工具输出过滤功能**
  - 支持简化模式（simplified）：只保留状态信息
  - 支持静默模式（silent）：完全隐藏工具输出
  - 通过环境变量 `TOOL_OUTPUT_FILTER_CONFIG__ENABLED` 控制
  - 新增工具输出过滤单元测试
  - 实现者: shihu@bytedance.com

- **Allowed Tools 白名单功能**
  - 支持配置允许使用的工具白名单
  - 增强工具权限控制
  - 实现者: wangzixin.wayzinx@bytedance.com

- **Mock 用户消息功能**
  - 新增 mock 用户发送消息能力
  - 用于模型自测闭环
  - 实现者: shihu@bytedance.com

- **告警 OpenAPI 端到端测试**
  - 新增告警相关的 OpenAPI 端到端测试用例
  - 实现者: wangzixin.wayzinx@bytedance.com

### 变更
- **文档优化**
  - 优化 CLAUDE.md 文档结构和内容
  - 清理过时文档
  - 实现者: shihu@bytedance.com

- **工作流步骤优化**
  - 修复 read_input_step.py 文档读取和分析功能
  - 实现者: wangzixin.wayzinx@bytedance.com

### 优化
- **工具处理器模块化**
  - 工具处理逻辑高内聚低耦合
  - 权限处理器抽象
  - 工厂模式应用
  - 实现者: shihu@bytedance.com

- **启动脚本分离**
  - main.py 简化（-107 行）
  - run.py 独立（+103 行）
  - 实现者: shihu@bytedance.com

- **代码库清理**
  - 删除临时测试文件（-973 行）
  - 清理误提交的 .ai 目录
  - 更新 .gitignore
  - 实现者: shihu@bytedance.com

### 修复
- **Claude 客户端签名缺失问题**
  - 修复 Missing required field in assistant message: 'signature' 错误
  - 实现者: wangzixin.wayzinx@bytedance.com

- **未知块类型处理**
  - 修复 Claude 客户端处理未知块类型的问题
  - 增强容错能力
  - 实现者: shihu@bytedance.com

- **Markdown 格式消息发送 Bug**
  - 修正 markdown 格式消息发送的格式问题
  - 实现者: shihu@bytedance.com

- **UserAsk 功能修复**
  - 修复用户提问功能的多个问题
  - 优化 Hooks 服务
  - 实现者: shihu@bytedance.com

- **工具权限管理修复**
  - 修复工具权限处理逻辑
  - 优化权限处理器
  - 实现者: shihu@bytedance.com

- **信号处理修复**
  - 修复 Ctrl+C 无法退出进程的问题
  - 优化信号处理机制
  - 实现者: guozhen@bytedance.com, shihu@bytedance.com

### 实现者
- **shihu@bytedance.com** - 核心架构重构、工具处理器优化、系统管理
- **wangzixin.wayzinx@bytedance.com** - MCP 配置加载、自动化测试工作流、测试用例开发
- **fufangjian@bytedance.com** - 会话管理增强
- **guozhen@bytedance.com** - 信号处理修复

### 统计数据
- **总提交数**: 87 个
- **非合并提交**: 69 个
- **新增文件**: 40+ 个（含记忆管理功能 10 个文件）
- **代码变更**: +3500+ 行，-1500+ 行
- **参与开发**: 4 人

---

## [0.2.0] - 2026-01-11

### 新增
- **MCP 配置自动加载功能**
  - 支持从项目目录自动加载 CLAUDE.md 配置
  - 多级目录查找机制（当前目录 → 子目录 → 父目录）
  - 自动注入 MCP 服务器配置
  - 实现者: wangzixin.wayzinx@bytedance.com

- **会话列表分页功能**
  - 支持大量会话的分页展示和管理
  - 优化会话卡片交互体验
  - 实现者: fufangjian@bytedance.com

- **系统重启命令**
  - 新增 `/restart` 系统命令
  - 支持服务热更新
  - 启动脚本分离优化（main.py → run.py）
  - 实现者: shihu@bytedance.com

- **工具处理器架构重构**
  - 使用工厂模式创建工具处理器
  - 模块化权限处理器（Bash、Edit、Write、AskUserQuestion、ExitPlan）
  - 提高代码可扩展性和维护性
  - Claude 客户端代码简化（-115 行）
  - 实现者: shihu@bytedance.com

- **自动化测试工作流引擎**
  - 新增完整的工作流引擎系统
  - 支持创建分支、拉取代码、编写代码、运行测试、提交代码等步骤
  - 新增 `/autotest` 自动化测试命令
  - 新增端到端测试用例框架
  - 实现者: wangzixin.wayzinx@bytedance.com

- **工具输出过滤功能**
  - 支持简化模式（simplified）：只保留状态信息
  - 支持静默模式（silent）：完全隐藏工具输出
  - 通过环境变量 `TOOL_OUTPUT_FILTER_CONFIG__ENABLED` 控制
  - 新增工具输出过滤单元测试
  - 实现者: shihu@bytedance.com

- **Allowed Tools 白名单功能**
  - 支持配置允许使用的工具白名单
  - 增强工具权限控制
  - 实现者: wangzixin.wayzinx@bytedance.com

- **Mock 用户消息功能**
  - 新增 mock 用户发送消息能力
  - 用于模型自测闭环
  - 实现者: shihu@bytedance.com

- **告警 OpenAPI 端到端测试**
  - 新增告警相关的 OpenAPI 端到端测试用例
  - 实现者: wangzixin.wayzinx@bytedance.com

### 变更
- **文档优化**
  - 优化 CLAUDE.md 文档结构和内容
  - 清理过时文档
  - 实现者: shihu@bytedance.com

- **工作流步骤优化**
  - 修复 read_input_step.py 文档读取和分析功能
  - 实现者: wangzixin.wayzinx@bytedance.com

### 优化
- **工具处理器模块化**
  - 工具处理逻辑高内聚低耦合
  - 权限处理器抽象
  - 工厂模式应用
  - 实现者: shihu@bytedance.com

- **启动脚本分离**
  - main.py 简化（-107 行）
  - run.py 独立（+103 行）
  - 实现者: shihu@bytedance.com

- **代码库清理**
  - 删除临时测试文件（-973 行）
  - 清理误提交的 .ai 目录
  - 更新 .gitignore
  - 实现者: shihu@bytedance.com

### 修复
- **Claude 客户端签名缺失问题**
  - 修复 Missing required field in assistant message: 'signature' 错误
  - 实现者: wangzixin.wayzinx@bytedance.com

- **未知块类型处理**
  - 修复 Claude 客户端处理未知块类型的问题
  - 增强容错能力
  - 实现者: shihu@bytedance.com

- **Markdown 格式消息发送 Bug**
  - 修正 markdown 格式消息发送的格式问题
  - 实现者: shihu@bytedance.com

- **UserAsk 功能修复**
  - 修复用户提问功能的多个问题
  - 优化 Hooks 服务
  - 实现者: shihu@bytedance.com

- **工具权限管理修复**
  - 修复工具权限处理逻辑
  - 优化权限处理器
  - 实现者: shihu@bytedance.com

- **信号处理修复**
  - 修复 Ctrl+C 无法退出进程的问题
  - 优化信号处理机制
  - 实现者: guozhen@bytedance.com, shihu@bytedance.com

### 实现者
- **shihu@bytedance.com** - 核心架构重构、工具处理器优化、系统管理
- **wangzixin.wayzinx@bytedance.com** - MCP 配置加载、自动化测试工作流、测试用例开发
- **fufangjian@bytedance.com** - 会话管理增强
- **guozhen@bytedance.com** - 信号处理修复

### 统计数据
- **总提交数**: 86 个
- **非合并提交**: 68 个
- **新增文件**: 30+ 个
- **代码变更**: +2000+ 行，-1500+ 行
- **参与开发**: 4 人

---

## [0.1.0] - 2025-12-31

### 新增
- 初始版本发布
- 飞书（Lark）与 Claude Code Agent 集成
- 实时消息处理功能
- WebSocket 连接支持
- 多文档类型支持（50+种格式）
- 智能文档检测与处理
- 用户白名单验证与安全控制
- 异步高性能架构
- 工具执行确认机制
- 基础错误处理和日志记录

### 技术栈
- Python 3.11+
- FastAPI 框架
- WebSocket 实时通信
- 异步编程支持
- 飞书开放平台 API 集成

---

## 更新说明

### 版本命名规则
- 主版本号（Major）：不兼容的 API 修改
- 次版本号（Minor）：向下兼容的功能性新增
- 修订号（Patch）：向下兼容的问题修正

### 标签说明
- **新增（Added）**：新增加的功能
- **变更（Changed）**：功能发生变更
- **废弃（Deprecated）**：即将删除的功能
- **删除（Removed）**：已经删除的功能
- **修复（Fixed）**：漏洞修复
- **安全（Security）**：安全相关改动
- **优化（Optimized）**：性能或体验优化

---

**注意**：本项目处于活跃开发阶段，功能会不断更新和完善。建议定期查看此文件了解最新变化。
