@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Real-ESRGAN Cartoon Video Upscaler - Setup

set "OUTER=%~dp0"
set "HOME=%OUTER%RealESRGAN_Cartoon_Upscaler"
set "LOG=%HOME%\install.log"
set "PAYLOAD=CartoonUpscaler.py setup.ps1 RUN.bat DIAGNOSTICS.bat README.txt"

echo ======================================================
echo   Real-ESRGAN Cartoon Video Upscaler - Installer
echo ======================================================
echo.

if not exist "%HOME%" mkdir "%HOME%"
if errorlevel 1 (
  echo ERROR: Could not create the application folder:
  echo   %HOME%
  echo Press any key to close this window.
  pause >nul
  exit /b 1
)
> "%LOG%" echo Installer started: %DATE% %TIME%
echo Application folder: %HOME%

rem Copy loose app files into the application folder (first run from a flat package).
set "COPIED=0"
for %%F in (%PAYLOAD%) do (
  if exist "%OUTER%%%F" (
    copy /Y "%OUTER%%%F" "%HOME%\%%F" >nul
    if errorlevel 1 (
      echo ERROR: Could not copy %%F into "%HOME%".
      echo Press any key to close this window.
      pause >nul
      exit /b 1
    )
    set "COPIED=1"
  )
)

if not exist "%HOME%\CartoonUpscaler.py" (
  echo ERROR: CartoonUpscaler.py is missing.
  echo Extract the complete package next to INSTALL.bat and run it again.
  echo Press any key to close this window.
  pause >nul
  exit /b 1
)
if not exist "%HOME%\setup.ps1" (
  echo ERROR: setup.ps1 is missing.
  echo Extract the complete package next to INSTALL.bat and run it again.
  echo Press any key to close this window.
  pause >nul
  exit /b 1
)

where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python Launcher py.exe was not found.
  echo Install Python 3 with Tcl/Tk support, or repair your installation.
  goto :fail
)

rem Use the Python 3 version selected by the Windows Python Launcher.
py -3 --version >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: The Python Launcher could not start Python 3.
  goto :fail
)
py -3 -c "import sys, tkinter; print(sys.executable); print('Tkinter OK')" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: Python 3 starts, but Tkinter is missing or broken.
  echo See install.log for details.
  goto :fail
)

where ffmpeg >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: ffmpeg.exe was not found on PATH.
  goto :fail
)
where ffprobe >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: ffprobe.exe was not found on PATH.
  goto :fail
)

echo Python, Tkinter, FFmpeg and FFprobe checks passed.
echo.
echo Downloading and checking the Real-ESRGAN engine, 2x/4x models and drag-and-drop support...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%HOME%\setup.ps1" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo ERROR: Engine setup failed. Details are in install.log.
  type "%LOG%"
  goto :fail
)

rem Keep the outer folder clean: only INSTALL.bat and the RealESRGAN_Cartoon_Upscaler folder remain.
if "%COPIED%"=="1" (
  for %%F in (%PAYLOAD%) do (
    if exist "%HOME%\%%F" del /Q "%OUTER%%%F" >nul 2>&1
  )
  if exist "%OUTER%__pycache__" rmdir /S /Q "%OUTER%__pycache__" >nul 2>&1
)

echo.
echo Setup complete. Starting the GUI...
echo If the GUI fails, the Python error will appear below.
echo.
cd /d "%HOME%"
py -3 "%HOME%\CartoonUpscaler.py" >> "%LOG%" 2>&1
set "APP_EXIT=%ERRORLEVEL%"
if not "%APP_EXIT%"=="0" (
  echo The GUI exited with error code %APP_EXIT%.
  echo Details are in install.log.
  type "%LOG%"
) else (
  echo The application has closed.
)
echo.
echo Log saved to: "%LOG%"
echo Press any key to close this window.
pause >nul
exit /b %APP_EXIT%

:fail
echo.
echo INSTALLATION DID NOT COMPLETE.
echo Log saved to: "%LOG%"
echo Press any key to close this window.
pause >nul
exit /b 1
