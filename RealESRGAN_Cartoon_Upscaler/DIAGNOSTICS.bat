@echo off
setlocal
cd /d "%~dp0"
echo ===== Python =====
py -3 --version
py -3 -c "import tkinter; print('Tkinter OK')"
echo.
echo ===== Drag and drop =====
if exist "_vendor\tkinterdnd2" (
  echo tkinterdnd2 installed
) else (
  echo tkinterdnd2 NOT installed - use the Add Videos button in the app
)
echo.
echo ===== FFmpeg =====
where ffmpeg
ffmpeg -version | findstr /B /C:"ffmpeg version"
echo.
echo ===== FFprobe =====
where ffprobe
ffprobe -version | findstr /B /C:"ffprobe version"
echo.
echo ===== NVIDIA =====
nvidia-smi
echo.
echo ===== Real-ESRGAN engine =====
if exist "engine\realesrgan-ncnn-vulkan.exe" (
  "engine\realesrgan-ncnn-vulkan.exe" -h
) else (
  echo Engine not installed. Run INSTALL.bat.
)
echo.
echo ===== AnimeVideo-v3 models =====
if exist "engine\models" (
  dir /b "engine\models\realesr-animevideov3-x2.*" "engine\models\realesr-animevideov3-x4.*"
) else (
  echo Models folder missing. Run INSTALL.bat.
)
echo.
pause
