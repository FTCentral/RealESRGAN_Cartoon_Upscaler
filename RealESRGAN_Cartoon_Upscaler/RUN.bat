@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Real-ESRGAN Cartoon Video Upscaler

where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python Launcher py.exe was not found. Install Python 3 with Tcl/Tk support.
  pause
  exit /b 1
)

if not exist "%~dp0engine\realesrgan-ncnn-vulkan.exe" (
  echo The Real-ESRGAN engine is not installed yet. Run INSTALL.bat in the folder above first.
  pause
  exit /b 1
)

where pyw >nul 2>nul
if not errorlevel 1 (
  start "" pyw -3 "%~dp0CartoonUpscaler.py"
  exit /b 0
)

py -3 "%~dp0CartoonUpscaler.py"
if errorlevel 1 (
  echo The application exited with an error. See upscaler.log or run DIAGNOSTICS.bat.
  pause
)
exit /b %ERRORLEVEL%
