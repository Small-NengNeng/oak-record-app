# OAK RGB + 深度单张采集工具 — 使用说明

本仓库为 **Luxonis OAK（DepthAI）** 相机配套桌面程序：在 **RGB + 双目深度** 预览下，对当前帧进行 **单张拍摄**，并按选项保存 RGB、深度伪彩图、原始深度（PNG / NPY）。界面基于 **PyQt5**，核心逻辑在 `main/core/`。

---

## 一、目录说明（纳入版本库的部分）

| 路径 | 说明 |
|------|------|
| `main/main.py` | 程序入口与 PyQt5 主窗口 |
| `main/core/` | 管线、保存、配置模块 |
| `main/requirements.txt` | Python 依赖列表 |
| `main/main.spec` | PyInstaller 打包规格（onedir） |
| `build_exe.bat` / `build_exe_conda.bat` | Windows 下一键打包脚本 |
| `[参考录制程序]record_only.py` | 参考用录制脚本（非必须运行） |

根目录下的 `depthai-python/` 为大型参考源码树，**默认已被 `.gitignore` 排除**；运行本程序只需通过 pip 安装 `depthai` 即可。

---

## 二、环境配置

### 2.1 系统要求

- Windows 10/11（当前打包脚本针对 Windows）
- 已安装对应驱动，能正常识别 OAK 设备（USB）
- 建议 **Python 3.10+**（与 DepthAI 官方 wheel 兼容的版本）

### 2.2 创建虚拟环境并安装依赖

在仓库根目录 `record` 下执行（示例使用 `venv`，也可用 Conda 创建名为 `oak` 的环境以配合 `build_exe.bat`）：

```bat
cd /d 你的路径\record
python -m venv .venv
.venv\Scripts\activate
python -m pip install -U pip
pip install -r main\requirements.txt
```

依赖包括：`depthai`、`opencv-python`、`numpy`、`PyQt5`。

### 2.3 运行源码

```bat
cd /d 你的路径\record
.venv\Scripts\activate
python main\main.py
```

连接 OAK 后，在界面中点击 **「启动相机」**，确认 RGB/深度预览正常，再点击 **「拍摄/保存当前帧」**。

---

## 三、打包方式

程序使用 **PyInstaller「目录模式」（onedir）**，使 `depthai` 能在 exe 同目录下找到 DLL、正常枚举设备；**不推荐**打成单文件 onefile。

### 3.1 使用批处理（推荐）

- **`build_exe.bat`**：固定使用 Conda 环境 **`oak`** 下的 Python（路径为 `%USERPROFILE%\anaconda3\envs\oak\python.exe` 或 `miniconda3` 对应路径）。会先 `pip install pyinstaller`，再执行 `PyInstaller -y main\main.spec`。
- **`build_exe_conda.bat`**：通过 `activate.bat oak` 激活环境后同样执行 PyInstaller。

若本机没有 `oak` 环境，可自建：

```bat
conda create -n oak python=3.11 -y
conda activate oak
pip install -r main\requirements.txt
```

然后在 `record` 根目录双击或在命令行运行 `build_exe.bat`。

### 3.2 手动打包命令

在已安装依赖的环境中，于 **`record` 根目录** 执行：

```bat
python -m pip install pyinstaller
python -m PyInstaller -y main\main.spec
```

成功后运行：

`dist\oak_rgb_depth_capture\oak_rgb_depth_capture.exe`

（或进入该文件夹后双击 exe。）

### 3.3 `main.spec` 中与行为相关的要点

| 项 | 说明 |
|----|------|
| `name='oak_rgb_depth_capture'` | 输出目录与 exe 名称 |
| `exclude_binaries=True` + `COLLECT` | **onedir** 目录模式 |
| `console=True` | 保留控制台，便于查看报错（若需无黑窗可改为 `False` 并自行测试设备发现） |
| `upx=True` | 启用 UPX 压缩；若杀软误报可改为 `False` |
| `binaries` | 从已安装的 `depthai` 包目录收集相关 `.dll`，保证设备发现 |

修改 spec 后需重新执行 PyInstaller。

---

## 四、参数与设置说明

### 4.1 界面选项（保存内容）

默认 **四项全部勾选**（与当前代码一致）：

- **保存 RGB**：`{时间戳}_rgb.png`
- **保存 Depth(伪彩色)**：`{时间戳}_depth.png`
- **保存 原始深度 PNG**：16 位 PNG，`{时间戳}_raw_depth.png`（单位：毫米，见下）
- **保存 原始深度 NPY**：`{时间戳}_raw_npy.npy`

原始深度为 **uint16，单位为毫米 (mm)**；像素为 `0` 表示无效。换算：米 = 值 / 1000。

### 4.2 预览

「显示 RGB 预览」「显示 深度预览」仅影响界面显示，不改变保存逻辑。

### 4.3 保存路径

- **保存根目录**：可在界面修改，点击 **「应用」** 后写入配置文件。
- **当前拍摄文件夹名**：不填则使用 **当天日期（北京时间）** 作为子文件夹名。
- 每次 **拍摄/保存** 会在「根目录 / 文件夹名 / 单次时间戳子目录」下写入文件。

### 4.4 配置文件位置

- **源码运行**：`main/core/` 同目录下的 `oak_rgb_depth_capture_settings.json`（与 `config.py` 中逻辑一致）。
- **打包 exe 运行**：exe **所在目录** 下的 `oak_rgb_depth_capture_settings.json`。

JSON 中主要字段示例：`{"root_save_dir": "D:\\你的保存根目录"}`。

### 4.5 代码中的默认保存根目录

`main/core/config.py` 内 `DEFAULT_ROOT_SAVE_DIR` 为开发者机器上的默认路径；首次使用建议在界面中改为本机路径并 **应用**，或编辑上述 JSON。

---

## 五、Git 仓库使用

在仓库根目录已执行 `git init` 并配有 `.gitignore`。常用命令：

```bat
cd /d 你的路径\record
git status
git add main .gitignore 使用说明.md build_exe.bat build_exe_conda.bat
git commit -m "说明你的提交"
```

首次克隆后请本地创建虚拟环境并按第二节安装依赖；**不要**将 `dist/`、`build/`、`record_output/` 或个人 `oak_rgb_depth_capture_settings.json` 提交入库（已在 `.gitignore` 中忽略）。

---

## 六、常见问题

1. **启动相机失败**：检查 USB、驱动、DepthAI 版本是否与固件匹配；可看控制台或界面下方日志。
2. **打包后找不到设备**：务必使用 **onedir**（当前 spec 已如此），且勿随意挪动 exe 与 `_internal` 等子目录的相对关系。
3. **保存失败**：检查保存根目录磁盘空间与写权限；路径中尽量避免异常字符。

如有功能扩展需求（连续录像、多设备等），可在 `main/core/pipeline_capture.py` 基础上迭代。
