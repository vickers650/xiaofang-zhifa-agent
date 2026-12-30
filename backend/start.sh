#!/bin/bash

# ==========================================
# 1. 基础环境变量（MinIO 账号密码）
# ==========================================
export MINIO_ROOT_USER="myminlo"
export MINIO_ROOT_PASSWORD="myminlo123"

echo "====================================="
echo "🚀 开始启动消防智能执法多Agent系统..."
echo "====================================="

# ==========================================
# 2. 启动 Redis（后台运行）
# ==========================================
redis-server --daemonize yes
if redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis 服务已启动 (端口: 6379)"
else
    echo "❌ Redis 启动失败，请检查是否已安装。"
    exit 1
fi

# ==========================================
# 3. 启动 MinIO（后台运行）
# ==========================================
nohup ./minio server ./minio-data --console-address ":9001" > minio.log 2>&1 &
echo "✅ MinIO 服务已启动 (API: 9000, 控制台: 9001)"

# ==========================================
# 4. 启动 Celery Worker（后台运行）
# ==========================================
nohup celery -A app.celery_app worker --loglevel=info --pool=solo > celery.log 2>&1 &
echo "✅ Celery Worker 已启动 (日志见 celery.log)"

# 给后台服务 2 秒钟启动时间
sleep 2

# ==========================================
# 5. 启动 FastAPI Web 服务（前台运行）
# ==========================================
echo "🌐 启动 FastAPI Web 服务..."
echo "⚠️ 接下来请按 Ctrl+C 停止服务"
echo "====================================="
# 这里不加 nohup，让它霸占当前终端，方便你随时看请求日志
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload