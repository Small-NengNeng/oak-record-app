# -*- coding: utf-8 -*-
"""保存路径与全局配置。用户自定义保存根目录会写入配置文件并在此读取。"""

import json
import os
import sys
from datetime import datetime, timedelta

# 默认保存根目录（用户未自定义时使用）
DEFAULT_ROOT_SAVE_DIR = r"C:\Users\XYZT\project\oak\record\record_output"

# 时间戳格式
TIMESTAMP_FMT = "%Y%m%d_%H%M%S"
DEFAULT_FOLDER_DATE_FMT = "%Y%m%d"
BEIJING_UTC_OFFSET = timedelta(hours=8)

# 配置文件路径：打包 exe 时用 exe 所在目录，否则用用户目录下的 .oak_rgb_depth_capture_settings.json
def _get_settings_path() -> str:
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "oak_rgb_depth_capture_settings.json")


def get_save_root() -> str:
    """返回当前保存根目录（用户自定义优先，否则默认）。"""
    path = _get_settings_path()
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            root = data.get("root_save_dir", "").strip()
            if root and os.path.isabs(root):
                return root
        except Exception:
            pass
    return DEFAULT_ROOT_SAVE_DIR


def set_save_root(path: str) -> None:
    """将用户设置的保存根目录写入配置文件。"""
    path = (path or "").strip()
    if not path:
        return
    settings_path = _get_settings_path()
    data = {}
    if os.path.isfile(settings_path):
        try:
            with open(settings_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    data["root_save_dir"] = path
    with open(settings_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_timestamp_beijing() -> str:
    """北京时间 YYYYMMDD_HHMMSS，用于文件名与单次拍摄子文件夹。"""
    return (datetime.utcnow() + BEIJING_UTC_OFFSET).strftime(TIMESTAMP_FMT)


def get_default_folder_name() -> str:
    """未自定义时使用的文件夹名：当前年月日（北京时间）。"""
    return get_timestamp_beijing()[:8]


def get_current_save_dir(folder_name: str) -> str:
    """返回当前保存根路径：保存根目录/文件夹名。未自定义则用当前年月日。"""
    root = get_save_root()
    name = (folder_name or "").strip() or get_default_folder_name()
    return os.path.join(root, name)


def get_capture_subdir(base_dir: str, timestamp: str) -> str:
    """单次拍摄子目录：base_dir/timestamp，该时间戳下所有文件放同一文件夹。"""
    return os.path.join(base_dir, timestamp)


def ensure_save_dir(path: str) -> str:
    """若目录不存在则创建，返回 path。"""
    os.makedirs(path, exist_ok=True)
    return path
