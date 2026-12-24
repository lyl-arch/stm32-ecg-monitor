@echo off
title ECG Monitor Demo - PC rolling display
cd /d "%~dp0"
set "PY=C:\Users\lyl17\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
echo Starting PC demo... (auto-detect CP210x; fallback to sample replay)
"%PY%" tools\ecg_viewer.py --auto
if errorlevel 1 (
  echo.
  echo Failed to start. Check Python and pyserial.
  pause
)
