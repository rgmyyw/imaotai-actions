"""运行路径：兼容源码运行与 PyInstaller 冻结包。"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def data_root() -> Path:
    """配置与缓存的数据目录：默认项目根，容器部署设 IMAOTAI_DATA_DIR 指向挂载卷。

    注意：config.json / .env 的写入走 os.replace 原子替换，不能依赖软链重定向
    （replace 会把软链替换成实体文件），数据目录必须用本开关显式指定。
    """
    env_dir = os.getenv("IMAOTAI_DATA_DIR", "").strip()
    return Path(env_dir) if env_dir else app_root()


def app_root() -> Path:
    """配置与数据目录：源码=项目根，冻结包=exe 所在目录。"""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_path(*parts: str) -> Path:
    """只读资源：冻结包从 _MEIPASS 读取。"""
    if is_frozen():
        base = Path(getattr(sys, "_MEIPASS", app_root()))
        return base.joinpath(*parts)
    return Path(__file__).resolve().parent.parent.joinpath(*parts)
