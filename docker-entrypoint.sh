#!/bin/sh
# 容器入口：配置/缓存统一落 IMAOTAI_DATA_DIR 数据卷（代码经环境变量直读，不再依赖软链）。
# 旧版入口用软链重定向，但 store 的 os.replace 原子替换会把软链换成实体文件，
# 这里负责把容器层遗留的 config.json / .env 迁入数据卷并清理旧软链。
set -e

DATA_DIR="${IMAOTAI_DATA_DIR:-/app/data}"
mkdir -p "$DATA_DIR"

for f in config.json .env; do
    src="$DATA_DIR/$f"
    dst="/app/$f"
    if [ -f "$dst" ] && [ ! -e "$src" ]; then
        mv "$dst" "$src"
    fi
    if [ -e "$dst" ] || [ -L "$dst" ]; then
        rm -rf "$dst"
    fi
done

# 旧软链布局的数据卷里是 cache/，统一迁移为 .cache/
if [ -d "$DATA_DIR/cache" ]; then
    mkdir -p "$DATA_DIR/.cache"
    mv "$DATA_DIR/cache"/* "$DATA_DIR/.cache"/ 2>/dev/null || true
    rmdir "$DATA_DIR/cache" 2>/dev/null || true
fi
if [ -L "/app/.cache" ]; then
    rm -f "/app/.cache"
fi

exec "$@"
