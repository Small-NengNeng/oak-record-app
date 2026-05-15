@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在打包为 Windows 可执行文件 ...
echo 使用 Anaconda 环境: oak
echo.

if not exist "main\main.py" (
    echo 错误: 未找到 main\main.py，请在 record 目录下运行此脚本。
    pause
    exit /b 1
)

rem 使用 Anaconda oak 环境的 Python（用 python -m PyInstaller，不依赖 PATH 里的 pyinstaller）
set PYEXE=%USERPROFILE%\anaconda3\envs\oak\python.exe
if not exist "%PYEXE%" set PYEXE=%USERPROFILE%\miniconda3\envs\oak\python.exe
if not exist "%PYEXE%" (
    echo 未找到 oak 环境，请确认 Anaconda 已安装且存在 envs\oak
    echo 或先运行: conda activate oak
    echo 再在本目录执行: python -m PyInstaller -y main\main.spec
    pause
    exit /b 1
)
echo 使用 Python: %PYEXE%
call "%PYEXE%" -m pip install pyinstaller -q
call "%PYEXE%" -m PyInstaller -y main\main.spec

if %ERRORLEVEL% neq 0 (
    echo 打包失败。
    pause
    exit /b 1
)

echo.
echo 成功。已使用「目录模式」打包（便于 depthai 发现设备）
echo 请运行: dist\oak_rgb_depth_capture\oak_rgb_depth_capture.exe
echo 或进入 dist\oak_rgb_depth_capture 后双击 oak_rgb_depth_capture.exe
start "" "dist\oak_rgb_depth_capture"
pause
