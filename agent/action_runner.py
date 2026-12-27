"""Allow-listed Windows actions. Never accepts arbitrary shell commands."""
from __future__ import annotations

import os
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

from deck_schema import ActionConfig


class ActionError(ValueError):
    pass


def _need_windows():
    if os.name != "nt":
        raise ActionError("A execução de ações só está disponível no Windows.")


def execute_action(action: ActionConfig) -> dict:
    kind, params = action.type, action.parameters

    if kind == "none":
        return {"ok": True, "message": "Botão sem ação."}

    if kind == "open_app":
        _need_windows()
        raw = str(params.get("path", "")).strip()
        if not raw:
            raise ActionError("Configure o caminho do aplicativo no editor Windows.")
        path = Path(raw).expanduser()
        if not path.is_file() or path.suffix.lower() not in {".exe", ".lnk", ".bat", ".cmd"}:
            raise ActionError("Informe um arquivo executável ou atalho existente.")
        os.startfile(str(path))
        return {"ok": True, "message": "Aplicativo iniciado."}

    if kind == "launch_steam_game":
        _need_windows()
        game_id = str(params.get("game_id", "")).strip()
        if not game_id.isdigit() or not 1 <= len(game_id) <= 10:
            raise ActionError("Identificador Steam inválido.")
        os.startfile("steam://run/" + game_id)
        return {"ok": True, "message": "Solicitação enviada ao Steam."}

    if kind == "open_url":
        raw = str(params.get("url", "")).strip()
        parsed = urlparse(raw)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ActionError("O endereço precisa começar com http:// ou https://.")
        webbrowser.open(raw)
        return {"ok": True, "message": "Endereço aberto no PC."}

    if kind == "keyboard_shortcut":
        _need_windows()
        allowed = {
            "CTRL", "ALT", "SHIFT", "WIN", "ENTER", "ESC", "TAB", "SPACE",
            "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10",
            "F11", "F12", "UP", "DOWN", "LEFT", "RIGHT", "HOME", "END",
            "PGUP", "PGDN", "DELETE", "BACKSPACE", "PRTSC", "A", "B", "C",
            "D", "E", "G", "I", "L", "M", "N", "P", "R", "S", "T", "V", "W", "X", "Z",
        }
        keys = params.get("keys", [])
        if not isinstance(keys, list) or not 1 <= len(keys) <= 4:
            raise ActionError("Configure de 1 a 4 teclas permitidas.")
        normalized = [str(key).upper() for key in keys]
        if any(key not in allowed for key in normalized):
            raise ActionError("O atalho contém tecla não permitida.")
        import pyautogui
        aliases = {"prtsc": "printscreen", "pgup": "pageup", "pgdn": "pagedown"}
        pyautogui.hotkey(*[aliases.get(key.lower(), key.lower()) for key in normalized])
        return {"ok": True, "message": "Atalho enviado."}

    if kind == "app_volume":
        _need_windows()
        process_name = str(params.get("process", "")).strip().lower()
        try:
            level = float(params.get("level", -1))
        except (TypeError, ValueError):
            raise ActionError("Informe um volume numérico entre 0 e 100.")
        if not process_name or Path(process_name).name != process_name or not process_name.endswith(".exe"):
            raise ActionError("Informe o nome do processo, por exemplo chrome.exe.")
        if not 0 <= level <= 100:
            raise ActionError("O volume do aplicativo precisa ficar entre 0 e 100.")
        from pycaw.pycaw import AudioUtilities
        matched = 0
        for session in AudioUtilities.GetAllSessions():
            process = session.Process
            if process and process.name().lower() == process_name:
                session.SimpleAudioVolume.SetMasterVolume(level / 100.0, None)
                matched += 1
        if not matched:
            raise ActionError("O aplicativo não possui uma sessão de áudio ativa.")
        return {"ok": True, "message": f"Volume de {process_name} ajustado para {level:.0f}%."}

    if kind == "system_volume":
        _need_windows()
        direction = str(params.get("direction", "up")).lower()
        try:
            step = int(params.get("step", 1))
        except (TypeError, ValueError):
            raise ActionError("O passo do volume precisa ser um número inteiro.")
        if direction not in {"up", "down", "mute"} or not 1 <= step <= 20:
            raise ActionError("Configuração de volume inválida.")
        import ctypes
        key = {"up": 0xAF, "down": 0xAE, "mute": 0xAD}[direction]
        for _ in range(1 if direction == "mute" else step):
            ctypes.windll.user32.keybd_event(key, 0, 0, 0)
            ctypes.windll.user32.keybd_event(key, 0, 2, 0)
        return {"ok": True, "message": "Volume ajustado."}

    if kind in {"media_play_pause", "media_next", "media_previous"}:
        _need_windows()
        import ctypes
        key = {"media_play_pause": 0xB3, "media_next": 0xB0, "media_previous": 0xB1}[kind]
        ctypes.windll.user32.keybd_event(key, 0, 0, 0)
        ctypes.windll.user32.keybd_event(key, 0, 2, 0)
        return {"ok": True, "message": "Comando de mídia enviado."}

    if kind == "show_desktop":
        _need_windows()
        import pyautogui
        pyautogui.hotkey("win", "d")
        return {"ok": True, "message": "Área de trabalho exibida."}

    if kind == "lock_workstation":
        _need_windows()
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        return {"ok": True, "message": "Estação bloqueada."}

    if kind == "launch_task_manager":
        _need_windows()
        subprocess.Popen(["taskmgr.exe"], close_fds=True)
        return {"ok": True, "message": "Gerenciador de Tarefas aberto."}

    if kind == "navigate_page":
        return {"ok": True, "message": "Navegação de página controlada pelo aplicativo Android."}

    if kind in {"open_windows_settings", "open_sound_settings", "open_display_settings", "open_network_settings", "open_bluetooth_settings"}:
        _need_windows()
        targets = {
            "open_windows_settings": "ms-settings:",
            "open_sound_settings": "ms-settings:sound",
            "open_display_settings": "ms-settings:display",
            "open_network_settings": "ms-settings:network",
            "open_bluetooth_settings": "ms-settings:bluetooth",
        }
        os.startfile(targets[kind])
        return {"ok": True, "message": "Configurações do Windows abertas."}

    if kind in {"open_explorer", "open_calculator", "open_notepad", "launch_snipping_tool"}:
        _need_windows()
        programs = {
            "open_explorer": ["explorer.exe"],
            "open_calculator": ["calc.exe"],
            "open_notepad": ["notepad.exe"],
            "launch_snipping_tool": ["snippingtool.exe"],
        }
        subprocess.Popen(programs[kind], close_fds=True)
        return {"ok": True, "message": "Aplicativo aberto."}

    if kind in {"open_downloads", "open_documents"}:
        _need_windows()
        folder = Path.home() / ("Downloads" if kind == "open_downloads" else "Documents")
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(str(folder))
        return {"ok": True, "message": "Pasta aberta."}

    if kind in {"minimize_all", "task_view", "switch_window", "browser_new_tab", "browser_close_tab", "browser_refresh"}:
        _need_windows()
        import pyautogui
        shortcuts = {
            "minimize_all": ("win", "m"),
            "task_view": ("win", "tab"),
            "switch_window": ("alt", "tab"),
            "browser_new_tab": ("ctrl", "t"),
            "browser_close_tab": ("ctrl", "w"),
            "browser_refresh": ("f5",),
        }
        pyautogui.hotkey(*shortcuts[kind])
        return {"ok": True, "message": "Atalho enviado ao Windows."}

    if kind == "take_screenshot":
        _need_windows()
        from datetime import datetime
        import pyautogui
        folder = Path.home() / "Pictures" / "PUBGDeck"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / ("Captura-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".png")
        pyautogui.screenshot().save(target)
        return {"ok": True, "message": "Captura salva em " + str(target)}

    raise ActionError("Ação desconhecida ou não permitida.")
