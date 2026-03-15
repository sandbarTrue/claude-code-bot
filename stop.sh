#!/bin/bash

################################################################################
# Lark-Code-Bot 停止脚本
#
# 功能：优雅地停止 lark-code-bot 服务
#
# 用法：./stop.sh
################################################################################

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

PID_FILE="$PROJECT_DIR/logs/lark-code-bot.pid"

echo "🛑 停止 lark-code-bot..."

# 从 PID 文件读取
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
        echo "  终止进程: $PID"
        kill -TERM "$PID" 2>/dev/null || true

        # 等待进程结束
        for i in {1..10}; do
            if ! kill -0 "$PID" 2>/dev/null; then
                break
            fi
            echo -n "."
            sleep 1
        done
        echo ""

        # 如果还在运行，强制杀死
        if kill -0 "$PID" 2>/dev/null; then
            echo "  进程未响应，强制终止..."
            kill -9 "$PID" 2>/dev/null || true
        fi
    fi
    rm -f "$PID_FILE"
fi

# 确保所有相关进程都已终止
PIDS=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | awk '{print $2}')

if [ -n "$PIDS" ]; then
    echo "  清理残留进程..."
    for PID in $PIDS; do
        kill -TERM "$PID" 2>/dev/null || true
    done
    sleep 2

    # 强制清理
    REMAINING=$(ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep | awk '{print $2}')
    if [ -n "$REMAINING" ]; then
        for PID in $REMAINING; do
            kill -9 "$PID" 2>/dev/null || true
        done
    fi
fi

# 最终检查
if pgrep -f "python.*main\.py" > /dev/null || pgrep -f "python.*run\.py" > /dev/null; then
    echo "❌ 仍有进程在运行"
    ps aux | grep -E "python.*main\.py|python.*run\.py" | grep -v grep
    exit 1
else
    echo "✅ 服务已停止"
fi
