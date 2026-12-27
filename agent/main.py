from __future__ import annotations

import socket
import time
from datetime import datetime, timezone

import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="PUBG Deck Windows Agent", version="0.1.0")

# Local-network companion app. Production pairing/authentication will be added
# before exposing control endpoints. Do not forward this service to the internet.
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
    return {"status": "ok", "service": "pubg-deck-agent"}


@app.get("/api/v1/metrics")
def metrics() -> dict:
    return get_metrics()


@app.websocket("/ws/metrics")
async def metrics_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(get_metrics())
            await websocket.receive_text() if False else None
            # Conservative initial polling interval; configurable later.
            import asyncio
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        return
