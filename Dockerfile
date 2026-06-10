# ============================================================
# 矿权日报 Agent — 统一 Docker 镜像
# ============================================================
# 构建: docker build -t mining-agent .
# 运行: docker-compose up -d --build

FROM python:3.12-slim

WORKDIR /app

# 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Python 运行时依赖（不含开发工具）
COPY requirements-docker.txt .
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/ && \
    pip install --timeout=300 --retries=5 --no-cache-dir -r requirements-docker.txt

# 源码
COPY . .

# 不设 CMD，由 docker-compose 逐服务指定启动命令