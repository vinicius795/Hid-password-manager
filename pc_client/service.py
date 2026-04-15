from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .models import Credential
from .protocol import (
    DeviceResponse,
    ProtocolError,
    build_create_command,
    build_delete_command,
    build_edit_command,
    parse_response,
)
from .repository import CredentialNotFoundError, CredentialRepository, default_database_path
from .transport import SerialLineTransport


class ServiceError(RuntimeError):
    pass


class DeviceRejectedError(ServiceError):
    pass


class CredentialManager:
    def __init__(
        self,
        port: str,
        database_path: str | Path | None = None,
        timeout: float = 2.0,
        repository: CredentialRepository | None = None,
        transport: SerialLineTransport | None = None,
    ) -> None:
        self.repository = repository or CredentialRepository(
            database_path or default_database_path()
        )
        self.transport = transport or SerialLineTransport(
            port=port,
            response_timeout=timeout,
        )

    def create_credential(self, nome: str, usuario: str, senha: str) -> Credential:
        command = build_create_command(nome, usuario, senha)
        response = self._send_command(command, expected_command="C")

        if response.credential_id == 0:
            raise DeviceRejectedError("Device returned id 0. Create failed on the board.")

        credential = Credential(
            id=int(response.credential_id),
            name=nome,
            username=usuario,
            password=senha,
        )
        self.repository.insert_credential(credential)
        return credential

    def edit_credential(
        self,
        credential_id: int,
        nome: str | None = None,
        usuario: str | None = None,
        senha: str | None = None,
    ) -> Credential:
        current = self.repository.get_credential(credential_id)
        if current is None:
            raise CredentialNotFoundError(
                f"Credential id {credential_id} was not found in the local mirror."
            )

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
            raise DeviceRejectedError(
                f"Device acknowledged edit for id {response.credential_id}, expected {credential_id}."
            )

        updated = replace(
            current,
            name=current.name if normalized_nome is None else normalized_nome,
            username=current.username if normalized_usuario is None else normalized_usuario,
            password=current.password if normalized_senha is None else normalized_senha,
        )
        self.repository.update_credential(updated)
        return updated

    def delete_credential(self, credential_id: int) -> Credential:
        current = self.repository.get_credential(credential_id)
        if current is None:
            raise CredentialNotFoundError(
                f"Credential id {credential_id} was not found in the local mirror."
            )

        command = build_delete_command(credential_id)
        response = self._send_command(command, expected_command="D")
        if response.credential_id != credential_id:
            raise DeviceRejectedError(
                f"Device acknowledged delete for id {response.credential_id}, expected {credential_id}."
            )

        self.repository.delete_credential(credential_id)
        return current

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
        if response.command != expected_command:
            raise ProtocolError(
                f"Unexpected response command {response.command!r}, expected {expected_command!r}."
            )
        if response.status != "OK":
            raise DeviceRejectedError(
                f"Device rejected command {expected_command}: {response_line!r}"
            )
        return response


def _normalize_patch_value(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return value
