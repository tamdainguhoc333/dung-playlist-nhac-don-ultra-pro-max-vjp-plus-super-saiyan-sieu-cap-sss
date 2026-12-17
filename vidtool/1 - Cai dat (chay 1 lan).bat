@echo off
title Cai dat cong cu dung video (chay 1 lan)
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links;%LOCALAPPDATA%\Programs\Python\Launcher;%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts"
where py >nul 2>nul || (
  echo ==^> Dang cai Python 3.12 ...
  winget install --id Python.Python.3.12 -e --silent --accept-source-agreements --accept-package-agreements
)
where ffmpeg >nul 2>nul || (
  echo ==^> Dang cai FFmpeg ...
  winget install --id Gyan.FFmpeg -e --silent --accept-source-agreements --accept-package-agreements
)
where py >nul 2>nul || (
  echo Chua thay Python. Hay dong cua so nay roi chay lai file nay.
  pause
  exit /b 1
)
echo ==^> Dang cai thu vien Python: pillow, numpy, librosa, onnxruntime, opencv ...
py -3 -m pip install --upgrade pip pillow numpy librosa onnxruntime opencv-python-headless
if errorlevel 1 (
  echo Loi khi cai thu vien. Chup man hinh gui AI.
  pause
  exit /b 1
)
echo.
echo XONG. Lan sau chi can dung "2 - Phan tich nhac.bat" va "3 - Tao khung hinh.bat".
pause
