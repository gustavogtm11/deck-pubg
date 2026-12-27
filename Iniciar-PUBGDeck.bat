@echo off
setlocal EnableExtensions
cd /d "%~dp0agent"

REM PUBG Deck requires Python 3.15. Recreate old virtual environments automatically.
echo [PUBG Deck] Verificando Python 3.15...
py -3.15 --version >nul 2>&1
if errorlevel 1 (
  echo [PUBG Deck] Python 3.15 nao encontrado. Tentando instalar...
  where winget >nul 2>&1
  if errorlevel 1 (
    echo O Windows Package Manager nao foi encontrado.
    echo Instale Python 3.15 pelo site oficial: https://www.python.org/downloads/
    pause
    exit /b 1
  )
  winget install --id Python.Python.3.15 -e --scope user --silent --accept-package-agreements --accept-source-agreements
  if errorlevel 1 (
    echo Nao foi possivel instalar Python 3.15 automaticamente.
    echo Instale pelo site oficial: https://www.python.org/downloads/
    pause
    exit /b 1
  )
)

REM Detect the interpreter inside an existing venv. Old packages may have Python 3.12 here.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,15) else 1)"
  if errorlevel 1 (
    echo [PUBG Deck] Ambiente antigo detectado. Recriando com Python 3.15...
    rmdir /s /q .venv
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo [PUBG Deck] Criando ambiente virtual com Python 3.15...
  py -3.15 -m venv .venv
  if errorlevel 1 (
    echo Falha ao criar o ambiente Python 3.15.
    pause
    exit /b 1
  )
)

".venv\Scripts\python.exe" -c "import sys; print('[PUBG Deck] Usando Python', sys.version)"
".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,15) else 1)"
if errorlevel 1 (
  echo ERRO: o ambiente virtual nao esta usando Python 3.15.
  pause
  exit /b 1
)

echo [PUBG Deck] Atualizando pip e instalando dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Falha ao instalar dependencias no Python 3.15.
  echo Verifique a conexao com a internet e tente novamente.
  pause
  exit /b 1
)

REM Allow tablet connections on trusted private Wi-Fi networks.
net session >nul 2>&1
if errorlevel 1 (
  echo [PUBG Deck] Solicitando permissao para liberar a conexao na rede privada...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath 'netsh.exe' -ArgumentList 'advfirewall firewall add rule name=PUBG-Deck-Agent dir=in action=allow protocol=TCP localport=8765 profile=private' -Verb RunAs -Wait"
) else (
  netsh advfirewall firewall add rule name="PUBG-Deck-Agent" dir=in action=allow protocol=TCP localport=8765 profile=private >nul 2>&1
)

echo [PUBG Deck] Iniciando servidor local...
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8765/editor"
".venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8765
pause
