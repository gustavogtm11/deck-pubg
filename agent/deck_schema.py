"""Validated data model for user-editable deck layouts.

Windows owns and edits the configuration. Android receives a read-only
snapshot and renders it responsively for phones and tablets.
"""
from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def new_id() -> str:
    return str(uuid4())


ActionType = Literal[
    "none", "open_app", "open_url", "keyboard_shortcut",
    "app_volume", "system_volume", "media_play_pause", "media_next",
    "media_previous", "show_desktop", "lock_workstation",
    "launch_task_manager", "navigate_page", "open_windows_settings", "open_sound_settings", "open_display_settings", "open_network_settings", "open_bluetooth_settings", "open_explorer", "open_downloads", "open_documents", "open_calculator", "open_notepad", "launch_snipping_tool", "minimize_all", "task_view", "switch_window", "browser_new_tab", "browser_close_tab", "browser_refresh", "take_screenshot", "launch_steam_game",
]


class ActionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: ActionType = "none"
    parameters: dict[str, Any] = Field(default_factory=dict)


class ButtonStyle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    background: str = "#252C30"
    foreground: str = "#F3F0E8"
    border: str = "#D9A441"
    border_width: int = Field(default=1, ge=0, le=12)
    radius: int = Field(default=10, ge=0, le=40)
    icon: str | None = None
    image: str | None = None
    font_size: int = Field(default=13, ge=8, le=48)


class DeckButton(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(default_factory=new_id)
    label: str = Field(default="Novo botão", min_length=1, max_length=48)
    # x/y are zero-based grid coordinates, not screen pixels.
    x: int = Field(default=0, ge=0, le=11)
    y: int = Field(default=0, ge=0, le=11)
    width: int = Field(default=1, ge=1, le=12)
    height: int = Field(default=1, ge=1, le=12)
    style: ButtonStyle = Field(default_factory=ButtonStyle)
    action: ActionConfig = Field(default_factory=ActionConfig)
    enabled: bool = True


class DeckPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(default_factory=new_id)
    name: str = Field(default="Página 1", min_length=1, max_length=40)
    # User-configurable in Windows. Android adapts cell sizes and reflows
    # presentation for the available viewport without exposing edit controls.
    columns: int = Field(default=4, ge=1, le=12)
    rows: int = Field(default=3, ge=1, le=12)
    buttons: list[DeckButton] = Field(default_factory=list, max_length=144)

    @model_validator(mode="after")
    def buttons_fit_grid(self) -> "DeckPage":
        for button in self.buttons:
            if button.x + button.width > self.columns:
                raise ValueError(f"Botão '{button.label}' ultrapassa as {self.columns} colunas da página")
            if button.y + button.height > self.rows:
                raise ValueError(f"Botão '{button.label}' ultrapassa as {self.rows} linhas da página")
        return self


class DeckProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(default_factory=new_id)
    name: str = Field(min_length=1, max_length=48)
    description: str = Field(default="", max_length=160)
    icon: str = "gamepad-2"
    pages: list[DeckPage] = Field(default_factory=list, max_length=32)


class DeckConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: int = 1
    revision: int = Field(default=1, ge=1)
    active_profile_id: str
    theme: str = "pubg"
    profiles: list[DeckProfile] = Field(min_length=1, max_length=32)

    @field_validator("theme")
    @classmethod
    def supported_theme(cls, value: str) -> str:
        allowed = {"pubg", "cyber", "toxic", "violet", "light"}
        if value not in allowed:
            raise ValueError(f"Tema inválido. Opções: {', '.join(sorted(allowed))}")
        return value


def starter_config() -> DeckConfig:
    pubg_page = DeckPage(
        name="Combate", columns=4, rows=3,
        buttons=[
            DeckButton(label="ABRIR PUBG", x=0, y=0, width=2, height=1,
                       style=ButtonStyle(background="#49351E", border="#D9A441", icon="gamepad-2"),
                       action=ActionConfig(type="launch_steam_game", parameters={"game_id": "578080"})),
            DeckButton(label="VOLUME -", x=2, y=0, style=ButtonStyle(icon="volume-1"),
                       action=ActionConfig(type="system_volume", parameters={"direction": "down", "step": 5})),
            DeckButton(label="VOLUME +", x=3, y=0, style=ButtonStyle(icon="volume-2"),
                       action=ActionConfig(type="system_volume", parameters={"direction": "up", "step": 5})),
            DeckButton(label="CAPTURA", x=0, y=1, style=ButtonStyle(icon="camera"),
                       action=ActionConfig(type="keyboard_shortcut", parameters={"keys": ["WIN", "ALT", "PRTSC"]})),
            DeckButton(label="GERENCIADOR", x=1, y=1, width=2, style=ButtonStyle(icon="activity"),
                       action=ActionConfig(type="launch_task_manager")),
            DeckButton(label="MOSTRAR ÁREA", x=3, y=1, style=ButtonStyle(icon="monitor"),
                       action=ActionConfig(type="show_desktop")),
        ],
    )
    general_page = DeckPage(name="Geral", columns=4, rows=3, buttons=[
        DeckButton(label="PAUSAR MÍDIA", style=ButtonStyle(icon="play"),
                   action=ActionConfig(type="media_play_pause")),
        DeckButton(label="PRÓXIMA FAIXA", x=1, style=ButtonStyle(icon="skip-forward"),
                   action=ActionConfig(type="media_next")),
        DeckButton(label="BLOQUEAR PC", x=2, style=ButtonStyle(icon="lock"),
                   action=ActionConfig(type="lock_workstation")),
    ])
    pubg = DeckProfile(name="PUBG", description="Perfil tático inicial", pages=[pubg_page])
    general = DeckProfile(name="Geral", description="Atalhos do Windows e mídia", pages=[general_page])
    return DeckConfig(active_profile_id=pubg.id, profiles=[pubg, general])
