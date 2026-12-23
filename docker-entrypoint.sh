#!/bin/sh
# 容器入口：把 config.json / .env / .cache 软链到数据卷，升级镜像不丢配置
set -e

DATA_DIR="${IMAOTAI_DATA_DIR:-/app/data}"
mkdir -p "$DATA_DIR/cache"

for f in config.json .env; do
    src="$DATA_DIR/$f"
    dst="/app/$f"
    # 兼容旧目录部署：宿主机已有的配置先迁入数据卷
    if [ -f "$dst" ] && [ ! -L "$dst" ] && [ ! -e "$src" ]; then
        mv "$dst" "$src"
    fi
    [ -e "$dst" ] || ln -s "$src" "$dst"
done

if [ -d "/app/.cache" ] && [ ! -L "/app/.cache" ]; then
    mv "/app/.cache"/* "$DATA_DIR/cache"/ 2>/dev/null || true
    rm -rf "/app/.cache"
fi
[ -e "/app/.cache" ] || ln -s "$DATA_DIR/cache" "/app/.cache"

exec "$@"
