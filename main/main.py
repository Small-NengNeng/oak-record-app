# -*- coding: utf-8 -*-
"""
RGB + 深度图单张拍摄与保存。
界面：PyQt5；核心逻辑在 core 包中。
"""

from __future__ import annotations

import os
import sys
import subprocess
from typing import Optional

import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QPlainTextEdit,
    QGroupBox,
    QMessageBox,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap

# 相对路径：将 main 所在目录加入 path，便于导入 core
_MAIN_DIR = os.path.dirname(os.path.abspath(__file__))
if _MAIN_DIR not in sys.path:
    sys.path.insert(0, _MAIN_DIR)

from core.config import (
    get_save_root,
    set_save_root,
    get_current_save_dir,
    get_capture_subdir,
    ensure_save_dir,
    get_default_folder_name,
    get_timestamp_beijing,
)
from core.save_utils import save_frame
from core.pipeline_capture import CameraSession

# 触控屏/小屏：按钮与勾选框统一尺寸（像素）
TOUCH_MIN_HEIGHT = 60
TOUCH_BTN_MIN_WIDTH = 120
TOUCH_CHECKBOX_MIN_WIDTH = 140  # 勾选框与按钮一样大，便于触控

# 勾选框轮廓样式（便于触控识别边界）
CHECKBOX_STYLE = """
QCheckBox {
    border: 1px solid #666;
    border-radius: 4px;
    padding: 4px 8px;
    min-height: 20px;
}
QCheckBox:hover { border-color: #333; }
QCheckBox:checked { border-color: #07c; border-width: 2px; }
"""


