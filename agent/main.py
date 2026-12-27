from __future__ import annotations

import asyncio
import csv
import json
import os
import shutil
import threading
from collections import deque
from statistics import mean
from urllib.request import urlopen
import socket
import ipaddress
import io
import qrcode
import qrcode.image.svg
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

import psutil
from fastapi import FastAPI, Body, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from action_runner import ActionError, execute_action
from deck_schema import ActionConfig, DeckConfig
from security import PairingManager
from storage import DeckStorage

app = FastAPI(title="PUBG Deck Windows Agent", version="0.4.0")
deck_storage = DeckStorage()
pairing = PairingManager()
PAIR_ATTEMPTS: dict[str, list[float]] = {}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*", "Authorization", "Content-Type"],
)


class PairRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class ActionRequest(BaseModel):
    button_id: str
    action: ActionConfig


def require_pairing(authorization: str | None):
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if not pairing.verify(token):
        raise HTTPException(status_code=401, detail="Dispositivo não pareado. Informe o código exibido no Windows.")


def get_lan_ipv4() -> str:
    """Return the IPv4 address Windows uses to reach the local network."""
    candidates: list[str] = []
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("192.0.2.1", 80))
        candidates.append(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            candidates.append(item[4][0])
    except OSError:
        pass
    for address in candidates:
        try:
            ip = ipaddress.ip_address(address)
            if ip.version == 4 and ip.is_private and not ip.is_loopback:
                return address
        except ValueError:
            continue
    return "127.0.0.1"


def find_presentmon() -> str | None:
    candidates: list[Path] = []
    configured = os.environ.get("PUBGDECK_PRESENTMON")
    if configured:
        candidates.append(Path(configured))
    app_dir = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "PUBGDeck" / "tools"
    candidates.extend(sorted(app_dir.glob("PresentMon-*-x64.exe"), reverse=True))
    candidates.extend(sorted((Path(__file__).parent / "tools").glob("PresentMon-*-x64.exe"), reverse=True))
    candidates.extend([app_dir / "PresentMon.exe", Path(__file__).parent / "tools" / "PresentMon.exe"])
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return shutil.which("PresentMon.exe")


class GamingTelemetry:
    def __init__(self):
        self.lock = threading.RLock()
        self.target = ""
        self.process: subprocess.Popen | None = None
        self.samples: deque[tuple[float, float]] = deque(maxlen=120)
        self.state: dict = {"available": False, "reason": "Aguardando um jogo compatível."}

    def set_target(self, process_name: str | None):
        target = process_name or ""
        with self.lock:
            if target == self.target and self.process is not None and self.process.poll() is None:
                return
            if target == self.target and not target:
                return
            self._stop_locked()
            self.target = target
            self.samples.clear()
            if not target:
                self.state = {"available": False, "reason": "Nenhum jogo em execução."}
                return
            executable = find_presentmon()
            if not executable:
                self.state = {"available": False, "process_name": target, "reason": "PresentMon ainda não foi instalado pelo inicializador do PUBG Deck."}
                return
            try:
                self.process = subprocess.Popen(
                    [executable, "--process_name", target, "--output_stdout",
                     "--no_console_stats", "--v2_metrics", "--terminate_on_proc_exit"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    text=True, encoding="utf-8", errors="replace", bufsize=1,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                threading.Thread(target=self._read_output, args=(self.process, target), daemon=True).start()
                self.state = {"available": False, "process_name": target, "reason": "Iniciando captura de FPS..."}
            except OSError as exc:
                self.process = None
                self.state = {"available": False, "process_name": target, "reason": f"Não foi possível iniciar PresentMon: {exc}"}

    def _stop_locked(self):
        old = self.process
        self.process = None
        if old and old.poll() is None:
            try:
                old.terminate()
            except OSError:
                pass

    def _read_output(self, process: subprocess.Popen, target: str):
        try:
            reader = csv.reader(process.stdout)
            header = None
            for row in reader:
                if not row:
                    continue
                if header is None:
                    header = [item.strip() for item in row]
                    continue
                try:
                    index = header.index("MsBetweenDisplayChange")
                except ValueError:
                    try:
                        index = header.index("MsBetweenPresents")
                    except ValueError:
                        continue
                if index >= len(row):
                    continue
                try:
                    frame_ms = float(row[index].strip())
                except (ValueError, TypeError):
                    continue
                if not 0.1 <= frame_ms <= 1000:
                    continue
                with self.lock:
                    if self.target != target:
                        return
                    self.samples.append((1000.0 / frame_ms, frame_ms))
                    fps = mean(sample[0] for sample in self.samples)
                    frametime = mean(sample[1] for sample in self.samples)
                    self.state = {"available": True, "process_name": target, "fps": fps, "frametime_ms": frametime}
        except (OSError, ValueError):
            pass
        finally:
            with self.lock:
                if self.target == target and process.poll() is not None and not self.samples:
                    self.state = {"available": False, "process_name": target,
                                  "reason": "PresentMon não conseguiu capturar este jogo. Verifique a permissão Performance Log Users do Windows."}

    def snapshot(self) -> dict:
        with self.lock:
            if self.process and self.process.poll() is not None and not self.samples:
                self.state = {"available": False, "process_name": self.target,
                              "reason": "Captura indisponível. O Windows pode exigir a permissão Performance Log Users."}
            return dict(self.state)


gaming_telemetry = GamingTelemetry()
NETWORK_PREVIOUS: tuple[float, int, int] | None = None


def read_lhm_sensors() -> list[dict]:
    """Read optional LibreHardwareMonitor local JSON endpoint."""
    try:
        with urlopen("http://127.0.0.1:8085/data.json", timeout=0.35) as response:
            tree = json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception:
        return []

    sensors: list[dict] = []

    def walk(node, parents=()):
        if isinstance(node, dict):
            label = str(node.get("Text") or node.get("Name") or "")
            path = parents + ((label,) if label else ())
            raw = node.get("Value")
            if raw is not None:
                text_value = str(raw).strip()
                cleaned = text_value.replace(",", ".").replace("°C", "").replace("MHz", "").replace("RPM", "").replace("W", "").replace("%", "").strip()
                try:
                    value = float(cleaned)
                    sensors.append({"name": label, "hardware": " / ".join(parents), "value": value,
                                    "raw": text_value, "sensor_type": str(node.get("Type") or node.get("SensorType") or "")})
                except ValueError:
                    pass
            for child in node.get("Children", []) or []:
                walk(child, path)
        elif isinstance(node, list):
            for child in node:
                walk(child, parents)

    walk(tree)
    return sensors


def get_metrics() -> dict:
    global NETWORK_PREVIOUS
    memory = psutil.virtual_memory()
    gpu = {"available": False, "reason": "nvidia-smi não encontrado ou GPU NVIDIA indisponível"}
    temperatures = {"available": False, "reason": "Sensor de temperatura ainda não integrado"}
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=1.5, check=True,
        )
        values = [part.strip() for part in result.stdout.splitlines()[0].split(",")]
        gpu = {
            "available": True, "name": values[0],
            "usage_percent": float(values[1]), "temperature_c": float(values[2]),
            "memory_used_mb": float(values[3]), "memory_total_mb": float(values[4]),
        }
        temperatures = {"available": True, "gpu_c": float(values[2])}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        pass
    sensors = read_lhm_sensors()
    cpu_temp = next((item["value"] for item in sensors
                     if "temp" in (item["name"] + item["sensor_type"]).lower()
                     and any(tag in item["hardware"].lower() for tag in ("cpu", "processor", "ryzen", "intel core"))), None)
    gpu_temp = next((item["value"] for item in sensors
                     if "temp" in (item["name"] + item["sensor_type"]).lower()
                     and any(tag in item["hardware"].lower() for tag in ("gpu", "graphics", "nvidia", "radeon", "amd"))), None)
    if cpu_temp is not None:
        temperatures["cpu_c"] = cpu_temp
    if gpu_temp is not None and not gpu.get("available"):
        temperatures["gpu_c"] = gpu_temp
        temperatures["available"] = True
    gaming_process = None
    known_games = {
        "tslgame.exe", "pubg.exe", "cs2.exe", "valorant-win64-shipping.exe",
        "fortniteclient-win64-shipping.exe", "r5apex.exe", "overwatch.exe",
        "gta5.exe", "minecraft.exe", "rocketleague.exe", "eldenring.exe",
        "dota2.exe", "league of legends.exe", "rainbow six.exe",
    }
    for proc in psutil.process_iter(["name", "exe"]):
        try:
            name = proc.info.get("name")
            path = (proc.info.get("exe") or "").lower()
            if name and (name.lower() in known_games or "steamapps\\common" in path or "\\epic games\\" in path):
                gaming_process = name
                break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    gaming_telemetry.set_target(gaming_process)
    disk = psutil.disk_usage(str(Path.home().anchor or "/"))
    net = psutil.net_io_counters()
    now_mono = time.monotonic()
    network = {"download_bytes_sec": 0.0, "upload_bytes_sec": 0.0}
    if NETWORK_PREVIOUS:
        previous_time, previous_recv, previous_sent = NETWORK_PREVIOUS
        elapsed = max(0.001, now_mono - previous_time)
        network = {"download_bytes_sec": max(0.0, (net.bytes_recv - previous_recv) / elapsed),
                   "upload_bytes_sec": max(0.0, (net.bytes_sent - previous_sent) / elapsed)}
    NETWORK_PREVIOUS = (now_mono, net.bytes_recv, net.bytes_sent)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "cpu": {"usage_percent": psutil.cpu_percent(interval=None), "temperature_c": cpu_temp},
        "memory": {
            "total_bytes": memory.total, "used_bytes": memory.used,
            "available_bytes": memory.available, "usage_percent": memory.percent,
        },
        "gpu": gpu,
        "temperatures": temperatures,
        "sensors": sensors,
        "disk": {"total_bytes": disk.total, "used_bytes": disk.used, "free_bytes": disk.free, "usage_percent": disk.percent},
        "network": network,
        "gaming": gaming_telemetry.snapshot(),
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "pubg-deck-agent", "version": app.version,
            "deck_revision": deck_storage.load().revision}


@app.post("/api/v1/pair")
def pair_device(request: PairRequest, http_request: Request) -> dict:
    client_ip = http_request.client.host if http_request.client else "unknown"
    now = time.monotonic()
    recent = [stamp for stamp in PAIR_ATTEMPTS.get(client_ip, []) if now - stamp < 60]
    if len(recent) >= 5:
        raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde um minuto e tente novamente.")
    recent.append(now)
    PAIR_ATTEMPTS[client_ip] = recent
    token = pairing.pair(request.code)
    if not token:
        raise HTTPException(status_code=403, detail="Código de pareamento incorreto.")
    PAIR_ATTEMPTS.pop(client_ip, None)
    return {"token": token, "host": socket.gethostname()}


@app.get("/api/v1/discovery")
def discovery() -> dict:
    ip = get_lan_ipv4()
    return {
        "service": "PUBG Deck",
        "host": socket.gethostname(),
        "ip": ip,
        "port": 8765,
        "pairing_code": pairing.code,
        "pairing_uri": f"pubgdeck://pair?host={ip}&port=8765&code={pairing.code}",
    }


@app.get("/api/v1/metrics")
def metrics(authorization: str | None = Header(default=None)) -> dict:
    require_pairing(authorization)
    return get_metrics()


@app.get("/api/v1/deck", response_model=DeckConfig)
def published_deck(authorization: str | None = Header(default=None)) -> DeckConfig:
    require_pairing(authorization)
    return deck_storage.load()


@app.get("/api/v1/processes")
def running_processes(authorization: str | None = Header(default=None)) -> dict:
    require_pairing(authorization)
    processes = {}
    game_names = {
        "tslgame.exe", "pubg.exe", "cs2.exe", "valorant-win64-shipping.exe",
        "fortniteclient-win64-shipping.exe", "r5apex.exe", "overwatch.exe",
        "gta5.exe", "minecraft.exe", "rocketleague.exe", "eldenring.exe",
        "dota2.exe", "league of legends.exe", "rainbow six.exe",
    }
    for proc in psutil.process_iter(["name", "exe"]):
        try:
            name = proc.info.get("name")
            if not name or not name.lower().endswith(".exe"):
                continue
            path = proc.info.get("exe") or ""
            key = name.lower()
            processes[key] = {
                "name": name,
                "path": path,
                "is_game": key in game_names or "steamapps\\common" in path.lower()
                           or "\\epic games\\" in path.lower(),
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    items = sorted(processes.values(), key=lambda item: item["name"].lower())
    return {"processes": items, "games": [item for item in items if item["is_game"]]}


@app.get("/api/v1/actions")
def available_actions(authorization: str | None = Header(default=None)) -> dict:
    require_pairing(authorization)
    return {"actions": [
        {"type": "open_app", "label": "Abrir aplicativo", "parameters": ["path"]},
        {"type": "open_url", "label": "Abrir endereço", "parameters": ["url"]},
        {"type": "keyboard_shortcut", "label": "Atalho de teclado", "parameters": ["keys"]},
        {"type": "system_volume", "label": "Ajustar volume geral", "parameters": ["direction", "step"]},
        {"type": "app_volume", "label": "Volume de aplicativo", "parameters": ["process", "level"]},
        {"type": "media_play_pause", "label": "Reproduzir / pausar", "parameters": []},
        {"type": "media_next", "label": "Próxima faixa", "parameters": []},
        {"type": "media_previous", "label": "Faixa anterior", "parameters": []},
        {"type": "show_desktop", "label": "Mostrar área de trabalho", "parameters": []},
        {"type": "lock_workstation", "label": "Bloquear Windows", "parameters": []},
        {"type": "launch_task_manager", "label": "Abrir Gerenciador de Tarefas", "parameters": []},
        {"type": "navigate_page", "label": "Abrir página do deck", "parameters": ["page_id"]},
        {"type": "open_windows_settings", "label": "Configurações do Windows", "parameters": []},
        {"type": "open_sound_settings", "label": "Configurações de som", "parameters": []},
        {"type": "open_display_settings", "label": "Configurações de tela", "parameters": []},
        {"type": "open_network_settings", "label": "Configurações de rede", "parameters": []},
        {"type": "open_bluetooth_settings", "label": "Bluetooth", "parameters": []},
        {"type": "open_explorer", "label": "Explorador de arquivos", "parameters": []},
        {"type": "open_downloads", "label": "Downloads", "parameters": []},
        {"type": "open_documents", "label": "Documentos", "parameters": []},
        {"type": "open_calculator", "label": "Calculadora", "parameters": []},
        {"type": "open_notepad", "label": "Bloco de Notas", "parameters": []},
        {"type": "launch_snipping_tool", "label": "Ferramenta de Captura", "parameters": []},
        {"type": "minimize_all", "label": "Minimizar tudo", "parameters": []},
        {"type": "task_view", "label": "Visão de tarefas", "parameters": []},
        {"type": "switch_window", "label": "Alternar janela", "parameters": []},
        {"type": "browser_new_tab", "label": "Nova aba", "parameters": []},
        {"type": "browser_close_tab", "label": "Fechar aba", "parameters": []},
        {"type": "browser_refresh", "label": "Atualizar página", "parameters": []},
        {"type": "take_screenshot", "label": "Captura de tela", "parameters": []},
        {"type": "launch_steam_game", "label": "Abrir jogo Steam", "parameters": ["game_id"]},
    ]}


@app.post("/api/v1/actions/execute")
def run_action(request: ActionRequest, authorization: str | None = Header(default=None)) -> dict:
    require_pairing(authorization)
    config = deck_storage.load()
    known = {
        button.id: button
        for profile in config.profiles
        for page in profile.pages
        for button in page.buttons
    }
    button = known.get(request.button_id)
    if not button or not button.enabled:
        raise HTTPException(status_code=404, detail="Botão não encontrado ou desativado no layout do Windows.")
    if button.action.model_dump() != request.action.model_dump():
        raise HTTPException(status_code=409, detail="A ação recebida não corresponde à configuração salva no Windows.")
    try:
        return execute_action(button.action)
    except ActionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Falha ao executar ação: {type(exc).__name__}") from exc



@app.websocket("/ws")
async def deck_websocket(websocket: WebSocket):
    """Persistent low-latency channel for paired mobile controllers."""
    token = websocket.query_params.get("token", "")
    if not pairing.verify(token):
        await websocket.close(code=4401, reason="Dispositivo não pareado")
        return
    await websocket.accept()
    await websocket.send_json({"type": "ready", "host": socket.gethostname()})
    try:
        while True:
            message = await websocket.receive_json()
            if message.get("type") != "execute":
                await websocket.send_json({"type": "error", "request_id": message.get("request_id"), "detail": "Comando desconhecido."})
                continue
            request_id = str(message.get("request_id", ""))
            button_id = str(message.get("button_id", ""))
            action_data = message.get("action")
            if not request_id or not button_id or not isinstance(action_data, dict):
                await websocket.send_json({"type": "error", "request_id": request_id, "detail": "Solicitação inválida."})
                continue
            config = deck_storage.load()
            known = {
                button.id: button
                for profile in config.profiles
                for page in profile.pages
                for button in page.buttons
            }
            button = known.get(button_id)
            if not button or not button.enabled:
                await websocket.send_json({"type": "error", "request_id": request_id, "detail": "Botão não encontrado ou desativado."})
                continue
            if button.action.model_dump() != action_data:
                await websocket.send_json({"type": "error", "request_id": request_id, "detail": "A ação não corresponde à configuração salva no Windows."})
                continue
            try:
                result = await asyncio.to_thread(execute_action, button.action)
                await websocket.send_json({"type": "result", "request_id": request_id, "result": result})
            except ActionError as exc:
                await websocket.send_json({"type": "error", "request_id": request_id, "detail": str(exc)})
            except Exception as exc:
                await websocket.send_json({"type": "error", "request_id": request_id, "detail": f"Falha ao executar ação: {type(exc).__name__}"})
    except WebSocketDisconnect:
        pass



EDITOR_FILE = Path(__file__).parent / "editor.html"


def require_local_editor(request: Request):
    client = request.client.host if request.client else ""
    origin = request.headers.get("origin", "")
    host = request.headers.get("host", "")
    allowed_origins = {"http://127.0.0.1:8765", "http://localhost:8765"}
    allowed_hosts = {"127.0.0.1:8765", "localhost:8765"}
    if client not in {"127.0.0.1", "::1", "localhost"} or host not in allowed_hosts:
        raise HTTPException(status_code=403, detail="O editor só pode ser administrado neste computador.")
    if origin and origin not in allowed_origins:
        raise HTTPException(status_code=403, detail="Origem não autorizada para editar a configuração local.")


@app.get("/", response_class=HTMLResponse)
@app.get("/editor", response_class=HTMLResponse)
def local_editor():
    if not EDITOR_FILE.exists():
        raise HTTPException(status_code=500, detail="Arquivo do editor local não encontrado.")
    return EDITOR_FILE.read_text(encoding="utf-8")


@app.get("/api/editor/pairing-qr.svg")
def editor_pairing_qr(request: Request):
    require_local_editor(request)
    ip = get_lan_ipv4()
    payload = f"pubgdeck://pair?host={ip}&port=8765&code={pairing.code}"
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    image = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    stream = io.BytesIO()
    image.save(stream)
    return Response(content=stream.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@app.get("/api/editor/config")
def editor_config(request: Request):
    require_local_editor(request)
    return deck_storage.load()


@app.put("/api/editor/config")
def update_editor_config(config: DeckConfig, request: Request):
    require_local_editor(request)
    return deck_storage.save(config)


@app.get("/api/editor/status")
def editor_status(request: Request):
    require_local_editor(request)
    ip = get_lan_ipv4()
    return {"status": "ok", "pairing_pin": pairing.code, "ip": ip, "port": 8765,
            "pairing_uri": f"pubgdeck://pair?host={ip}&port=8765&code={pairing.code}",
            "revision": deck_storage.load().revision}


@app.get("/api/editor/startup")
def get_startup_setting(request: Request):
    require_local_editor(request)
    if os.name != "nt":
        return {"enabled": False, "supported": False}
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "PUBGDeck")
        return {"enabled": bool(value), "supported": True}
    except FileNotFoundError:
        return {"enabled": False, "supported": True}


@app.post("/api/editor/startup")
def set_startup_setting(request: Request, payload: dict = Body(...)):
    require_local_editor(request)
    if os.name != "nt":
        raise HTTPException(status_code=501, detail="Inicialização automática disponível somente no Windows.")
    import winreg
    enabled = bool(payload.get("enabled", False))
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_data = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    startup_script = app_data / "PUBGDeck" / "StartPUBGDeck.vbs"
    if enabled:
        root = Path(__file__).resolve().parent.parent
        python_exe = root / "agent" / ".venv" / "Scripts" / "python.exe"
        if not python_exe.exists():
            raise HTTPException(status_code=409, detail="Execute o inicializador do PUBG Deck pelo menos uma vez antes de ativar a inicialização automática.")
        edge_candidates = [
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe",
        ]
        edge_exe = next((candidate for candidate in edge_candidates if candidate.exists()), None)
        agent_dir = root / "agent"
        def vbs_quote(value: str) -> str:
            return '"' + value.replace('"', '""') + '"'
        lines = [
            'Set shell = CreateObject("WScript.Shell")',
            'shell.CurrentDirectory = ' + vbs_quote(str(agent_dir)),
            'shell.Run ' + vbs_quote(str(python_exe)) + ' & " -m uvicorn main:app --host 0.0.0.0 --port 8765", 0, False',
            'WScript.Sleep 2500',
            ('shell.Run ' + vbs_quote(str(edge_exe)) + ' & " --app=http://127.0.0.1:8765/editor", 1, False'
             if edge_exe else 'shell.Run "explorer.exe http://127.0.0.1:8765/editor", 1, False'),
        ]
        startup_script.parent.mkdir(parents=True, exist_ok=True)
        startup_script.write_text("\r\n".join(lines), encoding="utf-8")
        command = 'wscript.exe "' + str(startup_script) + '"'
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "PUBGDeck", 0, winreg.REG_SZ, command)
    else:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            try:
                winreg.DeleteValue(key, "PUBGDeck")
            except FileNotFoundError:
                pass
        try:
            startup_script.unlink(missing_ok=True)
        except OSError:
            pass
    return {"enabled": enabled, "supported": True}
