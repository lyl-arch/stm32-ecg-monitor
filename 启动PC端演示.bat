@echo off
chcp 65001 >nul
title 心电演示 - PC 端滚动显示
cd /d "%~dp0"

set "PY=C:\Users\lyl17\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"

echo 正在启动 PC 端演示...
echo （自动检测 CP210x 串口；找不到则离线回放样例数据）
"%PY%" tools\ecg_viewer.py --auto
if errorlevel 1 (
  echo.
  echo 启动失败：请检查 Python 与 pyserial 是否可用。
  pause
)
