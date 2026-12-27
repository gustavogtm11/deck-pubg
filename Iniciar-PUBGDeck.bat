@echo off
setlocal
cd /d "%~dp0agent"
if not exist ".venv\Scripts\python.exe" (
  echo [PUBG Deck] Criando ambiente local...
  py -3.12 -m venv .venv
  if errorlevel 1 (
    echo Python 3.12 nao encontrado. Instale Python 3.12 e marque "Add Python to PATH".
    pause
    exit /b 1
  )
)
echo [PUBG Deck] Preparando dependencias...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Falha ao instalar dependencias.
  pause
  exit /b 1
)
echo [PUBG Deck] Iniciando servidor local...
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8765/editor"
".venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8765
pause
