# -*- coding: utf-8 -*-
"""
单张 RGB / 深度图保存与命名。

深度值与现实距离对应关系（DepthAI StereoDepth 约定）：
- 原始深度（depth_raw）：uint16，单位 = 毫米 (mm)，表示相机到物体表面的距离。
- 换算：实际距离(米) = 深度值 / 1000；实际距离(厘米) = 深度值 / 10。
- 像素值为 0 表示无效（遮挡、超出量程等）。
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import List, Optional, Tuple

import numpy as np
import cv2

from .config import TIMESTAMP_FMT, ensure_save_dir, get_timestamp_beijing


def get_timestamp() -> str:
    """返回北京时间 YYYYMMDD_HHMMSS。"""
    return get_timestamp_beijing()


def save_frame(
    save_dir: str,
    rgb_bgr: np.ndarray,
    depth_colormap: np.ndarray,
    depth_raw_mm: Optional[np.ndarray] = None,
    save_rgb: bool = True,
    save_depth: bool = True,
    save_raw_png: bool = True,
    save_raw_npy: bool = True,
) -> Tuple[List[str], Optional[str]]:
    """
    按选项保存：文件名格式为 {timestamp}_rgb.png, _depth.png, _raw_depth.png, _raw_npy.npy。

    Args:
        save_dir: 单次拍摄目录（会 ensure_save_dir）。
        rgb_bgr: BGR 图像。
        depth_colormap: 伪彩色深度图。
        depth_raw_mm: 原始深度（毫米 uint16），可选。
        save_rgb: 是否保存 RGB。
        save_depth: 是否保存伪彩色深度图。
        save_raw_png: 是否保存原始深度 16 位 PNG（默认 True，与界面默认一致）。
        save_raw_npy: 是否保存原始深度 .npy（默认 True，与界面默认一致）。

    Returns:
        (保存成功的文件路径列表, 错误信息；成功时为 None)。
    """
    ensure_save_dir(save_dir)
    ts = get_timestamp()
    paths = []

    try:
        if save_rgb:
            p = os.path.join(save_dir, f"{ts}_rgb.png")
            cv2.imwrite(p, rgb_bgr)
            paths.append(p)
        if save_depth:
            p = os.path.join(save_dir, f"{ts}_depth.png")
            cv2.imwrite(p, depth_colormap)
            paths.append(p)
        if depth_raw_mm is not None:
            if save_raw_png:
                p = os.path.join(save_dir, f"{ts}_raw_depth.png")
                cv2.imwrite(p, depth_raw_mm)
                paths.append(p)
            if save_raw_npy:
                p = os.path.join(save_dir, f"{ts}_raw_npy.npy")
                np.save(p, depth_raw_mm)
                paths.append(p)
        return (paths, None)
    except Exception as e:
        return (paths, str(e))
