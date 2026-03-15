#!/bin/bash

################################################################################
# Lark-Code-Bot 后台重启脚本
#
# 功能：
#   - 终止现有进程
#   - 在后台启动服务
#   - 输出重定向到日志文件
#
# 用法：./restart-daemon.sh
################################################################################

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# 日志文件
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/lark-code-bot.log"
PID_FILE="$LOG_DIR/lark-code-bot.pid"

echo "🔄 重启 lark-code-bot (后台模式)..."

################################################################################
# 1. 终止现有进程
################################################################################

echo "📛 终止现有进程..."

# 先尝试从 PID 文件终止
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "  从 PID 文件终止进程: $OLD_PID"
        kill -TERM "$OLD_PID" 2>/dev/null || true
        sleep 2

        # 如果还在运行，强制杀死
        if kill -0 "$OLD_PID" 2>/dev/null; then
            kill -9 "$OLD_PID" 2>/dev/null || true
        fi
    fi
    rm -f "$PID_FILE"
fi

# 确保所有相关进程都已终止
pkill -f "python.*main\.py" 2>/dev/null || true
pkill -f "python.*run\.py" 2>/dev/null || true
sleep 1

# 强制杀死残留进程
if pgrep -f "python.*main\.py" > /dev/null || pgrep -f "python.*run\.py" > /dev/null; then
    echo "  强制终止残留进程..."
    pkill -9 -f "python.*main\.py" 2>/dev/null || true
    pkill -9 -f "python.*run\.py" 2>/dev/null || true
    sleep 1
fi

echo "✅ 进程已终止"

################################################################################
# 2. 启动服务
################################################################################

echo "🚀 启动服务 (后台)..."

# 显示配置
MODEL=$(grep "^CLAUDE_AGENT_MODEL=" .env 2>/dev/null | cut -d'=' -f2 | tr -d '"' || echo "default")
if [ -n "$MODEL" ] && [ "$MODEL" != "" ]; then
    echo "🤖 使用模型: ${MODEL^^}"
else
    echo "🤖 使用模型: DEFAULT (Sonnet)"
fi

echo "📝 日志文件: $LOG_FILE"

# 后台启动服务
nohup uv run python main.py > "$LOG_FILE" 2>&1 &
NEW_PID=$!

# 保存 PID
echo "$NEW_PID" > "$PID_FILE"

# 等待一下确保进程启动
sleep 2

# 验证进程是否运行
if kill -0 "$NEW_PID" 2>/dev/null; then
    echo "✅ 服务已启动"
    echo "   PID: $NEW_PID"
    echo "   查看日志: tail -f $LOG_FILE"
    echo "   停止服务: kill $NEW_PID"
else
    echo "❌ 服务启动失败"
    echo "查看日志获取详细信息: cat $LOG_FILE"
    rm -f "$PID_FILE"
    exit 1
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Lark-Code-Bot 已在后台运行"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "常用命令:"
echo "  查看日志: tail -f $LOG_FILE"
echo "  停止服务: kill $NEW_PID"
echo "  重启服务: ./restart-daemon.sh"
echo "  查看进程: ps aux | grep $NEW_PID"
echo ""
