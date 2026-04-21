#!/bin/bash
# 智能交通流量预测分析系统 - 定时任务配置脚本
# 将推理脚本配置为每小时自动执行

set -e

PROJECT_DIR="/root/traffic-prediction-system"
SCRIPT_PATH="$PROJECT_DIR/scripts/prediction_caller.py"
LOG_PATH="/var/log/traffic_prediction.log"
PYTHON_PATH="/usr/bin/python3"

echo "=== 配置定时任务 ==="
echo "项目目录: $PROJECT_DIR"
echo "脚本路径: $SCRIPT_PATH"
echo "日志路径: $LOG_PATH"

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: Python3未安装"
    echo "请执行: yum install python3 -y"
    exit 1
fi

# 检查项目目录是否存在
if [ ! -d "$PROJECT_DIR" ]; then
    echo "警告: 项目目录不存在: $PROJECT_DIR"
    echo "请先部署项目代码"
fi

# 创建日志目录
mkdir -p /var/log
touch "$LOG_PATH"

# 配置cron任务: 每小时整点执行
CRON_JOB="0 * * * * cd $PROJECT_DIR && $PYTHON_PATH $SCRIPT_PATH >> $LOG_PATH 2>&1"

echo ""
echo "当前crontab内容:"
crontab -l 2>/dev/null || echo "(无)"

echo ""
echo "添加新的cron任务..."
(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo ""
echo "更新后的crontab内容:"
crontab -l

echo ""
echo "=== 配置完成 ==="
echo "推理脚本将在每小时整点自动执行"
echo "日志文件: $LOG_PATH"
echo ""
echo "查看日志命令: tail -f $LOG_PATH"