# 后端镜像：基于 python:3.12-slim 的多阶段构建
FROM python:3.12-slim AS builder
WORKDIR /app

# 安装编译依赖（部分包可能需 gcc 编译）
RUN apt-get update && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/*

# 使用 pip 安装依赖（稳定可靠，不依赖 uv）
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 运行阶段
FROM python:3.12-slim AS runtime
WORKDIR /app

# 复制已安装的依赖与可执行文件
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 复制源码与初始化脚本 / 迁移文件
COPY requirements.txt ./
COPY app ./app
COPY scripts ./scripts
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
COPY docker-entrypoint.sh ./docker-entrypoint.sh
RUN chmod +x ./docker-entrypoint.sh

EXPOSE 8000

# 入口：先执行数据库迁移与种子数据，再启动服务
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
