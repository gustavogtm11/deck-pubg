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

REM Download the official PresentMon CLI for live FPS and frame-time telemetry.
set "PUBGDECK_TOOLS=%LOCALAPPDATA%\PUBGDeck\tools"
if not exist "%PUBGDECK_TOOLS%" mkdir "%PUBGDECK_TOOLS%"
if not exist "%PUBGDECK_TOOLS%\PresentMon-2.6.1-x64.exe" (
  echo [PUBG Deck] Baixando o monitor oficial de FPS PresentMon...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -Uri 'https://github.com/GameTechDev/PresentMon/releases/download/v2.6.1/PresentMon-2.6.1-x64.exe' -OutFile '%PUBGDECK_TOOLS%\PresentMon-2.6.1-x64.exe' -UseBasicParsing; Write-Host 'PresentMon instalado.' } catch { Write-Host 'Nao foi possivel baixar PresentMon. O restante do PUBG Deck continuara funcionando, mas FPS ficara indisponivel.' }"
)

REM Permit tablet access on any Windows network profile, but only from the local subnet.
REM Avoid repeating UAC prompts when the rule already exists.
netsh advfirewall firewall show rule name="PUBG-Deck-Agent-LAN" >nul 2>&1
if errorlevel 1 (
  net session >nul 2>&1
  if errorlevel 1 (
    echo [PUBG Deck] O Windows precisa autorizar a conexao do tablet.
    echo [PUBG Deck] Aceite a janela do UAC que vai aparecer.
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $p = Start-Process -FilePath 'netsh.exe' -ArgumentList 'advfirewall firewall add rule name=PUBG-Deck-Agent-LAN dir=in action=allow protocol=TCP localport=8765 profile=any remoteip=localsubnet' -Verb RunAs -Wait -PassThru; if ($p.ExitCode -ne 0) { exit $p.ExitCode } } catch { Write-Host 'A regra do Firewall nao foi criada. Execute o launcher como Administrador.'; exit 1 }"
    if errorlevel 1 (
      echo ATENCAO: nao foi possivel liberar a porta 8765. Feche e execute este arquivo como Administrador.
      pause
    )
  ) else (
    netsh advfirewall firewall delete rule name="PUBG-Deck-Agent" >nul 2>&1
    netsh advfirewall firewall add rule name="PUBG-Deck-Agent-LAN" dir=in action=allow protocol=TCP localport=8765 profile=any remoteip=localsubnet
    if errorlevel 1 echo ATENCAO: falha ao criar regra do Firewall.
  )
)

REM Allow UDP discovery broadcasts from devices on the local subnet.
netsh advfirewall firewall show rule name="PUBG-Deck-Discovery-UDP" >nul 2>&1
if errorlevel 1 (
  net session >nul 2>&1
  if errorlevel 1 (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $p = Start-Process -FilePath 'netsh.exe' -ArgumentList 'advfirewall firewall add rule name=PUBG-Deck-Discovery-UDP dir=in action=allow protocol=UDP localport=8766 profile=any remoteip=localsubnet' -Verb RunAs -Wait -PassThru; if ($p.ExitCode -ne 0) { exit $p.ExitCode } } catch { exit 1 }"
  ) else (
    netsh advfirewall firewall add rule name="PUBG-Deck-Discovery-UDP" dir=in action=allow protocol=UDP localport=8766 profile=any remoteip=localsubnet
  )
)

echo [PUBG Deck] Iniciando servidor local...
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; $edge = @((Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft\Edge\Application\msedge.exe'), (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe')) | Where-Object { Test-Path $_ } | Select-Object -First 1; if ($edge) { Start-Process -FilePath $edge -ArgumentList '--app=http://127.0.0.1:8765/editor' } else { Start-Process 'http://127.0.0.1:8765/editor' }"
".venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8765
pause