def _cv_bgr_to_qimage(bgr):
    """OpenCV BGR (H,W,3) -> QImage RGB。"""
    if bgr is None or bgr.size == 0:
        return None
    h, w = bgr.shape[:2]
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    bytes_per_line = 3 * w
    return QImage(rgb.tobytes(), w, h, bytes_per_line, QImage.Format_RGB888)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RGB + 深度图单张拍摄与保存")
        self.setMinimumSize(900, 700)

        self._current_folder = ""
        self._camera: Optional[CameraSession] = None
        self._preview_timer = QTimer(self)
        self._preview_timer.timeout.connect(self._on_preview_tick)

        central = QWidget()
        self.setCentralWidget(central)
        central.setStyleSheet(CHECKBOX_STYLE)
        layout = QVBoxLayout(central)

        # 路径与选项
        path_group = QGroupBox("保存路径与选项")
        path_layout = QVBoxLayout(path_group)
        # 保存根目录（用户可自定义，会持久化）
        row0 = QHBoxLayout()
        row0.addWidget(QLabel("保存根目录："))
        self._root_dir_edit = QLineEdit()
        self._root_dir_edit.setPlaceholderText("例如 C:\\Users\\XXX\\record_output")
        self._root_dir_edit.setText(get_save_root())
        self._root_dir_edit.setMinimumHeight(TOUCH_MIN_HEIGHT)
        row0.addWidget(self._root_dir_edit)
        self._btn_apply_root = QPushButton("应用")
        self._btn_apply_root.setMinimumHeight(TOUCH_MIN_HEIGHT)
        self._btn_apply_root.setMinimumWidth(TOUCH_BTN_MIN_WIDTH)
        self._btn_apply_root.clicked.connect(self._on_apply_root_dir)
        row0.addWidget(self._btn_apply_root)
        path_layout.addLayout(row0)
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("当前拍摄文件夹名："))
        self._folder_edit = QLineEdit()
        self._folder_edit.setPlaceholderText("不填则为当前日期，如 20260226")
        row1.addWidget(self._folder_edit)
        self._btn_confirm = QPushButton("确定")
        self._btn_confirm.setMinimumHeight(TOUCH_MIN_HEIGHT)
        self._btn_confirm.setMinimumWidth(TOUCH_BTN_MIN_WIDTH)
        self._btn_confirm.clicked.connect(self._on_confirm_folder)
        row1.addWidget(self._btn_confirm)
        path_layout.addLayout(row1)
        # 保存内容选项：RGB / depth / depth_raw PNG / depth_raw NPY
        save_opts = QHBoxLayout()
        self._save_rgb = QCheckBox("保存 RGB")
        self._save_depth = QCheckBox("保存 Depth(伪彩色)")
        self._save_raw_png = QCheckBox("保存 原始深度 PNG")
        self._save_raw_npy = QCheckBox("保存 原始深度 NPY")
        for cb in (self._save_rgb, self._save_depth, self._save_raw_png, self._save_raw_npy):
            cb.setMinimumHeight(TOUCH_MIN_HEIGHT)
            cb.setMinimumWidth(TOUCH_CHECKBOX_MIN_WIDTH)
            save_opts.addWidget(cb)
        self._save_rgb.setChecked(True)
        self._save_depth.setChecked(True)
        self._save_raw_png.setChecked(True)
        self._save_raw_npy.setChecked(True)
        path_layout.addLayout(save_opts)
        layout.addWidget(path_group)

        # 预览区域 + 关闭部分预览（触控友好大按钮）
        preview_group = QGroupBox("预览")
        preview_layout = QVBoxLayout(preview_group)
        preview_toggles = QHBoxLayout()
        self._show_rgb = QCheckBox("显示 RGB 预览")
        self._show_depth = QCheckBox("显示 深度预览")
        self._show_rgb.setChecked(True)
        self._show_depth.setChecked(True)
        for cb in (self._show_rgb, self._show_depth):
            cb.setMinimumHeight(TOUCH_MIN_HEIGHT)
            cb.setMinimumWidth(TOUCH_CHECKBOX_MIN_WIDTH)
            cb.stateChanged.connect(self._on_preview_toggle)
            preview_toggles.addWidget(cb)
        preview_toggles.addStretch()
        preview_layout.addLayout(preview_toggles)
        row_preview = QHBoxLayout()
        self._label_rgb = QLabel()
        self._label_rgb.setMinimumSize(320, 240)
        self._label_rgb.setAlignment(Qt.AlignCenter)
        self._label_rgb.setText("RGB 预览")
        self._label_depth = QLabel()
        self._label_depth.setMinimumSize(320, 240)
        self._label_depth.setAlignment(Qt.AlignCenter)
        self._label_depth.setText("深度图预览")
        row_preview.addWidget(self._label_rgb)
        row_preview.addWidget(self._label_depth)
        preview_layout.addLayout(row_preview)
        layout.addWidget(preview_group)

        # 按钮行（触控屏：增大点击面积）
        btn_layout = QHBoxLayout()
        self._btn_start = QPushButton("启动相机")
        self._btn_start.setMinimumHeight(TOUCH_MIN_HEIGHT)
        self._btn_start.setMinimumWidth(TOUCH_BTN_MIN_WIDTH)
        self._btn_start.clicked.connect(self._on_start_camera)
        self._btn_save = QPushButton("拍摄/保存当前帧")
        self._btn_save.setMinimumHeight(TOUCH_MIN_HEIGHT)
        self._btn_save.setMinimumWidth(max(TOUCH_BTN_MIN_WIDTH, 160))
        self._btn_save.clicked.connect(self._on_save)
        self._btn_open_dir = QPushButton("打开保存根目录")
        self._btn_open_dir.setMinimumHeight(TOUCH_MIN_HEIGHT)
        self._btn_open_dir.setMinimumWidth(TOUCH_BTN_MIN_WIDTH)
        self._btn_open_dir.clicked.connect(self._on_open_root)
        self._btn_exit = QPushButton("退出")
        self._btn_exit.setMinimumHeight(TOUCH_MIN_HEIGHT)
        self._btn_exit.setMinimumWidth(TOUCH_BTN_MIN_WIDTH)
        self._btn_exit.clicked.connect(self._on_exit)
        btn_layout.addWidget(self._btn_start)
        btn_layout.addWidget(self._btn_save)
        btn_layout.addWidget(self._btn_open_dir)
        btn_layout.addStretch()
        btn_layout.addWidget(self._btn_exit)
        layout.addLayout(btn_layout)

        # Info 输出框
        layout.addWidget(QLabel("运行状态与错误信息："))
        self._info = QPlainTextEdit()
        self._info.setReadOnly(True)
        self._info.setMinimumHeight(120)
        layout.addWidget(self._info)

        self._log("程序已启动。请连接 OAK 设备后点击「启动相机」。")

    def _log(self, msg: str):
        self._info.appendPlainText(msg)

    def _on_apply_root_dir(self):
        path = self._root_dir_edit.text().strip()
        if not path:
            self._log("保存根目录不能为空。")
            return
        set_save_root(path)
        self._log(f"已设置保存根目录：{path}")

    def _on_confirm_folder(self):
        name = self._folder_edit.text().strip()
        # 不填则使用当前年月日
        self._current_folder = name if name else get_default_folder_name()
        path = get_current_save_dir(self._current_folder)
        ensure_save_dir(path)
        self._log(f"已切换到保存路径：{path}")

    def _on_start_camera(self):
        if self._camera is not None:
            self._log("相机已在运行。")
            return
        try:
            self._log("creating pipeline")
            self._camera = CameraSession()
            self._log("pipeline created")
            self._camera.start()
            self._log("pipeline started")
            self._preview_timer.start(33)  # ~30 fps
            self._log("相机已启动。")
        except Exception as e:
            self._log(f"启动相机失败：{e}")
            self._camera = None

    def _on_preview_toggle(self):
        """根据勾选显示/隐藏 RGB、深度预览。"""
        self._label_rgb.setVisible(self._show_rgb.isChecked())
        self._label_depth.setVisible(self._show_depth.isChecked())

    def _on_preview_tick(self):
        if self._camera is None:
            return
        preview, rgb, depth_colormap, _ = self._camera.get_latest()
        if self._show_rgb.isChecked() and preview is not None:
            img = _cv_bgr_to_qimage(preview)
            if img is not None:
                self._label_rgb.setPixmap(QPixmap.fromImage(img).scaled(
                    self._label_rgb.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                ))
        if self._show_depth.isChecked() and depth_colormap is not None:
            img = _cv_bgr_to_qimage(depth_colormap)
            if img is not None:
                self._label_depth.setPixmap(QPixmap.fromImage(img).scaled(
                    self._label_depth.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                ))

    def _on_save(self):
        if self._camera is None:
            self._log("请先启动相机。")
            return
        save_rgb = self._save_rgb.isChecked()
        save_depth = self._save_depth.isChecked()
        save_raw_png = self._save_raw_png.isChecked()
        save_raw_npy = self._save_raw_npy.isChecked()
        if not (save_rgb or save_depth or save_raw_png or save_raw_npy):
            self._log("请至少勾选一项保存内容。")
            return
        _, rgb, depth_colormap, depth_raw = self._camera.get_latest()
        if (save_rgb or save_depth) and (rgb is None or depth_colormap is None):
            self._log("当前无有效帧，请稍后再试。")
            return
        if (save_raw_png or save_raw_npy) and depth_raw is None:
            self._log("当前无深度帧，无法保存原始深度。")
            return
        base_dir = get_current_save_dir(self._current_folder or "")
        ts = get_timestamp_beijing()
        save_dir = get_capture_subdir(base_dir, ts)
        paths, err = save_frame(
            save_dir,
            rgb,
            depth_colormap,
            depth_raw_mm=depth_raw if (save_raw_png or save_raw_npy) else None,
            save_rgb=save_rgb,
            save_depth=save_depth,
            save_raw_png=save_raw_png,
            save_raw_npy=save_raw_npy,
        )
        if err:
            self._log(f"保存失败：{err}")
        else:
            self._log("保存成功")
            self._log(f"  目录：{save_dir}")
            for p in paths:
                self._log(f"  {p}")

    def _on_open_root(self):
        root = get_save_root()
        try:
            if sys.platform == "win32":
                os.startfile(root)
            else:
                subprocess.run(["xdg-open", root], check=False)
            self._log(f"打开保存根目录成功：{root}")
        except Exception as e:
            self._log(f"打开保存根目录失败：{e}")

    def _on_exit(self):
        self._log("退出程序")
        self._preview_timer.stop()
        if self._camera is not None:
            self._camera.stop()
            self._camera = None
        QApplication.quit()

    def closeEvent(self, event):
        self._on_exit()
        event.accept()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
