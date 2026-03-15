#!/bin/bash

################################################################################
# Lark-Code-Bot 重启脚本
#
# 功能：
#   1. 终止当前运行的 lark-code-bot 进程
#   2. 通过 uv 重新启动服务
#
# 使用方法：
#   chmod +x restart.sh
#   ./restart.sh
#
# 注意：
#   - 需要在项目根目录执行
#   - 需要 uv 工具已安装
################################################################################

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目根目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}  Lark-Code-Bot 重启脚本${NC}"
echo -e "${BLUE}================================${NC}"
echo ""

################################################################################
# 1. 查找并终止现有进程
################################################################################

echo -e "${YELLOW}[1/3] 查找现有进程...${NC}"

# 查找所有相关进程（main.py 和 run.py）
PIDS=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | awk '{print $2}')

if [ -z "$PIDS" ]; then
    echo -e "${GREEN}✓ 未找到运行中的进程${NC}"
else
    echo -e "${YELLOW}找到以下进程:${NC}"
    ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | awk '{printf "  PID: %s, CMD: %s\n", $2, substr($0, index($0,$11))}'

    echo ""
    echo -e "${YELLOW}终止进程...${NC}"

    # 首先尝试优雅终止 (SIGTERM)
    for PID in $PIDS; do
        if kill -0 "$PID" 2>/dev/null; then
            echo -e "  发送 SIGTERM 到进程 ${BLUE}$PID${NC}"
            kill -TERM "$PID" 2>/dev/null || true
        fi
    done

    # 等待进程结束（最多等待 10 秒）
    echo -e "  等待进程优雅退出..."
    for i in {1..10}; do
        REMAINING=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | wc -l)
        if [ "$REMAINING" -eq 0 ]; then
            break
        fi
        echo -n "."
        sleep 1
    done
    echo ""

    # 检查是否还有残留进程
    REMAINING_PIDS=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | awk '{print $2}')

    if [ -n "$REMAINING_PIDS" ]; then
        echo -e "${YELLOW}  部分进程未响应，强制终止 (SIGKILL)...${NC}"
        for PID in $REMAINING_PIDS; do
            if kill -0 "$PID" 2>/dev/null; then
                echo -e "  发送 SIGKILL 到进程 ${BLUE}$PID${NC}"
                kill -9 "$PID" 2>/dev/null || true
            fi
        done
        sleep 1
    fi

    # 最终验证
    FINAL_CHECK=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | wc -l)
    if [ "$FINAL_CHECK" -eq 0 ]; then
        echo -e "${GREEN}✓ 所有进程已终止${NC}"
    else
        echo -e "${RED}✗ 警告：仍有进程未能终止${NC}"
        ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep
        echo ""
        read -p "是否继续启动新进程？ (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            echo -e "${RED}重启已取消${NC}"
            exit 1
        fi
    fi
fi

echo ""

################################################################################
# 2. 检查环境
################################################################################

echo -e "${YELLOW}[2/3] 检查环境...${NC}"

# 检查 uv 是否安装
if ! command -v uv &> /dev/null; then
    echo -e "${RED}✗ 错误：未找到 uv 工具${NC}"
    echo -e "${YELLOW}请先安装 uv:${NC}"
    echo -e "  curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

UV_VERSION=$(uv --version 2>/dev/null || echo "未知")
echo -e "  ${GREEN}✓ uv 已安装: ${UV_VERSION}${NC}"

# 检查 .env 文件
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}  ⚠ 警告：未找到 .env 文件${NC}"
    if [ -f ".env.example" ]; then
        echo -e "${YELLOW}  建议：cp .env.example .env${NC}"
    fi
fi

# 检查 main.py
if [ ! -f "main.py" ]; then
    echo -e "${RED}✗ 错误：未找到 main.py${NC}"
    exit 1
fi

echo -e "  ${GREEN}✓ 项目文件完整${NC}"

echo ""

################################################################################
# 3. 启动服务
################################################################################

echo -e "${YELLOW}[3/3] 启动服务...${NC}"
echo -e "${BLUE}命令: uv run python main.py${NC}"
echo ""

# 显示当前配置（从 .env 读取部分关键信息）
if [ -f ".env" ]; then
    echo -e "${YELLOW}当前配置:${NC}"

    # 读取模型配置
    MODEL=$(grep "^CLAUDE_AGENT_MODEL=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "默认")
    if [ -n "$MODEL" ] && [ "$MODEL" != "" ]; then
        echo -e "  模型: ${GREEN}${MODEL^^}${NC}"
    else
        echo -e "  模型: ${GREEN}默认 (Sonnet)${NC}"
    fi

    # 读取工作目录
    CWD=$(grep "^CLAUDE_AGENT_CWD=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "未配置")
    echo -e "  工作目录: ${BLUE}$CWD${NC}"

    echo ""
fi

echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  服务启动中...${NC}"
echo -e "${GREEN}  使用 Ctrl+C 停止服务${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# 启动服务
exec uv run python main.py
