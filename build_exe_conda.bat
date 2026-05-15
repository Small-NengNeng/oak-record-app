@echo off
cd /d "%~dp0"
set CONDA_BAT=%USERPROFILE%\anaconda3\Scripts\activate.bat
if not exist "%CONDA_BAT%" set CONDA_BAT=%USERPROFILE%\miniconda3\Scripts\activate.bat
call "%CONDA_BAT%" oak
pip install pyinstaller -q
python -m PyInstaller -y main\main.spec
start "" "dist\oak_rgb_depth_capture"
pause
