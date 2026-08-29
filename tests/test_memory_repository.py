from __future__ import annotations

import unittest

from pc_client.models import Credential
from pc_client.repository import (
    CredentialNotFoundError,
    DuplicateCredentialError,
    MemoryCredentialRepository,
)
from pc_client.service import CredentialManager


class FakeTransport:
    def __init__(self, single_responses: list[str], stream_responses: list[list[str]]) -> None:
        self.single_responses = single_responses
        self.stream_responses = stream_responses
        self.commands: list[str] = []

    def open(self) -> None:
        return None

    def close(self) -> None:
        return None

    def transact(self, command: str) -> str:
        self.commands.append(command)
        return self.single_responses.pop(0)

    def transact_many(self, command, should_stop, max_lines=64):
        self.commands.append(command)
        lines = self.stream_responses.pop(0)
        if not should_stop(lines[-1]):
            raise AssertionError("Fake stream does not satisfy stop predicate.")
        return lines


class MemoryRepositoryTests(unittest.TestCase):
    def test_replace_all_preserves_device_order(self) -> None:
        repo = MemoryCredentialRepository([Credential(99, "Old", "old", "old")])

        repo.replace_all(
            [
                Credential(3, "Router", "admin", "senha"),
                Credential(1, "GitHub", "user", "token"),
            ]
        )

        self.assertEqual(
            repo.list_credentials(),
            [
                Credential(3, "Router", "admin", "senha"),
                Credential(1, "GitHub", "user", "token"),
            ],
        )

    def test_get_update_delete(self) -> None:
        repo = MemoryCredentialRepository([Credential(1, "A", "u", "p")])

        repo.update_credential(Credential(1, "B", "u2", "p2"))
        self.assertEqual(repo.get_credential(1), Credential(1, "B", "u2", "p2"))

        repo.delete_credential(1)
        self.assertEqual(repo.list_credentials(), [])
        with self.assertRaises(CredentialNotFoundError):
            repo.delete_credential(1)

    def test_rejects_duplicate_ids(self) -> None:
        with self.assertRaises(DuplicateCredentialError):
            MemoryCredentialRepository(
                [
                    Credential(1, "A", "u", "p"),
                    Credential(1, "B", "u", "p"),
                ]
            )

    def test_service_create_edit_delete_reflects_in_memory_store(self) -> None:
        repo = MemoryCredentialRepository()
        transport = FakeTransport(
            single_responses=["OK|C|7", "OK|E|7", "OK|D|7"],
            stream_responses=[
                ["OK|B|1|384|8|6", "ITEM|7|Portal|usuario|Senha123", "END|B"],
                ["OK|B|1|352|8|6", "ITEM|7|Portal|editado|Senha456", "END|B"],
                ["OK|B|0|512|8|6", "END|B"],
            ],
        )
        manager = CredentialManager(port="COM_TEST", repository=repo, transport=transport)

        self.assertEqual(
            manager.create_credential("Portal", "usuario", "Senha123"),
            Credential(7, "Portal", "usuario", "Senha123"),
        )
        self.assertEqual(repo.list_credentials(), [Credential(7, "Portal", "usuario", "Senha123")])

        self.assertEqual(
            manager.edit_credential(7, usuario="editado", senha="Senha456"),
            Credential(7, "Portal", "editado", "Senha456"),
        )
        self.assertEqual(repo.list_credentials(), [Credential(7, "Portal", "editado", "Senha456")])

        self.assertEqual(manager.delete_credential(7), Credential(7, "Portal", "editado", "Senha456"))
        self.assertEqual(repo.list_credentials(), [])


if __name__ == "__main__":
    unittest.main()
