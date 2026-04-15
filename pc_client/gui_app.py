from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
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
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .device_detection import ConnectedDevice, detect_device
from .models import ApiInfo, BackupDump, Credential
from .repository import MemoryCredentialRepository
from .service import CredentialManager


@dataclass(frozen=True, slots=True)
class OperationResult:
    info: ApiInfo | None = None
    dump: BackupDump | None = None
    credential: Credential | None = None
    deleted: Credential | None = None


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

        if info is not None:
            self.name_input.setMaxLength(info.max_name_len)
            self.username_input.setMaxLength(info.max_username_len)
            self.password_input.setMaxLength(info.max_password_len)

        form = QFormLayout()
        form.addRow("Nome", self.name_input)
        form.addRow("Usuario", self.username_input)
        form.addRow("Senha", self.password_input)
        form.addRow("", self.reveal_password)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)
        self.reveal_password.toggled.connect(self._toggle_password_visibility)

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


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Arduino Credential Manager")
        self.resize(920, 560)

        self.repository = MemoryCredentialRepository()
        self.current_port: str | None = None
        self.current_info: ApiInfo | None = None
        self.selected_id: int | None = None
        self.busy = False
        self._thread: QThread | None = None
        self._worker: OperationWorker | None = None

        self._build_ui()
        self._bind_events()
        self._set_connected(False)
        QTimer.singleShot(0, self.connect_device)

    def _build_ui(self) -> None:
        self.status_label = QLabel("Desconectado")
        self.info_label = QLabel("API: - | EEPROM: - | Itens: -")

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "Nome", "Usuario", "Senha"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.reveal_list_passwords = QCheckBox("Revelar senhas da lista")

        self.name_input = QLineEdit()
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.reveal_password = QCheckBox("Revelar senha")

        form = QFormLayout()
        form.addRow("Nome", self.name_input)
        form.addRow("Usuario", self.username_input)
        form.addRow("Senha", self.password_input)
        form.addRow("", self.reveal_password)

        self.save_button = QPushButton("Salvar")
        form_actions = QHBoxLayout()
        form_actions.addStretch(1)
        form_actions.addWidget(self.save_button)

        form_box_layout = QVBoxLayout()
        form_box_layout.addLayout(form)
        form_box_layout.addLayout(form_actions)

        form_box = QGroupBox("Credencial")
        form_box.setLayout(form_box_layout)

        self.new_button = QPushButton("Novo")
        self.delete_button = QPushButton("Excluir")
        self.sync_button = QPushButton("Sincronizar")
        self.reconnect_button = QPushButton("Reconectar")

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.new_button)
        button_layout.addWidget(self.delete_button)
        button_layout.addStretch(1)
        button_layout.addWidget(self.sync_button)
        button_layout.addWidget(self.reconnect_button)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(self.reveal_list_passwords)
        left_layout.addWidget(self.table)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(form_box)
        right_layout.addStretch(1)

        splitter = QSplitter()
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.status_label)
        top_layout.addStretch(1)
        top_layout.addWidget(self.info_label)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.addLayout(top_layout)
        root_layout.addWidget(splitter)
        root_layout.addLayout(button_layout)
        self.setCentralWidget(root)

        refresh_action = QAction("Sincronizar", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.sync_device)
        self.addAction(refresh_action)

        self.statusBar().showMessage("Pronto")

    def _bind_events(self) -> None:
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.new_button.clicked.connect(self.new_credential)
        self.save_button.clicked.connect(self.save_credential)
        self.delete_button.clicked.connect(self.delete_credential)
        self.sync_button.clicked.connect(self.sync_device)
        self.reconnect_button.clicked.connect(self.connect_device)
        self.reveal_password.toggled.connect(self._toggle_password_visibility)
        self.reveal_list_passwords.toggled.connect(self._refresh_table)

    def closeEvent(self, event) -> None:
        if self.busy:
            event.ignore()
            self._show_warning("Aguarde a operacao serial terminar antes de fechar.")
            return
        super().closeEvent(event)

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

        def operation() -> OperationResult:
            with CredentialManager(port=self.current_port, repository=self.repository, timeout=3.0) as manager:
                info = manager.get_info()
                dump = manager.sync_from_device()
                return OperationResult(info=info, dump=dump)

        self._start_operation("Sincronizando...", operation, self._on_synced)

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

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                credential = manager.edit_credential(
                    credential_id,
                    nome=name,
                    usuario=username,
                    senha=password,
                )
                return OperationResult(info=self.current_info, credential=credential)

        self._start_operation("Salvando...", operation, self._on_saved)

    def _create_credential(self, name: str, username: str, password: str) -> None:
        if self.current_port is None:
            self._show_warning("A placa nao esta conectada.")
            return

        port = self.current_port

        def operation() -> OperationResult:
            with CredentialManager(port=port, repository=self.repository, timeout=3.0) as manager:
                credential = manager.create_credential(name, username, password)
                return OperationResult(info=self.current_info, credential=credential)

        self._start_operation("Salvando...", operation, self._on_saved)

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

        def operation() -> OperationResult:
            with CredentialManager(port=self.current_port, repository=self.repository, timeout=3.0) as manager:
                deleted = manager.delete_credential(credential_id)
                return OperationResult(info=self.current_info, deleted=deleted)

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
        self._set_controls_enabled(False)
        self.status_label.setText(status)
        self.statusBar().showMessage(status)

        thread = QThread(self)
        worker = OperationWorker(operation)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(lambda result: self._operation_succeeded(result, on_success))
        worker.failed.connect(lambda message: self._operation_failed(message, on_failure))
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_worker_refs)
        self._thread = thread
        self._worker = worker
        thread.start()

    def _operation_succeeded(self, result: object, on_success: Callable[[object], None]) -> None:
        self.busy = False
        on_success(result)
        self._set_controls_enabled(self.current_port is not None)

    def _operation_failed(self, message: str, on_failure: Callable[[], None] | None) -> None:
        self.busy = False
        if on_failure is not None:
            on_failure()
        self._set_controls_enabled(self.current_port is not None)
        if self.current_port is not None:
            self.status_label.setText(f"Conectado em {self.current_port}")
        else:
            self.status_label.setText("Desconectado")
        self.statusBar().showMessage("Falha")
        self._show_warning(message or "Operacao falhou.")

    def _clear_worker_refs(self) -> None:
        self._thread = None
        self._worker = None

    def _on_connected(self, result: object) -> None:
        assert isinstance(result, ConnectedDevice)
        self.current_port = result.port.device
        self.current_info = result.info
        self._apply_limits(result.info)
        self._set_connected(True)
        self._refresh_table()
        self._clear_form()
        self.status_label.setText(f"Conectado em {result.port.device}")
        self.statusBar().showMessage("Conectado e sincronizado")

    def _on_synced(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        if result.info is not None:
            self.current_info = result.info
            self._apply_limits(result.info)
        self._refresh_table()
        self._clear_form()
        count = result.dump.count if result.dump is not None else len(self.repository.list_credentials())
        self.status_label.setText(f"Conectado em {self.current_port}")
        self.statusBar().showMessage(f"Sincronizado: {count} item(ns)")
        self._update_info_label()

    def _on_connection_failed(self) -> None:
        self._set_connected(False)

    def _on_saved(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        self._refresh_table()
        if result.credential is not None:
            self._select_credential(result.credential.id)
        self.status_label.setText(f"Conectado em {self.current_port}")
        self.statusBar().showMessage("Credencial salva")
        self._update_info_label()

    def _on_deleted(self, result: object) -> None:
        assert isinstance(result, OperationResult)
        self._refresh_table()
        self._clear_form()
        self.status_label.setText(f"Conectado em {self.current_port}")
        self.statusBar().showMessage("Credencial excluida")
        self._update_info_label()

    def _refresh_table(self) -> None:
        credentials = self.repository.list_credentials()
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

        self._update_info_label()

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
        self.statusBar().showMessage("Nenhuma credencial selecionada")

    def _apply_limits(self, info: ApiInfo) -> None:
        self.name_input.setMaxLength(info.max_name_len)
        self.username_input.setMaxLength(info.max_username_len)
        self.password_input.setMaxLength(info.max_password_len)

    def _set_connected(self, connected: bool) -> None:
        if not connected:
            self.current_port = None
            self.current_info = None
            self.selected_id = None
            self.repository.replace_all(())
            self._refresh_table()
            self.status_label.setText("Desconectado")
            self.info_label.setText("API: - | EEPROM: - | Itens: -")
            self.name_input.clear()
            self.username_input.clear()
            self.password_input.clear()

    def _set_controls_enabled(self, enabled: bool) -> None:
        form_enabled = enabled and not self.busy
        self.table.setEnabled(form_enabled)
        self.name_input.setEnabled(form_enabled)
        self.username_input.setEnabled(form_enabled)
        self.password_input.setEnabled(form_enabled)
        self.reveal_password.setEnabled(form_enabled)
        self.reveal_list_passwords.setEnabled(form_enabled)
        self.new_button.setEnabled(form_enabled)
        self.save_button.setEnabled(form_enabled and self.selected_id is not None)
        self.delete_button.setEnabled(form_enabled and self.selected_id is not None)
        self.sync_button.setEnabled(form_enabled)
        self.reconnect_button.setEnabled(not self.busy)

    def _update_info_label(self) -> None:
        info = self.current_info
        count = len(self.repository.list_credentials())
        if info is None:
            self.info_label.setText(f"API: - | EEPROM: - | Itens: {count}")
            return
        self.info_label.setText(
            f"API: {info.api_version} | EEPROM: {info.eeprom_version} | Itens: {count}/{info.max_items}"
        )

    def _toggle_password_visibility(self, checked: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.password_input.setEchoMode(mode)

    def _show_warning(self, message: str) -> None:
        QMessageBox.warning(self, "Arduino Credential Manager", message)


def mask_password(password: str) -> str:
    if not password:
        return ""
    return "*" * min(len(password), 12)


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
