#!/bin/bash

################################################################################
# Lark-Code-Bot 快速重启脚本（简化版）
#
# 用法：./restart-quick.sh
################################################################################

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "🔄 重启 lark-code-bot..."

# 终止现有进程
echo "📛 终止现有进程..."
pkill -f "python.*main\.py" 2>/dev/null || true
pkill -f "python.*run\.py" 2>/dev/null || true
sleep 2

# 验证进程已终止
if pgrep -f "python.*main\.py" > /dev/null || pgrep -f "python.*run\.py" > /dev/null; then
    echo "⚠️  进程未完全终止，强制杀死..."
    pkill -9 -f "python.*main\.py" 2>/dev/null || true
    pkill -9 -f "python.*run\.py" 2>/dev/null || true
    sleep 1
fi

echo "✅ 进程已终止"

# 启动服务
echo "🚀 启动服务..."
MODEL=$(grep "^CLAUDE_AGENT_MODEL=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "default")
[ -n "$MODEL" ] && echo "🤖 使用模型: ${MODEL^^}"

exec uv run python main.py
