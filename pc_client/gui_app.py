from __future__ import annotations

import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from PySide6.QtCore import QObject, QSettings, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .device_detection import ConnectedDevice, detect_device
from .csv_importer import ImportCandidate, ImportParseResult, parse_password_csv
from .models import ApiInfo, BackupDump, Credential
from .password_generator import (
    DEFAULT_PASSWORD_LENGTH,
    PasswordGenerationOptions,
    generate_password,
)
from .repository import MemoryCredentialRepository
from .service import CredentialManager


TABLE_SORT_ASCENDING = "asc"
TABLE_SORT_DESCENDING = "desc"
LIGHT_THEME = "light"
DARK_THEME = "dark"
THEME_SETTINGS_KEY = "theme"
CREDENTIAL_STORAGE_OVERHEAD_BYTES = 8


THEME_PALETTES = {
    LIGHT_THEME: {
        "window": "#F7FAF8",
        "surface": "#FFFFFF",
        "surface_alt": "#EEF6F1",
        "surface_muted": "#E6F0EA",
        "input": "#FFFFFF",
        "text": "#18201B",
        "muted_text": "#5F7068",
        "border": "#C9D8D0",
        "accent": "#0E8F68",
        "accent_hover": "#0B7455",
        "accent_text": "#FFFFFF",
        "selection": "#BFEBDD",
        "danger": "#B64242",
        "danger_hover": "#933333",
        "danger_text": "#FFFFFF",
        "disabled": "#D8E2DC",
        "connected_bg": "#DDF6EA",
        "connected_text": "#0B684D",
        "disconnected_bg": "#FCE4E4",
        "disconnected_text": "#8A2F2F",
        "busy_bg": "#E3F2ED",
        "busy_text": "#2E6B55",
    },
    DARK_THEME: {
        "window": "#101513",
        "surface": "#18221E",
        "surface_alt": "#202D27",
        "surface_muted": "#26362F",
        "input": "#111A16",
        "text": "#EAF3EE",
        "muted_text": "#9DB1A8",
        "border": "#31443B",
        "accent": "#26D07C",
        "accent_hover": "#41E594",
        "accent_text": "#082016",
        "selection": "#1D6F4F",
        "danger": "#EF6B6B",
        "danger_hover": "#FF8585",
        "danger_text": "#190707",
        "disabled": "#425249",
        "connected_bg": "#173C2E",
        "connected_text": "#8CF0BA",
        "disconnected_bg": "#462626",
        "disconnected_text": "#FFB3B3",
        "busy_bg": "#263D34",
        "busy_text": "#BFEBDD",
    },
}


def build_stylesheet(theme: str) -> str:
    colors = THEME_PALETTES[normalize_theme(theme)]
    return f"""
QMainWindow, QDialog {{
    background: {colors["window"]};
    color: {colors["text"]};
}}

QWidget#appRoot {{
    background: {colors["window"]};
    color: {colors["text"]};
}}

QWidget#topBar,
QWidget#tableCard,
QWidget#actionsBar {{
    background: {colors["surface"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
}}

QGroupBox#credentialCard {{
    background: {colors["surface"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
    margin-top: 18px;
    padding: 18px 14px 14px 14px;
    font-weight: 700;
}}

QGroupBox#credentialCard::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {colors["muted_text"]};
}}

QWidget#passwordGeneratorPanel {{
    background: {colors["surface_alt"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
    padding: 10px;
}}

QLabel {{
    color: {colors["text"]};
}}

QLabel#appTitle {{
    font-size: 22px;
    font-weight: 800;
}}

QLabel#appSubtitle,
QLabel#sectionSubtitle {{
    color: {colors["muted_text"]};
}}

QLabel#sectionTitle {{
    font-size: 15px;
    font-weight: 800;
}}

QLabel#statusBadge,
QLabel#infoBadge {{
    border-radius: 8px;
    padding: 7px 10px;
    font-weight: 700;
}}

QLabel#statusBadge {{
    background: {colors["disconnected_bg"]};
    color: {colors["disconnected_text"]};
}}

QLabel#statusBadge[connectionState="connected"] {{
    background: {colors["connected_bg"]};
    color: {colors["connected_text"]};
}}

QLabel#statusBadge[connectionState="busy"] {{
    background: {colors["busy_bg"]};
    color: {colors["busy_text"]};
}}

QLabel#statusBadge[connectionState="disconnected"] {{
    background: {colors["disconnected_bg"]};
    color: {colors["disconnected_text"]};
}}

QLabel#infoBadge {{
    background: {colors["surface_alt"]};
    color: {colors["muted_text"]};
    border: 1px solid {colors["border"]};
}}

QLabel#weightLabel {{
    background: {colors["surface_alt"]};
    color: {colors["muted_text"]};
    border: 1px solid {colors["border"]};
    border-radius: 6px;
    padding: 7px 9px;
    font-weight: 700;
}}

QLineEdit,
QSpinBox {{
    background: {colors["input"]};
    color: {colors["text"]};
    border: 1px solid {colors["border"]};
    border-radius: 6px;
    padding: 6px 8px;
    min-height: 30px;
    selection-background-color: {colors["selection"]};
}}

QLineEdit:focus,
QSpinBox:focus {{
    border-color: {colors["accent"]};
}}

QTableWidget {{
    background: {colors["surface"]};
    alternate-background-color: {colors["surface_alt"]};
    color: {colors["text"]};
    gridline-color: {colors["border"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
    selection-background-color: {colors["selection"]};
    selection-color: {colors["text"]};
}}

QTableWidget::item {{
    padding: 8px;
}}

QHeaderView::section {{
    background: {colors["surface_muted"]};
    color: {colors["text"]};
    border: 0;
    border-right: 1px solid {colors["border"]};
    border-bottom: 1px solid {colors["border"]};
    padding: 9px 8px;
    font-weight: 800;
}}

QCheckBox {{
    color: {colors["text"]};
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {colors["border"]};
    border-radius: 4px;
    background: {colors["input"]};
}}

QCheckBox::indicator:checked {{
    background: {colors["accent"]};
    border-color: {colors["accent"]};
}}

QPushButton {{
    background: {colors["surface_alt"]};
    color: {colors["text"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
    padding: 7px 14px;
    min-height: 32px;
    font-weight: 700;
}}

QPushButton:hover {{
    background: {colors["surface_muted"]};
}}

QPushButton:disabled {{
    color: {colors["muted_text"]};
    background: {colors["disabled"]};
    border-color: {colors["disabled"]};
}}

QPushButton[role="primary"] {{
    background: {colors["accent"]};
    color: {colors["accent_text"]};
    border-color: {colors["accent"]};
}}

QPushButton[role="primary"]:hover {{
    background: {colors["accent_hover"]};
    border-color: {colors["accent_hover"]};
}}

QPushButton[role="danger"] {{
    background: {colors["danger"]};
    color: {colors["danger_text"]};
    border-color: {colors["danger"]};
}}

QPushButton[role="danger"]:hover {{
    background: {colors["danger_hover"]};
    border-color: {colors["danger_hover"]};
}}

QPushButton[role="primary"]:disabled,
QPushButton[role="danger"]:disabled {{
    color: {colors["muted_text"]};
    background: {colors["disabled"]};
    border-color: {colors["disabled"]};
}}

QPushButton#themeToggle {{
    padding-left: 16px;
    padding-right: 16px;
}}

QSplitter::handle {{
    background: {colors["window"]};
}}

QStatusBar {{
    background: {colors["window"]};
    color: {colors["muted_text"]};
    border-top: 1px solid {colors["border"]};
}}
"""


