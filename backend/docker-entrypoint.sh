#!/usr/bin/env bash
# 后端容器入口：先初始化数据库（建库 + 迁移 + 种子），再启动服务。
set -e

echo "[entrypoint] 初始化数据库（建库 / 迁移 / 种子数据）..."
python scripts/init_db.py

echo "[entrypoint] 启动服务: $*"
exec "$@"
