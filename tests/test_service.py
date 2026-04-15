from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pc_client.repository import CredentialNotFoundError, CredentialRepository
from pc_client.service import CredentialManager


class FakeTransport:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.commands: list[str] = []

    def open(self) -> None:
        return None

    def close(self) -> None:
        return None

    def transact(self, command: str) -> str:
        self.commands.append(command)
        if not self.responses:
            raise AssertionError("No fake response queued.")
        return self.responses.pop(0)


class ServiceTests(unittest.TestCase):
    def test_create_edit_delete_updates_local_mirror(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = CredentialRepository(Path(temp_dir) / "mirror.sqlite3")
            transport = FakeTransport(["OK|C|12", "OK|E|12", "OK|D|12"])
            manager = CredentialManager(
                port="COM_TEST",
                repository=repo,
                transport=transport,
            )

            created = manager.create_credential("Portal", "usuario", "Senha123")
            self.assertEqual(created.id, 12)
            self.assertEqual(repo.get_credential(12), created)

            updated = manager.edit_credential(12, usuario="novo.usuario")
            self.assertEqual(updated.username, "novo.usuario")
            self.assertEqual(repo.get_credential(12), updated)

            deleted = manager.delete_credential(12)
            self.assertEqual(deleted.id, 12)
            self.assertIsNone(repo.get_credential(12))

            self.assertEqual(
                transport.commands,
                [
                    "C|Portal|usuario|Senha123",
                    "E|12||novo.usuario|",
                    "D|12",
                ],
            )

    def test_edit_requires_existing_local_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = CredentialRepository(Path(temp_dir) / "mirror.sqlite3")
            manager = CredentialManager(
                port="COM_TEST",
                repository=repo,
                transport=FakeTransport([]),
            )

            with self.assertRaises(CredentialNotFoundError):
                manager.edit_credential(99, usuario="novo.usuario")


if __name__ == "__main__":
    unittest.main()
