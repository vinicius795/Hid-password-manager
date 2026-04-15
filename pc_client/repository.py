from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Protocol

from .models import Credential

DEFAULT_APP_DIR = "ArduinoCredentialPC"
DEFAULT_DB_FILENAME = "credentials.sqlite3"


class RepositoryError(RuntimeError):
    pass


class DuplicateCredentialError(RepositoryError):
    pass


class CredentialNotFoundError(RepositoryError):
    pass


class CredentialStore(Protocol):
    def list_credentials(self) -> list[Credential]:
        raise NotImplementedError

    def get_credential(self, credential_id: int) -> Credential | None:
        raise NotImplementedError

    def insert_credential(self, credential: Credential) -> None:
        raise NotImplementedError

    def update_credential(self, credential: Credential) -> None:
        raise NotImplementedError

    def delete_credential(self, credential_id: int) -> None:
        raise NotImplementedError

    def replace_all(self, credentials: list[Credential] | tuple[Credential, ...]) -> None:
        raise NotImplementedError


class CredentialRepository:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def list_credentials(self) -> list[Credential]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, name, username, password
                FROM credentials
                ORDER BY name COLLATE NOCASE ASC, id ASC
                """
            ).fetchall()
        return [self._row_to_credential(row) for row in rows]

    def get_credential(self, credential_id: int) -> Credential | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, name, username, password
                FROM credentials
                WHERE id = ?
                """,
                (credential_id,),
            ).fetchone()
        return None if row is None else self._row_to_credential(row)

    def insert_credential(self, credential: Credential) -> None:
        with self._connect() as connection:
            try:
                connection.execute(
                    """
                    INSERT INTO credentials (id, name, username, password)
                    VALUES (?, ?, ?, ?)
                    """,
                    (credential.id, credential.name, credential.username, credential.password),
                )
            except sqlite3.IntegrityError as exc:
                raise DuplicateCredentialError(
                    f"Credential id {credential.id} already exists in the local mirror."
                ) from exc

    def update_credential(self, credential: Credential) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE credentials
                SET name = ?, username = ?, password = ?
                WHERE id = ?
                """,
                (credential.name, credential.username, credential.password, credential.id),
            )
            if cursor.rowcount == 0:
                raise CredentialNotFoundError(
                    f"Credential id {credential.id} does not exist in the local mirror."
                )

    def delete_credential(self, credential_id: int) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM credentials WHERE id = ?",
                (credential_id,),
            )
            if cursor.rowcount == 0:
                raise CredentialNotFoundError(
                    f"Credential id {credential_id} does not exist in the local mirror."
                )

    def replace_all(self, credentials: list[Credential] | tuple[Credential, ...]) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM credentials")
            connection.executemany(
                """
                INSERT INTO credentials (id, name, username, password)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (credential.id, credential.name, credential.username, credential.password)
                    for credential in credentials
                ],
            )

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS credentials (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    username TEXT NOT NULL,
                    password TEXT NOT NULL
                )
                """
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    @staticmethod
    def _row_to_credential(row: sqlite3.Row) -> Credential:
        return Credential(
            id=int(row["id"]),
            name=str(row["name"]),
            username=str(row["username"]),
            password=str(row["password"]),
        )


class MemoryCredentialRepository:
    def __init__(self, credentials: list[Credential] | tuple[Credential, ...] = ()) -> None:
        self._credentials: dict[int, Credential] = {}
        self._order: list[int] = []
        self.replace_all(credentials)

    def list_credentials(self) -> list[Credential]:
        return [self._credentials[credential_id] for credential_id in self._order]

    def get_credential(self, credential_id: int) -> Credential | None:
        return self._credentials.get(credential_id)

    def insert_credential(self, credential: Credential) -> None:
        if credential.id in self._credentials:
            raise DuplicateCredentialError(
                f"Credential id {credential.id} already exists in the local mirror."
            )
        self._credentials[credential.id] = credential
        self._order.append(credential.id)

    def update_credential(self, credential: Credential) -> None:
        if credential.id not in self._credentials:
            raise CredentialNotFoundError(
                f"Credential id {credential.id} does not exist in the local mirror."
            )
        self._credentials[credential.id] = credential

    def delete_credential(self, credential_id: int) -> None:
        if credential_id not in self._credentials:
            raise CredentialNotFoundError(
                f"Credential id {credential_id} does not exist in the local mirror."
            )
        del self._credentials[credential_id]
        self._order = [current_id for current_id in self._order if current_id != credential_id]

    def replace_all(self, credentials: list[Credential] | tuple[Credential, ...]) -> None:
        next_credentials: dict[int, Credential] = {}
        next_order: list[int] = []

        for credential in credentials:
            if credential.id in next_credentials:
                raise DuplicateCredentialError(
                    f"Credential id {credential.id} already exists in the local mirror."
                )
            next_credentials[credential.id] = credential
            next_order.append(credential.id)

        self._credentials = next_credentials
        self._order = next_order


def default_database_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / DEFAULT_APP_DIR / DEFAULT_DB_FILENAME
    return Path.home() / ".arduino_credential_pc" / DEFAULT_DB_FILENAME
