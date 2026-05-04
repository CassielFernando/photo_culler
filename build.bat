@echo off
cd /d "%~dp0"
echo ================================================
echo   Photo Culler - Gerando executavel (.exe)
echo ================================================
echo.

python create_icon.py

echo Compilando... (pode levar 2-4 minutos)
echo.

pyinstaller ^
  --onefile ^
  --windowed ^
  --name "PhotoCuller" ^
  --icon "icon.ico" ^
  --add-data "icon.ico;." ^
  --collect-data customtkinter ^
  --collect-all rawpy ^
  --hidden-import PIL.Image ^
  --hidden-import imagehash ^
  --hidden-import cv2 ^
  gui.py

if errorlevel 1 (
    echo.
    echo ERRO ao gerar o executavel.
    pause
    exit /b 1
)

echo.
echo ================================================
echo   Executavel gerado em:
echo   dist\PhotoCuller.exe
echo.
echo   Copie esse arquivo para qualquer lugar
echo   e abra com duplo clique.
echo ================================================
pause
