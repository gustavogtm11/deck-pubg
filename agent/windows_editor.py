"""Desktop editor for the Windows-owned PUBG Deck configuration."""
from __future__ import annotations

import json
import socket
import sys
import threading
from pathlib import Path

from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

from deck_schema import ActionConfig, DeckButton, DeckConfig, DeckPage, DeckProfile, ButtonStyle
from storage import DeckStorage
from security import PairingManager


ACTIONS = [
    ("Sem ação", "none"),
    ("Abrir aplicativo", "open_app"),
    ("Abrir endereço", "open_url"),
    ("Atalho de teclado", "keyboard_shortcut"),
    ("Volume do sistema", "system_volume"),
    ("Volume de aplicativo", "app_volume"),
    ("Reproduzir / pausar mídia", "media_play_pause"),
    ("Próxima faixa", "media_next"),
    ("Faixa anterior", "media_previous"),
    ("Mostrar área de trabalho", "show_desktop"),
    ("Bloquear Windows", "lock_workstation"),
    ("Gerenciador de tarefas", "launch_task_manager"),
    ("Abrir página", "navigate_page"),
]


class DeckCanvas(QWidget):
    selectionChanged = Signal(object)
    buttonMoved = Signal(str, int, int)

    def __init__(self):
        super().__init__()
        self.page: DeckPage | None = None
        self.selected_id: str | None = None
        self.drag_id: str | None = None
        self.drag_origin = QPointF()
        self.drag_cell = (0, 0)
        self.setMinimumSize(520, 390)
        self.setMouseTracking(True)

    def set_page(self, page: DeckPage, selected_id: str | None = None):
        self.page = page
        self.selected_id = selected_id
        self.update()

    def _metrics(self):
        if not self.page:
            return 0, 0, 0, 0, 0
        margin, gap = 18, 10
        cw = (self.width() - 2 * margin - (self.page.columns - 1) * gap) / self.page.columns
        ch = (self.height() - 2 * margin - (self.page.rows - 1) * gap) / self.page.rows
        return margin, gap, cw, ch, min(cw, ch)

    def _rect(self, button: DeckButton) -> QRectF:
        margin, gap, cw, ch, _ = self._metrics()
        return QRectF(
            margin + button.x * (cw + gap),
            margin + button.y * (ch + gap),
            button.width * cw + (button.width - 1) * gap,
            button.height * ch + (button.height - 1) * gap,
        )

    def _cell_at(self, point: QPointF):
        if not self.page:
            return None
        margin, gap, cw, ch, _ = self._metrics()
        x = int((point.x() - margin) // (cw + gap))
        y = int((point.y() - margin) // (ch + gap))
        if x < 0 or y < 0 or x >= self.page.columns or y >= self.page.rows:
            return None
        return x, y

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#11171A"))
        if not self.page:
            return
        margin, gap, cw, ch, _ = self._metrics()
        painter.setPen(QPen(QColor("#303B40"), 1, Qt.PenStyle.DashLine))
        for row in range(self.page.rows):
            for col in range(self.page.columns):
                x = margin + col * (cw + gap)
                y = margin + row * (ch + gap)
                painter.setBrush(QColor("#1A2226"))
                painter.drawRoundedRect(QRectF(x, y, cw, ch), 7, 7)
        for button in self.page.buttons:
            rect = self._rect(button)
            style = button.style
            painter.setPen(QPen(QColor(style.border), max(1, style.border_width)))
            painter.setBrush(QColor(style.background))
            painter.drawRoundedRect(rect, style.radius, style.radius)
            if button.id == self.selected_id:
                painter.setPen(QPen(QColor("#FFFFFF"), 2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect.adjusted(2, 2, -2, -2), style.radius, style.radius)
            painter.setPen(QColor(style.foreground))
            font = QFont("Segoe UI", max(8, min(style.font_size, 20)))
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(rect.adjusted(7, 5, -7, -5), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, button.label)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.page:
            return
        for button in reversed(self.page.buttons):
            if self._rect(button).contains(event.position()):
                self.selected_id = button.id
                self.drag_id = button.id
                self.drag_origin = event.position()
                self.drag_cell = (button.x, button.y)
                self.selectionChanged.emit(button)
                self.update()
                return
        self.selected_id = None
        self.drag_id = None
        self.selectionChanged.emit(None)
        self.update()

    def mouseMoveEvent(self, event):
        if self.drag_id:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if not self.drag_id or not self.page:
            return
        button = next((b for b in self.page.buttons if b.id == self.drag_id), None)
        target = self._cell_at(event.position())
        if button and target:
            nx = max(0, min(target[0], self.page.columns - button.width))
            ny = max(0, min(target[1], self.page.rows - button.height))
            collision = any(
                other.id != button.id
                and nx < other.x + other.width and nx + button.width > other.x
                and ny < other.y + other.height and ny + button.height > other.y
                for other in self.page.buttons
            )
            if not collision:
                self.buttonMoved.emit(button.id, nx, ny)
        self.drag_id = None
        self.update()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PUBG Deck | Editor Windows")
        self.resize(1180, 760)
        self.storage = DeckStorage()
        self.config = self.storage.load()
        self.pairing = PairingManager()
        self.selected_button_id: str | None = None

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(18, 16, 18, 16)
        header = QHBoxLayout()
        title = QLabel("PUBG DECK  /  EDITOR DE CONFIGURAÇÃO")
        title.setStyleSheet("font-size:20px;font-weight:800;color:#E7E3D8")
        header.addWidget(title)
        header.addStretch()
        self.status = QLabel("SALVO NO PC")
        self.status.setStyleSheet("color:#D9A441;font-weight:700")
        header.addWidget(self.status)
        outer.addLayout(header)
        self.pairing_label = QLabel(f"PIN ANDROID: {self.pairing.code}  •  IP: {self.local_ip()}:8765")
        self.pairing_label.setStyleSheet("color:#8FB7A5;font-weight:700;padding:6px")
        outer.addWidget(self.pairing_label)

        selectors = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.page_combo = QComboBox()
        self.profile_combo.currentIndexChanged.connect(self.profile_changed)
        self.page_combo.currentIndexChanged.connect(self.page_changed)
        selectors.addWidget(QLabel("Perfil"))
        selectors.addWidget(self.profile_combo, 2)
        selectors.addWidget(QLabel("Página"))
        selectors.addWidget(self.page_combo, 2)
        self.add_profile_btn = QPushButton("+ Novo perfil")
        self.add_profile_btn.clicked.connect(self.add_profile)
        selectors.addWidget(self.add_profile_btn)
        self.add_page_btn = QPushButton("+ Nova página")
        self.add_page_btn.clicked.connect(self.add_page)
        selectors.addWidget(self.add_page_btn)
        outer.addLayout(selectors)

        body = QHBoxLayout()
        self.canvas = DeckCanvas()
        self.canvas.setStyleSheet("background:#11171A;border:1px solid #354146;border-radius:12px")
        self.canvas.selectionChanged.connect(self.select_button)
        self.canvas.buttonMoved.connect(self.move_button)
        body.addWidget(self.canvas, 3)

        panel_scroll = QScrollArea()
        panel_scroll.setWidgetResizable(True)
        panel_scroll.setMinimumWidth(310)
        panel = QWidget()
        panel.setStyleSheet("color:#E7E3D8")
        form = QFormLayout(panel)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.profile_name_edit = QLineEdit()
        self.profile_name_edit.editingFinished.connect(self.save_profile_properties)
        form.addRow("Nome do perfil", self.profile_name_edit)
        self.theme_combo = QComboBox()
        for label, value in [("PUBG Tactical", "pubg"), ("Cyber Neon", "cyber"), ("Toxic Green", "toxic"), ("Violet Pulse", "violet"), ("Clean Light", "light")]:
            self.theme_combo.addItem(label, value)
        self.theme_combo.currentIndexChanged.connect(self.save_theme)
        form.addRow("Tema do deck", self.theme_combo)
        self.page_name_edit = QLineEdit()
        self.page_name_edit.editingFinished.connect(self.save_page_properties)
        form.addRow("Nome da página", self.page_name_edit)
        self.delete_page_btn = QPushButton("Excluir página")
        self.delete_page_btn.clicked.connect(self.delete_page)
        form.addRow(self.delete_page_btn)
        self.delete_profile_btn = QPushButton("Excluir perfil")
        self.delete_profile_btn.clicked.connect(self.delete_profile)
        form.addRow(self.delete_profile_btn)
        self.columns = self.spin(1, 12)
        self.rows = self.spin(1, 12)
        self.columns.valueChanged.connect(self.grid_changed)
        self.rows.valueChanged.connect(self.grid_changed)
        form.addRow("Colunas", self.columns)
        form.addRow("Linhas", self.rows)
        self.add_button_btn = QPushButton("+ Adicionar botão")
        self.add_button_btn.clicked.connect(self.add_button)
        form.addRow(self.add_button_btn)
        self.label_edit = QLineEdit()
        self.label_edit.editingFinished.connect(self.save_button_properties)
        form.addRow("Texto do botão", self.label_edit)
        self.action_combo = QComboBox()
        for label, value in ACTIONS:
            self.action_combo.addItem(label, value)
        self.action_combo.currentIndexChanged.connect(self.save_button_properties)
        form.addRow("Ação", self.action_combo)
        self.width_spin = self.spin(1, 12)
        self.height_spin = self.spin(1, 12)
        self.width_spin.valueChanged.connect(self.save_button_properties)
        self.height_spin.valueChanged.connect(self.save_button_properties)
        form.addRow("Largura (células)", self.width_spin)
        form.addRow("Altura (células)", self.height_spin)
        self.bg_edit = QLineEdit()
        self.fg_edit = QLineEdit()
        self.border_edit = QLineEdit()
        for field in (self.bg_edit, self.fg_edit, self.border_edit):
            field.editingFinished.connect(self.save_button_properties)
        form.addRow("Cor de fundo", self.bg_edit)
        form.addRow("Cor do texto", self.fg_edit)
        form.addRow("Cor da borda", self.border_edit)
        self.icon_edit = QLineEdit()
        self.image_edit = QLineEdit()
        self.icon_edit.editingFinished.connect(self.save_button_properties)
        self.image_edit.editingFinished.connect(self.save_button_properties)
        form.addRow("Ícone (nome Lucide)", self.icon_edit)
        form.addRow("Imagem (URL acessível no celular)", self.image_edit)
        self.params_edit = QPlainTextEdit()
        self.params_edit.setPlaceholderText('Parâmetros JSON. Ex.: {"path":"C:\\\\Games\\\\..."}')
        self.params_edit.setMaximumHeight(115)
        form.addRow("Parâmetros da ação", self.params_edit)
        self.save_params_btn = QPushButton("Aplicar propriedades")
        self.save_params_btn.clicked.connect(self.save_button_properties)
        form.addRow(self.save_params_btn)
        self.delete_btn = QPushButton("Excluir botão")
        self.delete_btn.clicked.connect(self.delete_button)
        form.addRow(self.delete_btn)
        panel_scroll.setWidget(panel)
        body.addWidget(panel_scroll, 1)
        outer.addLayout(body, 1)

        self.setStyleSheet("""
            QMainWindow { background:#0C1114; }
            QWidget { color:#D8D5CC; font-family:'Segoe UI'; font-size:10pt; }
            QComboBox,QLineEdit,QSpinBox,QPlainTextEdit { background:#1B2428; border:1px solid #3B484D; padding:7px; border-radius:6px; }
            QPushButton { background:#29343A; border:1px solid #56636A; border-radius:7px; padding:9px; font-weight:700; }
            QPushButton:hover { border-color:#D9A441; background:#354148; }
            QLabel { color:#C9C7BE; }
        """)
        self.refresh_profiles()
        self.refresh_page()

        # Start the paired LAN agent alongside the editor.
        threading.Thread(target=self.start_agent, daemon=True).start()

    @staticmethod
    def local_ip():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect(("8.8.8.8", 80))
            address = sock.getsockname()[0]
            sock.close()
            return address
        except OSError:
            return "IP local indisponível"

    @staticmethod
    def spin(minimum, maximum):
        control = QSpinBox()
        control.setRange(minimum, maximum)
        return control

    def start_agent(self):
        try:
            import uvicorn
            uvicorn.run("main:app", host="0.0.0.0", port=8765, log_level="warning")
        except Exception:
            pass

    def current_profile(self):
        pid = self.profile_combo.currentData()
        return next((p for p in self.config.profiles if p.id == pid), None)

    def current_page(self):
        profile = self.current_profile()
        page_id = self.page_combo.currentData()
        return next((p for p in profile.pages if p.id == page_id), None) if profile else None

    def refresh_profiles(self):
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for profile in self.config.profiles:
            self.profile_combo.addItem(profile.name, profile.id)
        idx = self.profile_combo.findData(self.config.active_profile_id)
        self.profile_combo.setCurrentIndex(max(0, idx))
        self.profile_combo.blockSignals(False)
        self.refresh_pages()

    def refresh_pages(self):
        self.page_combo.blockSignals(True)
        self.page_combo.clear()
        profile = self.current_profile()
        if profile:
            for page in profile.pages:
                self.page_combo.addItem(page.name, page.id)
        self.page_combo.blockSignals(False)

    def refresh_page(self):
        page = self.current_page()
        if not page:
            self.canvas.set_page(DeckPage(), None)
            return
        self.columns.blockSignals(True)
        self.rows.blockSignals(True)
        self.columns.setValue(page.columns)
        self.rows.setValue(page.rows)
        self.columns.blockSignals(False)
        self.rows.blockSignals(False)
        self.canvas.set_page(page, self.selected_button_id)
        self.update_properties()

    def profile_changed(self, _index):
        profile = self.current_profile()
        if profile:
            self.config.active_profile_id = profile.id
        self.refresh_pages()
        self.selected_button_id = None
        self.refresh_page()

    def page_changed(self, _index):
        self.selected_button_id = None
        self.refresh_page()

    def persist(self):
        try:
            self.config = self.storage.save(DeckConfig.model_validate(self.config.model_dump()))
            self.status.setText(f"SALVO  •  REVISÃO {self.config.revision}")
        except Exception as exc:
            QMessageBox.warning(self, "Não foi possível salvar", str(exc))

    def grid_changed(self, _value):
        page = self.current_page()
        if not page:
            return
        cols, rows = self.columns.value(), self.rows.value()
        page.columns, page.rows = cols, rows
        for button in page.buttons:
            button.width = min(button.width, cols)
            button.height = min(button.height, rows)
            button.x = min(button.x, cols - button.width)
            button.y = min(button.y, rows - button.height)
        self.persist()
        self.refresh_page()

    def select_button(self, button):
        self.selected_button_id = button.id if button else None
        self.update_properties()

    def selected_button(self):
        page = self.current_page()
        return next((b for b in page.buttons if b.id == self.selected_button_id), None) if page else None

    def update_properties(self):
        button = self.selected_button()
        enabled = button is not None
        for widget in (self.profile_name_edit, self.theme_combo, self.page_name_edit,
                       self.delete_page_btn, self.delete_profile_btn):
            widget.setEnabled(True)
        for widget in (self.label_edit, self.action_combo, self.width_spin, self.height_spin,
                       self.bg_edit, self.fg_edit, self.border_edit, self.icon_edit, self.image_edit,
                       self.params_edit, self.save_params_btn, self.delete_btn):
            widget.setEnabled(enabled)
        profile = self.current_profile()
        page = self.current_page()
        self.profile_name_edit.blockSignals(True)
        self.profile_name_edit.setText(profile.name if profile else "")
        self.profile_name_edit.blockSignals(False)
        self.theme_combo.blockSignals(True)
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(self.config.theme)))
        self.theme_combo.blockSignals(False)
        self.page_name_edit.blockSignals(True)
        self.page_name_edit.setText(page.name if page else "")
        self.page_name_edit.blockSignals(False)
        if not button:
            self.label_edit.clear()
            self.params_edit.clear()
            self.icon_edit.clear()
            self.image_edit.clear()
            return
        controls = (self.label_edit, self.action_combo, self.width_spin, self.height_spin,
                    self.bg_edit, self.fg_edit, self.border_edit, self.icon_edit, self.image_edit, self.params_edit)
        for control in controls:
            control.blockSignals(True)
        self.label_edit.setText(button.label)
        self.action_combo.setCurrentIndex(max(0, self.action_combo.findData(button.action.type)))
        self.width_spin.setValue(button.width)
        self.height_spin.setValue(button.height)
        self.bg_edit.setText(button.style.background)
        self.fg_edit.setText(button.style.foreground)
        self.border_edit.setText(button.style.border)
        self.icon_edit.setText(button.style.icon or "")
        self.image_edit.setText(button.style.image or "")
        self.params_edit.setPlainText(json.dumps(button.action.parameters, ensure_ascii=False, indent=2))
        for control in controls:
            control.blockSignals(False)

    def save_button_properties(self, *_):
        button = self.selected_button()
        page = self.current_page()
        if not button or not page:
            return
        try:
            params = json.loads(self.params_edit.toPlainText() or "{}")
            if not isinstance(params, dict):
                raise ValueError("Os parâmetros precisam ser um objeto JSON.")
            data = button.model_dump()
            data["label"] = self.label_edit.text().strip() or "Botão"
            data["width"] = self.width_spin.value()
            data["height"] = self.height_spin.value()
            data["action"] = {"type": self.action_combo.currentData(), "parameters": params}
            data["style"].update({
                "background": self.bg_edit.text().strip() or "#252C30",
                "foreground": self.fg_edit.text().strip() or "#F3F0E8",
                "border": self.border_edit.text().strip() or "#D9A441",
                "icon": self.icon_edit.text().strip() or None,
                "image": self.image_edit.text().strip() or None,
            })
            candidate = DeckButton.model_validate(data)
            if candidate.x + candidate.width > page.columns or candidate.y + candidate.height > page.rows:
                raise ValueError("O tamanho do botão ultrapassa a grade. Ajuste a largura/altura ou a grade.")
            for other in page.buttons:
                if other.id != button.id and candidate.x < other.x + other.width and candidate.x + candidate.width > other.x and candidate.y < other.y + other.height and candidate.y + candidate.height > other.y:
                    raise ValueError("Esse tamanho ocupa o espaço de outro botão.")
            page.buttons = [candidate if b.id == button.id else b for b in page.buttons]
            self.persist()
            self.canvas.set_page(page, candidate.id)
        except Exception as exc:
            QMessageBox.warning(self, "Propriedades inválidas", str(exc))
            self.update_properties()

    def move_button(self, button_id, x, y):
        page = self.current_page()
        if not page:
            return
        for button in page.buttons:
            if button.id == button_id:
                button.x, button.y = x, y
                break
        self.selected_button_id = button_id
        self.persist()
        self.refresh_page()

    def add_button(self):
        page = self.current_page()
        if not page:
            return
        for y in range(page.rows):
            for x in range(page.columns):
                occupied = any(x < b.x + b.width and x + 1 > b.x and y < b.y + b.height and y + 1 > b.y for b in page.buttons)
                if not occupied:
                    button = DeckButton(x=x, y=y)
                    page.buttons.append(button)
                    self.selected_button_id = button.id
                    self.persist()
                    self.refresh_page()
                    return
        QMessageBox.information(self, "Grade cheia", "Não há células livres nesta página. Aumente a grade ou remova um botão.")

    def delete_button(self):
        page = self.current_page()
        if not page or not self.selected_button_id:
            return
        page.buttons = [b for b in page.buttons if b.id != self.selected_button_id]
        self.selected_button_id = None
        self.persist()
        self.refresh_page()

    def save_profile_properties(self):
        profile = self.current_profile()
        if not profile:
            return
        profile.name = self.profile_name_edit.text().strip() or profile.name
        self.persist()
        self.refresh_profiles()

    def save_page_properties(self):
        page = self.current_page()
        if not page:
            return
        page.name = self.page_name_edit.text().strip() or page.name
        page_id = page.id
        self.persist()
        self.refresh_pages()
        self.page_combo.setCurrentIndex(self.page_combo.findData(page_id))

    def save_theme(self, _index):
        self.config.theme = self.theme_combo.currentData()
        self.persist()

    def add_profile(self):
        profile = DeckProfile(name=f"Perfil {len(self.config.profiles) + 1}",
                              pages=[DeckPage(name="Página 1", columns=4, rows=3)])
        self.config.profiles.append(profile)
        self.config.active_profile_id = profile.id
        self.persist()
        self.refresh_profiles()
        self.profile_combo.setCurrentIndex(self.profile_combo.findData(profile.id))
        self.refresh_page()

    def delete_profile(self):
        profile = self.current_profile()
        if not profile or len(self.config.profiles) <= 1:
            QMessageBox.information(self, "Perfil", "O deck precisa manter pelo menos um perfil.")
            return
        self.config.profiles = [item for item in self.config.profiles if item.id != profile.id]
        self.config.active_profile_id = self.config.profiles[0].id
        self.selected_button_id = None
        self.persist()
        self.refresh_profiles()
        self.refresh_page()

    def delete_page(self):
        profile = self.current_profile()
        page = self.current_page()
        if not profile or not page:
            return
        if len(profile.pages) <= 1:
            QMessageBox.information(self, "Página", "O perfil precisa manter pelo menos uma página.")
            return
        profile.pages = [item for item in profile.pages if item.id != page.id]
        self.selected_button_id = None
        self.persist()
        self.refresh_pages()
        self.refresh_page()

    def add_page(self):
        profile = self.current_profile()
        if not profile:
            return
        page = DeckPage(name=f"Página {len(profile.pages) + 1}", columns=4, rows=3)
        profile.pages.append(page)
        self.persist()
        self.refresh_pages()
        self.page_combo.setCurrentIndex(self.page_combo.findData(page.id))
        self.refresh_page()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
