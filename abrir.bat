@echo off
cd /d "%~dp0"
echo Iniciando Photo Culler...
echo.
python gui.py
if errorlevel 1 (
    echo.
    echo ================================================
    echo   Erro ao iniciar. Detalhes acima.
    echo ================================================
    pause
)
