# -*- coding: utf-8 -*-
"""核心模块：Pipeline、保存路径与保存逻辑。"""

from .config import (
    DEFAULT_ROOT_SAVE_DIR,
    TIMESTAMP_FMT,
    get_default_folder_name,
    get_timestamp_beijing,
    get_save_root,
    set_save_root,
    get_current_save_dir,
    get_capture_subdir,
    ensure_save_dir,
)
from .save_utils import get_timestamp, save_frame
from .pipeline_capture import create_pipeline, depth_to_colormap, CameraSession

__all__ = [
    "DEFAULT_ROOT_SAVE_DIR",
    "TIMESTAMP_FMT",
    "set_save_root",
    "get_default_folder_name",
    "get_timestamp_beijing",
    "get_save_root",
    "get_current_save_dir",
    "get_capture_subdir",
    "ensure_save_dir",
    "get_timestamp",
    "save_frame",
    "create_pipeline",
    "depth_to_colormap",
    "CameraSession",
]
