#!/bin/bash
# ExpoAI 一键启动脚本

set -e

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}🚀 ExpoAI 启动中...${NC}"

# 检查 Python 版本
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${YELLOW}Python 版本: $PYTHON_VERSION${NC}"

# 加载环境变量
if [ -f .env ]; then
    echo -e "${GREEN}✓ 加载 .env 配置${NC}"
    export $(cat .env | grep -v '^#' | xargs)
else
    echo -e "${YELLOW}⚠ 未找到 .env 文件，使用环境变量或默认值${NC}"
fi

# 设置默认 API（如果没有配置）
: "${BAILIAN_API_KEY:=}"
: "${BAILIAN_BASE_URL:=https://dashscope.aliyuncs.com/compatible-mode/v1}"
: "${ZHANYING_MODEL:=qwen-max}"
: "${PORT:=8000}"

export BAILIAN_API_KEY BAILIAN_BASE_URL ZHANYING_MODEL PORT

# 安装依赖（如果需要）
if [ ! -d "backend/venv" ]; then
    echo -e "${YELLOW}📦 首次运行，正在安装依赖...${NC}"
    cd backend
    pip install -r requirements.txt -q
    cd ..
fi

# 启动服务
echo -e "${GREEN}✓ 服务启动中...${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}   访问地址: http://localhost:$PORT${NC}"
echo -e "${GREEN}   API文档:  http://localhost:$PORT/docs${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

cd backend
python3 -m uvicorn main:app --host 0.0.0.0 --port $PORT --reload
