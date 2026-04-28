#!/bin/bash
# ExpoAI Docker 启动脚本

set -e

echo "🐳 ExpoAI Docker 启动中..."

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "⚠️ 未找到 .env 文件，复制模板..."
    cp .env.example .env
    echo "请编辑 .env 填入你的 API Key"
fi

# 构建镜像
echo "📦 构建 Docker 镜像..."
docker build -t expoai .

# 运行容器
echo "🚀 启动容器..."
docker run -p 8000:8000 --env-file .env expoai
