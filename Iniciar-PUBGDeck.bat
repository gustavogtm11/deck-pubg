@echo off
setlocal
cd /d "%~dp0agent"

REM PUBG Deck uses the latest stable Python 3.15 line.
py -3.15 --version >nul 2>&1
if errorlevel 1 (
  echo [PUBG Deck] Python 3.15 nao encontrado. Instalando a versao atual...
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

if not exist ".venv\Scripts\python.exe" (
  echo [PUBG Deck] Criando ambiente local com Python 3.15...
  py -3.15 -m venv .venv
  if errorlevel 1 (
    echo Falha ao criar o ambiente Python.
    pause
    exit /b 1
  )
)

echo [PUBG Deck] Atualizando ferramentas e dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Falha ao instalar dependencias no Python 3.15.
  echo Verifique a conexao com a internet e tente novamente.
  pause
  exit /b 1
)

echo [PUBG Deck] Iniciando servidor local...
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8765/editor"
".venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8765
pause