def create_theme_settings() -> QSettings:
    return QSettings("ArduinoHID", "CredentialManager")


def load_saved_theme(settings: QSettings) -> str:
    return normalize_theme(settings.value(THEME_SETTINGS_KEY, LIGHT_THEME))


def save_theme(settings: QSettings, theme: str) -> None:
    settings.setValue(THEME_SETTINGS_KEY, normalize_theme(theme))
    settings.sync()


def next_theme(theme: str) -> str:
    return LIGHT_THEME if normalize_theme(theme) == DARK_THEME else DARK_THEME


def normalize_theme(theme: object) -> str:
    return DARK_THEME if str(theme) == DARK_THEME else LIGHT_THEME


def refresh_widget_style(widget: QWidget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


@dataclass(frozen=True, slots=True)
class OperationResult:
    info: ApiInfo | None = None
    dump: BackupDump | None = None
    credential: Credential | None = None
    deleted: Credential | None = None
    imported_count: int = 0


class OperationWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, operation: Callable[[], object]) -> None:
        super().__init__()
        self._operation = operation

    @Slot()
    def run(self) -> None:
        try:
            self.finished.emit(self._operation())
        except Exception as exc:
            self.failed.emit(str(exc))


class PasswordGeneratorPanel(QWidget):
    password_generated = Signal(str)

    def __init__(self, max_length: int | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("passwordGeneratorPanel")

        self.length_input = QSpinBox()
        self.lowercase_checkbox = QCheckBox("minusculas")
        self.uppercase_checkbox = QCheckBox("maiusculas")
        self.digits_checkbox = QCheckBox("numerais")
        self.special_checkbox = QCheckBox("especiais")
        self.generate_button = QPushButton("Gerar senha")
        self.generate_button.setProperty("role", "secondary")

        self.lowercase_checkbox.setChecked(True)
        self.uppercase_checkbox.setChecked(True)
        self.digits_checkbox.setChecked(True)
        self.special_checkbox.setChecked(True)
        self.set_max_length(max_length)

        length_layout = QHBoxLayout()
        length_layout.addWidget(QLabel("Caracteres"))
        length_layout.addWidget(self.length_input)
        length_layout.addStretch(1)

        options_layout = QHBoxLayout()
        options_layout.addWidget(self.lowercase_checkbox)
        options_layout.addWidget(self.uppercase_checkbox)
        options_layout.addWidget(self.digits_checkbox)
        options_layout.addWidget(self.special_checkbox)

        actions_layout = QHBoxLayout()
        actions_layout.addStretch(1)
        actions_layout.addWidget(self.generate_button)

        layout = QVBoxLayout(self)
        layout.addLayout(length_layout)
        layout.addLayout(options_layout)
        layout.addLayout(actions_layout)
        layout.setContentsMargins(0, 0, 0, 0)

        self.generate_button.clicked.connect(self._generate_password)

    def set_max_length(self, max_length: int | None) -> None:
        effective_max = max(1, max_length or 48)
        self.length_input.setRange(1, effective_max)
        self.length_input.setValue(min(DEFAULT_PASSWORD_LENGTH, effective_max))

    def _generate_password(self) -> None:
        options = PasswordGenerationOptions(
            length=self.length_input.value(),
            use_lowercase=self.lowercase_checkbox.isChecked(),
            use_uppercase=self.uppercase_checkbox.isChecked(),
            use_digits=self.digits_checkbox.isChecked(),
            use_special=self.special_checkbox.isChecked(),
        )
        try:
            password = generate_password(options)
        except ValueError as exc:
            QMessageBox.warning(self, "Gerar senha", str(exc))
            return
        self.password_generated.emit(password)


class CredentialDialog(QDialog):
    def __init__(self, info: ApiInfo | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nova credencial")
        self._info = info

        self.name_input = QLineEdit()
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.reveal_password = QCheckBox("Revelar senha")
        self.weight_label = QLabel()
        self.weight_label.setObjectName("weightLabel")
        self.password_generator = PasswordGeneratorPanel(
            None if info is None else info.max_password_len,
            self,
        )

        if info is not None:
            self.name_input.setMaxLength(info.max_name_len)
            self.username_input.setMaxLength(info.max_username_len)
            self.password_input.setMaxLength(info.max_password_len)

        form = QFormLayout()
        form.addRow("Nome", self.name_input)
        form.addRow("Usuario", self.username_input)
        form.addRow("Senha", self.password_input)
        form.addRow("", self.reveal_password)
        form.addRow("Peso", self.weight_label)
        form.addRow("Gerador", self.password_generator)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.button(QDialogButtonBox.StandardButton.Save).setProperty("role", "primary")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setProperty("role", "secondary")

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.setMinimumWidth(460)

        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)
        self.reveal_password.toggled.connect(self._toggle_password_visibility)
        self.password_generator.password_generated.connect(self.password_input.setText)
        self.name_input.textChanged.connect(self._update_weight_label)
        self.username_input.textChanged.connect(self._update_weight_label)
        self.password_input.textChanged.connect(self._update_weight_label)
        self._update_weight_label()

    def values(self) -> tuple[str, str, str]:
        return (
            self.name_input.text(),
            self.username_input.text(),
            self.password_input.text(),
        )

    def _accept_if_valid(self) -> None:
        try:
            validate_credential_values(*self.values(), info=self._info)
        except ValueError as exc:
            QMessageBox.warning(self, "Nova credencial", str(exc))
            return
        self.accept()

    def _toggle_password_visibility(self, checked: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.password_input.setEchoMode(mode)

    def _update_weight_label(self) -> None:
        self.weight_label.setText(format_credential_weight(*self.values()))


class ImportPreviewDialog(QDialog):
    def __init__(
        self,
        parse_result: ImportParseResult,
        free_bytes: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Importar CSV")
        self._parse_result = parse_result
        self._candidates = list(parse_result.candidates)
        self._free_bytes = free_bytes
        self._candidate_costs = [
            estimate_import_candidate_bytes(candidate) for candidate in self._candidates
        ]

        self.summary_label = QLabel()
        self.select_all_checkbox = QCheckBox("Selecionar tudo")
        self.table = QTableWidget(len(self._candidates), 5)
        self.table.setHorizontalHeaderLabels(["Importar", "Nome", "Usuario", "Senha", "Linha"])
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.import_button = self.buttons.button(QDialogButtonBox.StandardButton.Save)
        self.import_button.setText("Importar")
        self.import_button.setProperty("role", "primary")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setProperty("role", "secondary")

        layout = QVBoxLayout(self)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.select_all_checkbox)
        layout.addWidget(self.table)
        layout.addWidget(self.buttons)
        self.resize(820, 520)

        self._populate_table()
        self._update_summary()

        self.select_all_checkbox.toggled.connect(self._select_all_toggled)
        self.table.itemChanged.connect(lambda _item: self._update_summary())
        self.buttons.accepted.connect(self._accept_if_valid)
        self.buttons.rejected.connect(self.reject)

    def selected_candidates(self) -> list[ImportCandidate]:
        selected: list[ImportCandidate] = []
        for row, candidate in enumerate(self._candidates):
            item = self.table.item(row, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                selected.append(candidate)
        return selected

    def _populate_table(self) -> None:
        self.table.blockSignals(True)
        try:
            for row, candidate in enumerate(self._candidates):
                import_item = QTableWidgetItem("")
                import_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                checked = row in self._default_selected_rows()
                import_item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
                self.table.setItem(row, 0, import_item)
                self.table.setItem(row, 1, QTableWidgetItem(candidate.name))
                self.table.setItem(row, 2, QTableWidgetItem(candidate.username))
                self.table.setItem(row, 3, QTableWidgetItem(mask_password(candidate.password)))
                self.table.setItem(row, 4, QTableWidgetItem(str(candidate.source_row)))
        finally:
            self.table.blockSignals(False)

    def _select_all_toggled(self, checked: bool) -> None:
        self._set_all_rows_checked(checked)
        self._update_summary()

    def _set_all_rows_checked(self, checked: bool) -> None:
        selected_rows = self._default_selected_rows() if checked else set()
        self.table.blockSignals(True)
        try:
            for row in range(len(self._candidates)):
                item = self.table.item(row, 0)
                if item is None:
                    continue
                item.setCheckState(Qt.CheckState.Checked if row in selected_rows else Qt.CheckState.Unchecked)
        finally:
            self.table.blockSignals(False)

    def _default_selected_rows(self) -> set[int]:
        selected: set[int] = set()
        used_bytes = 0
        for row, cost in enumerate(self._candidate_costs):
            if used_bytes + cost > self._free_bytes:
                continue
            selected.add(row)
            used_bytes += cost
        return selected

    def _update_summary(self) -> None:
        selected_count = len(self.selected_candidates())
        selected_bytes = self._selected_estimated_bytes()
        self.summary_label.setText(
            f"Validas: {len(self._parse_result.candidates)} | "
            f"Ignoradas: {len(self._parse_result.skipped)} | "
            f"Selecionadas: {selected_count} | "
            f"Estimado: {selected_bytes}/{self._free_bytes} bytes"
        )
        self.import_button.setEnabled(0 < selected_count and selected_bytes <= self._free_bytes)
        self._sync_select_all_checkbox(selected_count, selected_bytes)

    def _sync_select_all_checkbox(self, selected_count: int, selected_bytes: int) -> None:
        default_selected_rows = self._default_selected_rows()
        self.select_all_checkbox.blockSignals(True)
        try:
            self.select_all_checkbox.setEnabled(len(default_selected_rows) > 0)
            self.select_all_checkbox.setChecked(
                len(default_selected_rows) > 0
                and self._selected_rows() == default_selected_rows
                and selected_bytes <= self._free_bytes
            )
        finally:
            self.select_all_checkbox.blockSignals(False)

    def _selected_rows(self) -> set[int]:
        selected: set[int] = set()
        for row in range(len(self._candidates)):
            item = self.table.item(row, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                selected.add(row)
        return selected

    def _selected_estimated_bytes(self) -> int:
        total = 0
        for row in self._selected_rows():
            total += self._candidate_costs[row]
        return total

    def _accept_if_valid(self) -> None:
        selected_count = len(self.selected_candidates())
        if selected_count == 0:
            QMessageBox.warning(self, "Importar CSV", "Selecione ao menos uma credencial.")
            return
        selected_bytes = self._selected_estimated_bytes()
        if selected_bytes > self._free_bytes:
            QMessageBox.warning(
                self,
                "Importar CSV",
                f"A selecao estimada usa {selected_bytes} bytes, mas a placa informa {self._free_bytes} bytes livres.",
            )
            return
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Arduino Credential Manager")
        self.resize(1080, 680)

        self.repository = MemoryCredentialRepository()
        self.theme_settings = create_theme_settings()
        self.current_theme = load_saved_theme(self.theme_settings)
        self.current_port: str | None = None
        self.current_info: ApiInfo | None = None
        self.selected_id: int | None = None
        self._table_sort_column: int | None = None
        self._table_sort_direction: str | None = None
        self._operation_success_callback: Callable[[object], None] | None = None
        self._operation_failure_callback: Callable[[], None] | None = None
        self.busy = False
        self._thread: QThread | None = None
        self._worker: OperationWorker | None = None

        self._build_ui()
        self.apply_theme(self.current_theme)
        self._bind_events()
        self._set_connected(False)
        QTimer.singleShot(0, self.connect_device)

    def _build_ui(self) -> None:
        self.status_label = QLabel("Desconectado")
        self.info_label = QLabel("API: - | EEPROM: - | Itens: - | Livre: - bytes")
        self.status_label.setObjectName("statusBadge")
        self.info_label.setObjectName("infoBadge")
        self.status_label.setProperty("connectionState", "disconnected")

        self.title_label = QLabel("Credenciais HID")
        self.title_label.setObjectName("appTitle")
        self.subtitle_label = QLabel("Cliente PC para Arduino ATmega32U4")
        self.subtitle_label.setObjectName("appSubtitle")
        self.theme_toggle = QPushButton("Claro")
        self.theme_toggle.setObjectName("themeToggle")
        self.theme_toggle.setCheckable(True)
        self.theme_toggle.setProperty("role", "secondary")

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Nome", "Usuario", "Senha"])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionsClickable(True)
        self.table.horizontalHeader().setSortIndicatorShown(False)
        self.reveal_list_passwords = QCheckBox("Revelar senhas da lista")

        self.name_input = QLineEdit()
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.reveal_password = QCheckBox("Revelar senha")
        self.weight_label = QLabel()
        self.weight_label.setObjectName("weightLabel")
        self.password_generator = PasswordGeneratorPanel(None, self)

        form = QFormLayout()
        form.addRow("Nome", self.name_input)
        form.addRow("Usuario", self.username_input)
        form.addRow("Senha", self.password_input)
        form.addRow("", self.reveal_password)
        form.addRow("Peso", self.weight_label)
        form.addRow("Gerador", self.password_generator)

        self.save_button = QPushButton("Salvar")
        self.save_button.setProperty("role", "primary")
        form_actions = QHBoxLayout()
        form_actions.addStretch(1)
        form_actions.addWidget(self.save_button)

        form_box_layout = QVBoxLayout()
        form_box_layout.addLayout(form)
        form_box_layout.addLayout(form_actions)

        form_box = QGroupBox("Credencial")
        form_box.setObjectName("credentialCard")
        form_box.setLayout(form_box_layout)

        self.new_button = QPushButton("Novo")
        self.import_button = QPushButton("Importar CSV")
        self.delete_button = QPushButton("Excluir")
        self.sync_button = QPushButton("Sincronizar")
        self.reconnect_button = QPushButton("Reconectar")
        self.new_button.setProperty("role", "primary")
        self.import_button.setProperty("role", "primary")
        self.delete_button.setProperty("role", "danger")
        self.sync_button.setProperty("role", "secondary")
        self.reconnect_button.setProperty("role", "secondary")

        actions_bar = QWidget()
        actions_bar.setObjectName("actionsBar")
        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(14, 12, 14, 12)
        button_layout.setSpacing(10)
        button_layout.addWidget(self.new_button)
        button_layout.addWidget(self.import_button)
        button_layout.addWidget(self.sync_button)
        button_layout.addWidget(self.reconnect_button)
        button_layout.addStretch(1)
        button_layout.addWidget(self.delete_button)
        actions_bar.setLayout(button_layout)

        left_panel = QWidget()
        left_panel.setObjectName("tableCard")
        table_title = QLabel("Credenciais")
        table_title.setObjectName("sectionTitle")
        table_subtitle = QLabel("Clique no cabecalho para ordenar")
        table_subtitle.setObjectName("sectionSubtitle")
        table_heading = QVBoxLayout()
        table_heading.setContentsMargins(0, 0, 0, 0)
        table_heading.addWidget(table_title)
        table_heading.addWidget(table_subtitle)

        table_top_layout = QHBoxLayout()
        table_top_layout.addLayout(table_heading)
        table_top_layout.addStretch(1)
        table_top_layout.addWidget(self.reveal_list_passwords)

        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)
        left_layout.addLayout(table_top_layout)
        left_layout.addWidget(self.table)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(form_box)
        right_layout.addStretch(1)

        splitter = QSplitter()
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)

        top_bar = QWidget()
        top_bar.setObjectName("topBar")
        title_layout = QVBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.addWidget(self.title_label)
        title_layout.addWidget(self.subtitle_label)

        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 14, 16, 14)
        top_layout.setSpacing(10)
        top_layout.addLayout(title_layout)
        top_layout.addStretch(1)
        top_layout.addWidget(self.status_label)
        top_layout.addWidget(self.info_label)
        top_layout.addWidget(self.theme_toggle)

        root = QWidget()
        root.setObjectName("appRoot")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(16, 16, 16, 12)
        root_layout.setSpacing(14)
        root_layout.addWidget(top_bar)
        root_layout.addWidget(splitter)
        root_layout.addWidget(actions_bar)
        self.setCentralWidget(root)

        refresh_action = QAction("Sincronizar", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.sync_device)
        self.addAction(refresh_action)

        self.statusBar().showMessage("Pronto")

    def _bind_events(self) -> None:
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.new_button.clicked.connect(self.new_credential)
        self.import_button.clicked.connect(self.import_csv)
        self.save_button.clicked.connect(self.save_credential)
        self.delete_button.clicked.connect(self.delete_credential)
        self.sync_button.clicked.connect(self.sync_device)
        self.reconnect_button.clicked.connect(self.connect_device)
        self.reveal_password.toggled.connect(self._toggle_password_visibility)
        self.reveal_list_passwords.toggled.connect(self._refresh_table)
        self.password_generator.password_generated.connect(self.password_input.setText)
        self.table.horizontalHeader().sectionClicked.connect(self._table_header_clicked)
        self.theme_toggle.clicked.connect(self.toggle_theme)
        self.name_input.textChanged.connect(self._update_form_weight_label)
        self.username_input.textChanged.connect(self._update_form_weight_label)
        self.password_input.textChanged.connect(self._update_form_weight_label)
        self._update_form_weight_label()

    def closeEvent(self, event) -> None:
        if self.busy:
            event.ignore()
            self._show_warning("Aguarde a operacao serial terminar antes de fechar.")
            return
        super().closeEvent(event)

    def apply_theme(self, theme: str) -> None:
        self.current_theme = normalize_theme(theme)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(self.current_theme))

        self.theme_toggle.setChecked(self.current_theme == DARK_THEME)
        self.theme_toggle.setText("Tema escuro" if self.current_theme == DARK_THEME else "Tema claro")
        self.theme_toggle.setToolTip("Alternar tema claro/escuro")

    def toggle_theme(self, _checked: bool = False) -> None:
        self.apply_theme(next_theme(self.current_theme))
        save_theme(self.theme_settings, self.current_theme)

    def connect_device(self) -> None:
        self._start_operation(
            "Conectando...",
            lambda: detect_device(repository=self.repository, timeout=3.0),
            self._on_connected,
            self._on_connection_failed,
        )

    def sync_device(self) -> None:
        if self.current_port is None:
            self.connect_device()
            return

        port = self.current_port

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                info = manager.get_info()
                dump = manager.sync_from_device()
                return OperationResult(info=info, dump=dump)

        self._start_operation("Sincronizando...", operation, self._on_synced, self._on_connection_failed)

    def new_credential(self) -> None:
        if self.current_port is None:
            self._show_warning("A placa nao esta conectada.")
            return

        dialog = CredentialDialog(self.current_info, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        self._create_credential(*dialog.values())

    def save_credential(self) -> None:
        if self.current_port is None:
            self._show_warning("A placa nao esta conectada.")
            return
        if self.selected_id is None:
            self._show_warning("Selecione uma credencial da lista para editar.")
            return

        try:
            name, username, password = self._validated_form_values()
        except ValueError as exc:
            self._show_warning(str(exc))
            return

        credential_id = self.selected_id
        port = self.current_port
        info = self.current_info

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                credential = manager.edit_credential(
                    credential_id,
                    nome=name,
                    usuario=username,
                    senha=password,
                )
                return OperationResult(info=info, dump=manager.last_dump, credential=credential)

        self._start_operation("Salvando...", operation, self._on_saved)

    def _create_credential(self, name: str, username: str, password: str) -> None:
        if self.current_port is None:
            self._show_warning("A placa nao esta conectada.")
            return

        port = self.current_port
        info = self.current_info

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                credential = manager.create_credential(name, username, password)
                return OperationResult(info=info, dump=manager.last_dump, credential=credential)

        self._start_operation("Salvando...", operation, self._on_saved)

    def import_csv(self) -> None:
        if self.current_port is None or self.current_info is None:
            self._show_warning("A placa nao esta conectada.")
            return

        free_bytes = self.current_info.free_bytes
        if free_bytes <= 0:
            self._show_warning("A placa nao informa bytes livres para importar novas credenciais.")
            return

        file_name, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Importar CSV",
            "",
            "Arquivos CSV (*.csv)",
        )
        if not file_name:
            return

        try:
            parse_result = parse_password_csv(file_name, self.current_info)
        except Exception as exc:
            self._show_warning(f"Nao foi possivel ler o CSV: {exc}")
            return

        if not parse_result.candidates:
            QMessageBox.information(
                self,
                "Importar CSV",
                f"Nenhuma credencial compativel encontrada. Linhas ignoradas: {len(parse_result.skipped)}.",
            )
            return

        dialog = ImportPreviewDialog(parse_result, free_bytes, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        self._import_candidates(dialog.selected_candidates())

    def _import_candidates(self, candidates: list[ImportCandidate]) -> None:
        if self.current_port is None:
            self._show_warning("A placa nao esta conectada.")
            return

        port = self.current_port
        count = len(candidates)
        info = self.current_info

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                for candidate in candidates:
                    manager.create_credential(candidate.name, candidate.username, candidate.password)
                return OperationResult(info=info, dump=manager.last_dump, imported_count=count)

        self._start_operation("Importando...", operation, self._on_imported)

    def delete_credential(self) -> None:
        if self.current_port is None or self.selected_id is None:
            return

        credential = self.repository.get_credential(self.selected_id)
        name = credential.name if credential is not None else str(self.selected_id)
        answer = QMessageBox.question(
            self,
            "Excluir credencial",
            f"Excluir '{name}' da placa?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        credential_id = self.selected_id
        port = self.current_port
        info = self.current_info

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                deleted = manager.delete_credential(credential_id)
                return OperationResult(info=info, dump=manager.last_dump, deleted=deleted)

        self._start_operation("Excluindo...", operation, self._on_deleted)

    def _start_operation(
        self,
        status: str,
        operation: Callable[[], object],
        on_success: Callable[[object], None],
        on_failure: Callable[[], None] | None = None,
    ) -> None:
        if self.busy:
            return

        self.busy = True
        self._operation_success_callback = on_success
        self._operation_failure_callback = on_failure
        self._set_controls_enabled(False)
        self._set_connection_status(status, "busy")
        self.statusBar().showMessage(status)

        thread = QThread(self)
        worker = OperationWorker(operation)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._operation_succeeded)
        worker.failed.connect(self._operation_failed)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_worker_refs)
        self._thread = thread
        self._worker = worker
        thread.start()

    @Slot(object)
    def _operation_succeeded(self, result: object) -> None:
        self.busy = False
        on_success = self._operation_success_callback
        if on_success is not None:
            on_success(result)
        self._set_controls_enabled(self.current_port is not None)

    @Slot(str)
    def _operation_failed(self, message: str) -> None:
        self.busy = False
        on_failure = self._operation_failure_callback
        if on_failure is not None:
            on_failure()
        self._set_controls_enabled(self.current_port is not None)
        if self.current_port is not None:
            self._set_connection_status(f"Conectado em {self.current_port}", "connected")
        else:
            self._set_connection_status("Desconectado", "disconnected")
        self.statusBar().showMessage("Falha")
        self._show_warning(message or "Operacao falhou.")

    def _clear_worker_refs(self) -> None:
        self._thread = None
        self._worker = None
        self._operation_success_callback = None
        self._operation_failure_callback = None

    def _on_connected(self, result: object) -> None:
        assert isinstance(result, ConnectedDevice)
        self.current_port = result.port.device
        self.current_info = api_info_with_dump_free_bytes(result.info, result.dump)
        self._apply_limits(self.current_info)
        self._set_connected(True)
        self._refresh_table()
        self._clear_form()
        self._set_connection_status(f"Conectado em {result.port.device}", "connected")
        self.statusBar().showMessage("Conectado e sincronizado")

    def _on_synced(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        self._apply_operation_result_metadata(result)
        self._refresh_table()
        self._clear_form()
        count = result.dump.count if result.dump is not None else len(self.repository.list_credentials())
        self._set_connection_status(f"Conectado em {self.current_port}", "connected")
        self.statusBar().showMessage(f"Sincronizado: {count} item(ns)")
        self._update_info_label()

    def _on_connection_failed(self) -> None:
        self._set_connected(False)

    def _on_saved(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        self._apply_operation_result_metadata(result)
        self._refresh_table()
        if result.credential is not None:
            self._select_credential(result.credential.id)
        self._set_connection_status(f"Conectado em {self.current_port}", "connected")
        self.statusBar().showMessage("Credencial salva")
        self._update_info_label()

    def _on_deleted(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        self._apply_operation_result_metadata(result)
        self._refresh_table()
        self._clear_form()
        self._set_connection_status(f"Conectado em {self.current_port}", "connected")
        self.statusBar().showMessage("Credencial excluida")
        self._update_info_label()

    def _on_imported(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        self._apply_operation_result_metadata(result)
        self._refresh_table()
        self._clear_form()
        self._set_connection_status(f"Conectado em {self.current_port}", "connected")
        self.statusBar().showMessage(f"Importadas {result.imported_count} credencial(is)")
        self._update_info_label()

    def _apply_operation_result_metadata(self, result: OperationResult) -> None:
        if result.info is not None:
            self.current_info = result.info
            self._apply_limits(result.info)
        if result.dump is not None and self.current_info is not None:
            self.current_info = api_info_with_dump_free_bytes(self.current_info, result.dump)

    def _refresh_table(self) -> None:
        selected_id = self.selected_id
        credentials = sort_credentials_for_table(
            self.repository.list_credentials(),
            self._table_sort_column,
            self._table_sort_direction,
        )
        self.table.setRowCount(len(credentials))

        for row, credential in enumerate(credentials):
            id_item = QTableWidgetItem(str(credential.id))
            id_item.setData(Qt.ItemDataRole.UserRole, credential.id)
            self.table.setItem(row, 0, id_item)
            self.table.setItem(row, 1, QTableWidgetItem(credential.name))
            self.table.setItem(row, 2, QTableWidgetItem(credential.username))
            password_text = (
                credential.password
                if self.reveal_list_passwords.isChecked()
                else mask_password(credential.password)
            )
            self.table.setItem(row, 3, QTableWidgetItem(password_text))

        self._update_table_sort_indicator()
        self._update_info_label()
        if selected_id is not None:
            self._select_credential(selected_id)

    def _table_header_clicked(self, column: int) -> None:
        self._table_sort_column, self._table_sort_direction = next_table_sort_state(
            self._table_sort_column,
            self._table_sort_direction,
            column,
        )
        self._refresh_table()

    def _update_table_sort_indicator(self) -> None:
        header = self.table.horizontalHeader()
        if self._table_sort_column is None or self._table_sort_direction is None:
            header.setSortIndicatorShown(False)
            return

        order = (
            Qt.SortOrder.AscendingOrder
            if self._table_sort_direction == TABLE_SORT_ASCENDING
            else Qt.SortOrder.DescendingOrder
        )
        header.setSortIndicator(self._table_sort_column, order)
        header.setSortIndicatorShown(True)

    def _selection_changed(self) -> None:
        selected = self.table.selectedItems()
        if not selected:
            return

        row = selected[0].row()
        item = self.table.item(row, 0)
        if item is None:
            return

        credential_id = int(item.data(Qt.ItemDataRole.UserRole))
        credential = self.repository.get_credential(credential_id)
        if credential is None:
            return

        self.selected_id = credential.id
        self.name_input.setText(credential.name)
        self.username_input.setText(credential.username)
        self.password_input.setText(credential.password)
        self.save_button.setEnabled(not self.busy and self.current_port is not None)
        self.delete_button.setEnabled(not self.busy and self.current_port is not None)
        self.statusBar().showMessage(f"Editando ID {credential.id}")

    def _select_credential(self, credential_id: int) -> None:
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item is not None and item.data(Qt.ItemDataRole.UserRole) == credential_id:
                self.table.selectRow(row)
                return

    def _validated_form_values(self) -> tuple[str, str, str]:
        name = self.name_input.text()
        username = self.username_input.text()
        password = self.password_input.text()
        validate_credential_values(name, username, password, self.current_info)
        return name, username, password

    def _clear_form(self) -> None:
        self.selected_id = None
        self.table.clearSelection()
        self.name_input.clear()
        self.username_input.clear()
        self.password_input.clear()
        self.save_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        self._update_form_weight_label()
        self.statusBar().showMessage("Nenhuma credencial selecionada")

    def _apply_limits(self, info: ApiInfo) -> None:
        self.name_input.setMaxLength(info.max_name_len)
        self.username_input.setMaxLength(info.max_username_len)
        self.password_input.setMaxLength(info.max_password_len)
        self.password_generator.set_max_length(info.max_password_len)

    def _set_connected(self, connected: bool) -> None:
        if not connected:
            self.current_port = None
            self.current_info = None
            self.selected_id = None
            self.repository.replace_all(())
            self._refresh_table()
            self._set_connection_status("Desconectado", "disconnected")
            self.info_label.setText("API: - | EEPROM: - | Itens: - | Livre: - bytes")
            self.name_input.clear()
            self.username_input.clear()
            self.password_input.clear()
            self._update_form_weight_label()

    def _set_controls_enabled(self, enabled: bool) -> None:
        form_enabled = enabled and not self.busy
        self.table.setEnabled(form_enabled)
        self.name_input.setEnabled(form_enabled)
        self.username_input.setEnabled(form_enabled)
        self.password_input.setEnabled(form_enabled)
        self.reveal_password.setEnabled(form_enabled)
        self.password_generator.setEnabled(form_enabled)
        self.reveal_list_passwords.setEnabled(form_enabled)
        self.new_button.setEnabled(form_enabled)
        self.import_button.setEnabled(form_enabled)
        self.save_button.setEnabled(form_enabled and self.selected_id is not None)
        self.delete_button.setEnabled(form_enabled and self.selected_id is not None)
        self.sync_button.setEnabled(form_enabled)
        self.reconnect_button.setEnabled(not self.busy)

    def _update_info_label(self) -> None:
        info = self.current_info
        count = len(self.repository.list_credentials())
        if info is None:
            self.info_label.setText(f"API: - | EEPROM: - | Itens: {count} | Livre: - bytes")
            return
        self.info_label.setText(
            f"API: {info.api_version} | EEPROM: {info.eeprom_version} | Itens: {count} | Livre: {info.free_bytes} bytes"
        )

    def _toggle_password_visibility(self, checked: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.password_input.setEchoMode(mode)

    def _update_form_weight_label(self) -> None:
        self.weight_label.setText(
            format_credential_weight(
                self.name_input.text(),
                self.username_input.text(),
                self.password_input.text(),
            )
        )

    def _show_warning(self, message: str) -> None:
        QMessageBox.warning(self, "Arduino Credential Manager", message)

    def _set_connection_status(self, text: str, state: str) -> None:
        self.status_label.setText(text)
        self.status_label.setProperty("connectionState", state)
        refresh_widget_style(self.status_label)


def mask_password(password: str) -> str:
    if not password:
        return ""
    return "*" * min(len(password), 12)


def estimate_credential_bytes(name: str, username: str, password: str) -> int:
    payload_bytes = (
        _protocol_text_byte_len(name)
        + _protocol_text_byte_len(username)
        + _protocol_text_byte_len(password)
    )
    if payload_bytes == 0:
        return 0
    return payload_bytes + CREDENTIAL_STORAGE_OVERHEAD_BYTES


def format_credential_weight(name: str, username: str, password: str) -> str:
    return f"Peso estimado: {estimate_credential_bytes(name, username, password)} bytes"


def api_info_with_dump_free_bytes(info: ApiInfo, dump: BackupDump) -> ApiInfo:
    return replace(info, free_bytes=dump.free_bytes, eeprom_version=dump.eeprom_version)


def estimate_import_candidate_bytes(candidate: ImportCandidate) -> int:
    return estimate_credential_bytes(candidate.name, candidate.username, candidate.password)


def _protocol_text_byte_len(value: str) -> int:
    try:
        return len(value.encode("ascii"))
    except UnicodeEncodeError:
        return len(value)


def next_table_sort_state(
    current_column: int | None,
    current_direction: str | None,
    clicked_column: int,
) -> tuple[int | None, str | None]:
    first_direction = _first_table_sort_direction(clicked_column)
    second_direction = (
        TABLE_SORT_ASCENDING
        if first_direction == TABLE_SORT_DESCENDING
        else TABLE_SORT_DESCENDING
    )

    if current_column != clicked_column or current_direction is None:
        return clicked_column, first_direction
    if current_direction == first_direction:
        return clicked_column, second_direction
    return None, None


def sort_credentials_for_table(
    credentials: Iterable[Credential],
    sort_column: int | None,
    sort_direction: str | None,
) -> list[Credential]:
    ordered = list(credentials)
    if sort_column is None or sort_direction is None:
        return ordered

    key = _credential_table_sort_key(sort_column)
    if key is None:
        return ordered

    return sorted(
        ordered,
        key=key,
        reverse=sort_direction == TABLE_SORT_DESCENDING,
    )


def _first_table_sort_direction(column: int) -> str:
    if column == 0:
        return TABLE_SORT_DESCENDING
    return TABLE_SORT_ASCENDING


def _credential_table_sort_key(column: int) -> Callable[[Credential], object] | None:
    if column == 0:
        return lambda credential: credential.id
    if column == 1:
        return lambda credential: credential.name.casefold()
    if column == 2:
        return lambda credential: credential.username.casefold()
    if column == 3:
        return lambda credential: credential.password.casefold()
    return None


def validate_credential_values(
    name: str,
    username: str,
    password: str,
    info: ApiInfo | None,
) -> None:
    if not name or not username or not password:
        raise ValueError("Nome, usuario e senha sao obrigatorios.")
    for label, value in (("Nome", name), ("Usuario", username), ("Senha", password)):
        try:
            value.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError(f"{label} deve usar apenas caracteres ASCII.") from exc

    if info is None:
        return

    if len(name) > info.max_name_len:
        raise ValueError(f"Nome deve ter no maximo {info.max_name_len} caracteres.")
    if len(username) > info.max_username_len:
        raise ValueError(f"Usuario deve ter no maximo {info.max_username_len} caracteres.")
    if len(password) > info.max_password_len:
        raise ValueError(f"Senha deve ter no maximo {info.max_password_len} caracteres.")


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
