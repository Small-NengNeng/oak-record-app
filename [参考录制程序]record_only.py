#!/usr/bin/env python3

import cv2
import depthai as dai
import numpy as np
import time
import os
from datetime import datetime
import argparse

# 创建命令行参数解析器
parser = argparse.ArgumentParser()
parser.add_argument('--save', action='store_true', help="Save RGB frames")
parser.add_argument('--depth', action='store_true', help="Show depth preview")
parser.add_argument('--rgb', action='store_true', help="Show RGB preview")
args = parser.parse_args()

# 如果没有指定任何预览选项，默认显示RGB
if not args.depth and not args.rgb:
    args.rgb = True

# 创建保存目录
if args.save:
    save_dir = 'D:\\oak\\dethole\\savedata_recordonly'
    os.makedirs(save_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    rgb_dir = os.path.join(save_dir, f'rgb_{timestamp}')
    os.makedirs(rgb_dir, exist_ok=True)

# 创建pipeline
pipeline = dai.Pipeline()

# 创建节点
camRgb = pipeline.create(dai.node.ColorCamera)
depth = pipeline.create(dai.node.StereoDepth)
monoLeft = pipeline.create(dai.node.MonoCamera)
monoRight = pipeline.create(dai.node.MonoCamera)

# 创建输出
xoutRgb = pipeline.create(dai.node.XLinkOut)
xoutDepth = pipeline.create(dai.node.XLinkOut)
xoutRgbFull = pipeline.create(dai.node.XLinkOut)

# 设置输出流名称
xoutRgb.setStreamName("rgb")
xoutDepth.setStreamName("depth")
xoutRgbFull.setStreamName("rgb_full")

# 配置RGB相机
camRgb.setResolution(dai.ColorCameraProperties.SensorResolution.THE_4_K)
camRgb.setIspScale(1, 1)  # 保持原始分辨率
camRgb.setInterleaved(False)
camRgb.setFps(30)

# 配置双目相机
monoLeft.setResolution(dai.MonoCameraProperties.SensorResolution.THE_800_P)
monoLeft.setBoardSocket(dai.CameraBoardSocket.LEFT)
monoRight.setResolution(dai.MonoCameraProperties.SensorResolution.THE_800_P)
monoRight.setBoardSocket(dai.CameraBoardSocket.RIGHT)

# 配置立体深度
depth.setDefaultProfilePreset(dai.node.StereoDepth.PresetMode.HIGH_DENSITY)
depth.setLeftRightCheck(True)
depth.setExtendedDisparity(True)
depth.setSubpixel(True)

# 链接节点
monoLeft.out.link(depth.left)
monoRight.out.link(depth.right)
depth.depth.link(xoutDepth.input)

# 链接RGB相机
camRgb.preview.link(xoutRgb.input)
camRgb.video.link(xoutRgbFull.input)

# 连接到设备并启动pipeline
with dai.Device(pipeline) as device:
    # 获取输出队列
    qRgb = device.getOutputQueue(name="rgb", maxSize=4, blocking=False)
    qDepth = device.getOutputQueue(name="depth", maxSize=4, blocking=False)
    qRgbFull = device.getOutputQueue(name="rgb_full", maxSize=4, blocking=False)

    frame = None
    depthFrame = None
    frame_count = 0
    startTime = time.monotonic()
    counter = 0

    # 根据参数创建窗口并设置位置
    window_x = 50
    if args.rgb:
        cv2.namedWindow("RGB Preview", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("RGB Preview", 640, 480)
        cv2.moveWindow("RGB Preview", window_x, 50)
        window_x += 680  # 为下一个窗口留出空间
    
    if args.depth:
        cv2.namedWindow("Depth Preview", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("Depth Preview", 320, 240)
        cv2.moveWindow("Depth Preview", window_x, 50)

    print(f"预览设置: RGB={args.rgb}, Depth={args.depth}, Save={args.save}")
    if args.rgb:
        print("按 's' 键保存单张图片")
    print("按 'q' 键退出程序")

    while True:
        # 获取RGB预览帧（小图像用于显示）
        inRgb = qRgb.tryGet()
        if inRgb is not None:
            frame = inRgb.getCvFrame()
            # 添加FPS显示
            fps = counter / (time.monotonic() - startTime) if (time.monotonic() - startTime) > 0 else 0
            cv2.putText(frame, f"FPS: {fps:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"Frame: {frame_count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # 获取深度帧
        inDepth = qDepth.tryGet()
        if inDepth is not None:
            depthFrame = inDepth.getFrame()
            # 转换为彩色图像用于显示
            depthFrame = (depthFrame * (255/depth.initialConfig.getMaxDisparity())).astype(np.uint8)
            depthFrame = cv2.applyColorMap(depthFrame, cv2.COLORMAP_JET)
            
            # 调整深度图大小，使其更小
            depthFrame = cv2.resize(depthFrame, (320, 240))

        # 获取完整RGB帧（用于保存）
        inRgbFull = qRgbFull.tryGet()
        if inRgbFull is not None and args.save:
            frame_full = inRgbFull.getCvFrame()
            cv2.imwrite(os.path.join(rgb_dir, f'frame_{frame_count:06d}.jpg'), frame_full)
            frame_count += 1

        # 显示帧
        if args.rgb and frame is not None:
            cv2.imshow("RGB Preview", frame)
        if args.depth and depthFrame is not None:
            cv2.imshow("Depth Preview", depthFrame)

        counter += 1

        # 键盘控制
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s') and args.rgb and not args.save:
            print("按 's' 键保存单张图片")
            if frame is not None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                save_path = f"single_frame_{timestamp}.jpg"
                cv2.imwrite(save_path, frame)
                print(f"图片已保存: {save_path}")

cv2.destroyAllWindows()
