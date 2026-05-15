# -*- coding: utf-8 -*-
"""
Depthai Pipeline：参考 record_only.py 逻辑，按 DepthAI v3 API 实现。
v3：无显式 XLink 节点，由 output.createOutputQueue() 创建队列；使用 pipeline.start() 替代 dai.Device。
"""

import threading
import depthai as dai
import numpy as np
import cv2


def create_pipeline():
    """
    创建 RGB + 双目 + StereoDepth Pipeline（v3）：
    三路输出：preview（预览）、depth（深度毫米）、video（全分辨率保存）。
    无 XLink 节点，队列由节点输出 createOutputQueue() 创建。
    返回 (pipeline, q_rgb, q_depth, q_rgb_full)。
    """
    pipeline = dai.Pipeline()

    # 节点（与 record_only 一致）
    cam_rgb = pipeline.create(dai.node.ColorCamera)
    depth = pipeline.create(dai.node.StereoDepth)
    mono_left = pipeline.create(dai.node.MonoCamera)
    mono_right = pipeline.create(dai.node.MonoCamera)

    # 配置 RGB 相机（与 record_only 一致）
    cam_rgb.setResolution(dai.ColorCameraProperties.SensorResolution.THE_4_K)
    cam_rgb.setIspScale(1, 1)
    cam_rgb.setInterleaved(False)
    cam_rgb.setFps(30)

    # 配置双目
    mono_left.setResolution(dai.MonoCameraProperties.SensorResolution.THE_800_P)
    mono_left.setBoardSocket(dai.CameraBoardSocket.LEFT)
    mono_right.setResolution(dai.MonoCameraProperties.SensorResolution.THE_800_P)
    mono_right.setBoardSocket(dai.CameraBoardSocket.RIGHT)

    # 配置立体深度（新版 API 用 DENSITY，旧版为 HIGH_DENSITY）
    preset = getattr(
        dai.node.StereoDepth.PresetMode,
        "DENSITY",
        getattr(dai.node.StereoDepth.PresetMode, "HIGH_DENSITY", dai.node.StereoDepth.PresetMode.DEFAULT),
    )
    depth.setDefaultProfilePreset(preset)
    depth.setLeftRightCheck(True)
    depth.setExtendedDisparity(True)
    depth.setSubpixel(True)

    # 链接（仅节点间链接，无 XLink）
    mono_left.out.link(depth.left)
    mono_right.out.link(depth.right)

    # v3：从节点输出直接创建队列，不再使用 XLinkOut
    q_rgb = cam_rgb.preview.createOutputQueue()
    q_depth = depth.depth.createOutputQueue()
    q_rgb_full = cam_rgb.video.createOutputQueue()

    return pipeline, q_rgb, q_depth, q_rgb_full


def depth_to_colormap(depth_mm: np.ndarray) -> np.ndarray:
    """将深度图（毫米 uint16）转为 JET 伪彩色 BGR。"""
    if depth_mm.size == 0:
        return np.zeros((*depth_mm.shape, 3), dtype=np.uint8)
    valid = depth_mm[depth_mm > 0]
    if valid.size == 0:
        return cv2.applyColorMap(np.zeros(depth_mm.shape, dtype=np.uint8), cv2.COLORMAP_JET)
    min_d = np.percentile(valid, 1)
    max_d = np.percentile(valid, 99)
    if max_d <= min_d:
        max_d = min_d + 1
    vis = np.clip((depth_mm.astype(np.float32) - min_d) / (max_d - min_d) * 255, 0, 255).astype(np.uint8)
    return cv2.applyColorMap(vis, cv2.COLORMAP_JET)


def _queue_get(q):
    """从队列取一帧，兼容 v2 tryGet() 与 v3 has()+get()。"""
    if hasattr(q, "tryGet"):
        return q.tryGet()
    if getattr(q, "has", lambda: False)():
        return q.get()
    return None


class CameraSession:
    """v3：持有 pipeline 与输出队列，无显式 Device；pipeline.start() 启动。"""

    def __init__(self):
        self._pipeline, self._q_rgb, self._q_depth, self._q_rgb_full = create_pipeline()
        self._running = False
        self._thread = None
        self._lock = threading.Lock()
        self._latest_preview = None
        self._latest_rgb = None
        self._latest_depth_mm = None
        self._latest_depth_colormap = None

    def start(self):
        """v3：直接 pipeline.start()，无需 dai.Device。"""
        self._pipeline.start()
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def _run_loop(self):
        while self._running:
            try:
                in_rgb = _queue_get(self._q_rgb)
                if in_rgb is not None:
                    with self._lock:
                        self._latest_preview = in_rgb.getCvFrame()

                in_depth = _queue_get(self._q_depth)
                if in_depth is not None:
                    depth_mm = in_depth.getFrame()
                    with self._lock:
                        self._latest_depth_mm = depth_mm
                        self._latest_depth_colormap = depth_to_colormap(depth_mm)

                in_rgb_full = _queue_get(self._q_rgb_full)
                if in_rgb_full is not None:
                    with self._lock:
                        self._latest_rgb = in_rgb_full.getCvFrame()
            except Exception:
                if not self._running:
                    break

    def get_latest(self):
        """返回 (preview_bgr, rgb_full_bgr, depth_colormap_bgr, depth_raw_uint16)。任一可为 None。"""
        with self._lock:
            p = self._latest_preview.copy() if self._latest_preview is not None else None
            r = self._latest_rgb.copy() if self._latest_rgb is not None else None
            c = self._latest_depth_colormap.copy() if self._latest_depth_colormap is not None else None
            d = self._latest_depth_mm.copy() if self._latest_depth_mm is not None else None
        return (p, r, c, d)

    def stop(self):
        """停止取流；v3 下若有 pipeline.stop() 则调用。"""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        stop_fn = getattr(self._pipeline, "stop", None)
        if callable(stop_fn):
            stop_fn()
