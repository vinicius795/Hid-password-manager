from __future__ import annotations

from pathlib import Path

from .models import ApiInfo, BackupDump, Credential
from .protocol import (
    DeviceResponse,
    ProtocolError,
    build_backup_command,
    build_backup_dump,
    build_create_command,
    build_delete_command,
    build_edit_command,
    build_info_command,
    is_backup_end_line,
    is_error_line,
    parse_backup_header,
    parse_info_response,
    parse_item_line,
    parse_response,
)
from .repository import CredentialRepository, CredentialStore, default_database_path
from .transport import SerialLineTransport

ERROR_DESCRIPTIONS = {
    "UN": "unknown command",
    "OV": "incoming line overflow",
    "FL": "wrong field count",
    "FU": "credential store full",
    "BI": "bad ID",
    "NF": "ID not found",
    "TL": "text field too long",
}


class ServiceError(RuntimeError):
    pass


class DeviceRejectedError(ServiceError):
    def __init__(self, command: str, error_code: str | None, response_line: str) -> None:
        self.command = command
        self.error_code = error_code
        description = ERROR_DESCRIPTIONS.get(error_code or "", "unknown device error")
        super().__init__(
            f"Device rejected command {command}: {error_code or '?'} ({description}); response={response_line!r}"
        )


class CredentialManager:
    def __init__(
        self,
        port: str,
        database_path: str | Path | None = None,
        timeout: float = 2.0,
        repository: CredentialStore | None = None,
        transport: SerialLineTransport | None = None,
    ) -> None:
        self.repository = repository or CredentialRepository(
            database_path or default_database_path()
        )
        self.transport = transport or SerialLineTransport(
            port=port,
            response_timeout=timeout,
        )
        self.last_dump: BackupDump | None = None

    def get_info(self) -> ApiInfo:
        response_line = self.transport.transact(build_info_command())
        self._ensure_ok(parse_response(response_line), expected_command="I", line=response_line)
        return parse_info_response(response_line)

    def backup_credentials(self) -> BackupDump:
        lines = self.transport.transact_many(
            build_backup_command(),
            should_stop=_is_backup_stream_finished,
            max_lines=64,
        )
        if not lines:
            raise ProtocolError("Backup response stream was empty.")

        first_response = parse_response(lines[0])
        self._ensure_ok(first_response, expected_command="B", line=lines[0])
        header = parse_backup_header(lines[0])

        credentials: list[Credential] = []
        saw_end = False
        for line in lines[1:]:
            if is_error_line(line):
                response = parse_response(line)
                self._ensure_ok(response, expected_command=response.command, line=line)
            if is_backup_end_line(line):
                saw_end = True
                break
            credentials.append(parse_item_line(line))

        if not saw_end:
            raise ProtocolError("Backup stream did not end with END|B.")

        return build_backup_dump(header, credentials)

    def sync_from_device(self) -> BackupDump:
        dump = self.backup_credentials()
        self.repository.replace_all(dump.credentials)
        self.last_dump = dump
        return dump

    def create_credential(self, nome: str, usuario: str, senha: str) -> Credential:
        command = build_create_command(nome, usuario, senha)
        response = self._send_command(command, expected_command="C")
        if response.credential_id == 0:
            raise ProtocolError("Device returned invalid credential id 0 for create.")

        self.sync_from_device()
        credential = self.repository.get_credential(int(response.credential_id))
        if credential is None:
            raise ProtocolError(
                f"Created credential id {response.credential_id} was not present in backup dump."
            )
        return credential

    def edit_credential(
        self,
        credential_id: int,
        nome: str | None = None,
        usuario: str | None = None,
        senha: str | None = None,
    ) -> Credential:
        normalized_nome = _normalize_patch_value(nome)
        normalized_usuario = _normalize_patch_value(usuario)
        normalized_senha = _normalize_patch_value(senha)

        command = build_edit_command(
            credential_id,
            name=normalized_nome,
            username=normalized_usuario,
            password=normalized_senha,
        )
        response = self._send_command(command, expected_command="E")
        if response.credential_id != credential_id:
            raise ProtocolError(
                f"Device acknowledged edit for id {response.credential_id}, expected {credential_id}."
            )

        self.sync_from_device()
        credential = self.repository.get_credential(credential_id)
        if credential is None:
            raise ProtocolError(
                f"Edited credential id {credential_id} was not present in backup dump."
            )
        return credential

    def delete_credential(self, credential_id: int) -> Credential | None:
        previous = self.repository.get_credential(credential_id)
        command = build_delete_command(credential_id)
        response = self._send_command(command, expected_command="D")
        if response.credential_id != credential_id:
            raise ProtocolError(
                f"Device acknowledged delete for id {response.credential_id}, expected {credential_id}."
            )

        self.sync_from_device()
        return previous

    def list_credentials(self) -> list[Credential]:
        return self.repository.list_credentials()

    def get_credential(self, credential_id: int) -> Credential | None:
        return self.repository.get_credential(credential_id)

    def close(self) -> None:
        self.transport.close()

    def __enter__(self) -> "CredentialManager":
        self.transport.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _send_command(self, command: str, expected_command: str) -> DeviceResponse:
        response_line = self.transport.transact(command)
        response = parse_response(response_line)
        self._ensure_ok(response, expected_command=expected_command, line=response_line)
        return response

    @staticmethod
    def _ensure_ok(response: DeviceResponse, expected_command: str, line: str) -> None:
        if response.command != expected_command and response.command != "?":
            raise ProtocolError(
                f"Unexpected response command {response.command!r}, expected {expected_command!r}."
            )
        if response.status != "OK":
            raise DeviceRejectedError(response.command, response.error_code, line)


def _normalize_patch_value(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return value


def _is_backup_stream_finished(line: str) -> bool:
    return is_backup_end_line(line) or is_error_line(line)
