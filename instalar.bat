@echo off
cd /d "%~dp0"
echo ================================================
echo   Photo Culler - Instalacao de dependencias
echo ================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado.
    echo Instale o Python em https://python.org
    echo e marque a opcao "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

echo Python encontrado:
python --version
echo.

echo [1/3] Atualizando pip...
python -m pip install --upgrade pip --quiet

echo [2/3] Tentando instalar dependencias...
pip install -r requirements.txt --quiet
if not errorlevel 1 goto :sucesso

echo.
echo Falhou com configuracao padrao. Tentando mirror alternativo...
pip install -r requirements.txt --index-url https://pypi.org/simple/ --trusted-host pypi.org --trusted-host files.pythonhosted.org
if not errorlevel 1 goto :sucesso

echo.
echo Tentando sem verificacao SSL...
pip install -r requirements.txt --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org
if not errorlevel 1 goto :sucesso

echo.
echo ================================================
echo   ERRO: Nao foi possivel instalar.
echo.
echo   Possiveis causas:
echo   - Sem acesso a internet
echo   - Firewall ou antivirus bloqueando pip
echo   - Proxy corporativo
echo.
echo   Solucao manual: abra o CMD como administrador e rode:
echo   pip install opencv-python Pillow imagehash mediapipe numpy tqdm customtkinter
echo ================================================
pause
exit /b 1

:sucesso
echo.
echo ================================================
echo   Instalacao concluida com sucesso!
echo   Abra o programa dando duplo clique em:
echo   abrir.bat
echo ================================================
pause
