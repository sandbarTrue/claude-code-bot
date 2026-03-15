#!/bin/bash

################################################################################
# Lark-Code-Bot 状态检查脚本
#
# 功能：检查服务运行状态和配置信息
#
# 用法：./status.sh
################################################################################

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

PID_FILE="$PROJECT_DIR/logs/lark-code-bot.pid"
LOG_FILE="$PROJECT_DIR/logs/lark-code-bot.log"

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}  Lark-Code-Bot 状态检查${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

################################################################################
# 1. 进程状态
################################################################################

echo -e "${BLUE}📊 进程状态:${NC}"

PIDS=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | awk '{print $2}')

if [ -z "$PIDS" ]; then
    echo -e "  ${RED}✗ 服务未运行${NC}"
    RUNNING=false
else
    echo -e "  ${GREEN}✓ 服务运行中${NC}"
    RUNNING=true

    # 显示进程信息
    echo ""
    echo -e "${YELLOW}运行中的进程:${NC}"
    ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | while read line; do
        PID=$(echo "$line" | awk '{print $2}')
        CPU=$(echo "$line" | awk '{print $3}')
        MEM=$(echo "$line" | awk '{print $4}')
        TIME=$(echo "$line" | awk '{print $10}')
        CMD=$(echo "$line" | awk '{for(i=11;i<=NF;i++) printf $i" "}')

        echo -e "  ${CYAN}PID:${NC} $PID"
        echo -e "  ${CYAN}CPU:${NC} ${CPU}%"
        echo -e "  ${CYAN}MEM:${NC} ${MEM}%"
        echo -e "  ${CYAN}TIME:${NC} $TIME"
        echo -e "  ${CYAN}CMD:${NC} $CMD"
        echo ""
    done

    # PID 文件信息
    if [ -f "$PID_FILE" ]; then
        SAVED_PID=$(cat "$PID_FILE")
        echo -e "  ${CYAN}PID 文件:${NC} $PID_FILE"
        echo -e "  ${CYAN}保存的 PID:${NC} $SAVED_PID"

        if echo "$PIDS" | grep -q "^$SAVED_PID$"; then
            echo -e "  ${GREEN}✓ PID 文件有效${NC}"
        else
            echo -e "  ${YELLOW}⚠ PID 文件与实际进程不匹配${NC}"
        fi
        echo ""
    fi
fi

echo ""

################################################################################
# 2. 配置信息
################################################################################

echo -e "${BLUE}⚙️  配置信息:${NC}"

if [ -f ".env" ]; then
    # 模型配置
    MODEL=$(grep "^CLAUDE_AGENT_MODEL=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' | tr -d "'" || echo "")
    if [ -n "$MODEL" ]; then
        echo -e "  ${CYAN}模型:${NC} ${GREEN}${MODEL^^}${NC}"
    else
        echo -e "  ${CYAN}模型:${NC} ${YELLOW}DEFAULT (Sonnet)${NC}"
    fi

    # 工作目录
    CWD=$(grep "^CLAUDE_AGENT_CWD=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "未配置")
    echo -e "  ${CYAN}工作目录:${NC} $CWD"

    # Agent Engine
    ENGINE=$(grep "^AGENT_ENGINE=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "claude_code")
    echo -e "  ${CYAN}Agent 引擎:${NC} $ENGINE"

    # 权限模式
    PERMISSION=$(grep "^CLAUDE_AGENT_PERMISSION_MODE=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "plan")
    echo -e "  ${CYAN}权限模式:${NC} $PERMISSION"

    # 用户白名单
    USERS=$(grep "^ALLOWED_USERS=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "未配置")
    USER_COUNT=$(echo "$USERS" | tr ',' '\n' | wc -l)
    echo -e "  ${CYAN}白名单用户:${NC} $USER_COUNT 个"
else
    echo -e "  ${RED}✗ 未找到 .env 文件${NC}"
fi

echo ""

################################################################################
# 3. 日志信息
################################################################################

echo -e "${BLUE}📝 日志信息:${NC}"

if [ -f "$LOG_FILE" ]; then
    FILE_SIZE=$(du -h "$LOG_FILE" | cut -f1)
    LINE_COUNT=$(wc -l < "$LOG_FILE")
    MODIFIED=$(stat -c %y "$LOG_FILE" 2>/dev/null || stat -f "%Sm" "$LOG_FILE" 2>/dev/null)

    echo -e "  ${CYAN}日志文件:${NC} $LOG_FILE"
    echo -e "  ${CYAN}文件大小:${NC} $FILE_SIZE"
    echo -e "  ${CYAN}行数:${NC} $LINE_COUNT"
    echo -e "  ${CYAN}最后修改:${NC} $MODIFIED"

    echo ""
    echo -e "${YELLOW}最近 10 行日志:${NC}"
    echo -e "${CYAN}─────────────────────────────────────────────────${NC}"
    tail -n 10 "$LOG_FILE" 2>/dev/null || echo "  无法读取日志"
    echo -e "${CYAN}─────────────────────────────────────────────────${NC}"
else
    echo -e "  ${YELLOW}⚠ 未找到日志文件${NC}"
    echo -e "  ${CYAN}日志路径:${NC} $LOG_FILE"
fi

echo ""

################################################################################
# 4. 环境检查
################################################################################

echo -e "${BLUE}🔧 环境检查:${NC}"

# UV
if command -v uv &> /dev/null; then
    UV_VERSION=$(uv --version 2>/dev/null || echo "未知")
    echo -e "  ${GREEN}✓ uv:${NC} $UV_VERSION"
else
    echo -e "  ${RED}✗ uv 未安装${NC}"
fi

# Python
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>/dev/null | cut -d' ' -f2)
    echo -e "  ${GREEN}✓ Python:${NC} $PYTHON_VERSION"
else
    echo -e "  ${RED}✗ Python 未找到${NC}"
fi

# 虚拟环境
if [ -d ".venv" ]; then
    echo -e "  ${GREEN}✓ 虚拟环境:${NC} .venv/"
else
    echo -e "  ${YELLOW}⚠ 虚拟环境未找到${NC}"
fi

echo ""

################################################################################
# 5. 操作提示
################################################################################

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${YELLOW}常用操作:${NC}"

if [ "$RUNNING" = true ]; then
    echo -e "  ${CYAN}查看日志:${NC} tail -f $LOG_FILE"
    echo -e "  ${CYAN}停止服务:${NC} ./stop.sh"
    echo -e "  ${CYAN}重启服务:${NC} ./restart.sh"
else
    echo -e "  ${CYAN}启动服务:${NC} uv run python main.py"
    echo -e "  ${CYAN}后台启动:${NC} ./restart-daemon.sh"
fi

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
