from __future__ import annotations

import asyncio
import socket
from datetime import datetime, timezone

import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from deck_schema import DeckConfig
from storage import DeckStorage

app = FastAPI(title="PUBG Deck Windows Agent", version="0.2.0")
deck_storage = DeckStorage()

# Development CORS for the local Android WebView. The agent must remain on the
# trusted home LAN and must never be port-forwarded to the public internet.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


def get_metrics() -> dict:
    memory = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=None)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "cpu": {"usage_percent": cpu},
        "memory": {
            "total_bytes": memory.total,
            "used_bytes": memory.used,
            "available_bytes": memory.available,
            "usage_percent": memory.percent,
        },
        "gpu": {"available": False, "reason": "GPU sensor integration pending"},
        "temperatures": {"available": False, "reason": "Hardware sensor integration pending"},
    }


@app.get("/health")
def health() -> dict:
    config = deck_storage.load()
    return {
        "status": "ok",
        "service": "pubg-deck-agent",
        "version": app.version,
        "deck_revision": config.revision,
    }


@app.get("/api/v1/metrics")
def metrics() -> dict:
    return get_metrics()


@app.get("/api/v1/deck", response_model=DeckConfig)
def published_deck() -> DeckConfig:
    """Read-only snapshot consumed by the Android deck."""
    return deck_storage.load()


@app.get("/api/v1/actions")
def available_actions() -> dict:
    """Action catalogue shown by the future Windows editor."""
    return {
        "actions": [
            {"type": "open_app", "label": "Abrir aplicativo", "parameters": ["path"]},
            {"type": "open_url", "label": "Abrir endereço", "parameters": ["url"]},
            {"type": "keyboard_shortcut", "label": "Atalho de teclado", "parameters": ["keys"]},
            {"type": "system_volume", "label": "Ajustar volume geral", "parameters": ["direction", "step"]},
            {"type": "media_play_pause", "label": "Reproduzir / pausar", "parameters": []},
            {"type": "media_next", "label": "Próxima faixa", "parameters": []},
            {"type": "media_previous", "label": "Faixa anterior", "parameters": []},
            {"type": "show_desktop", "label": "Mostrar área de trabalho", "parameters": []},
            {"type": "lock_workstation", "label": "Bloquear Windows", "parameters": []},
            {"type": "launch_task_manager", "label": "Abrir Gerenciador de Tarefas", "parameters": []},
            {"type": "navigate_page", "label": "Abrir página do deck", "parameters": ["page_id"]},
        ]
    }


@app.websocket("/ws/metrics")
async def metrics_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(get_metrics())
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return
