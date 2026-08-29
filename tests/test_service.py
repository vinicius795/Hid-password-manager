from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Callable

from pc_client.models import Credential
from pc_client.repository import CredentialRepository
from pc_client.service import CredentialManager, DeviceRejectedError


class FakeTransport:
    def __init__(
        self,
        single_responses: list[str] | None = None,
        stream_responses: list[list[str]] | None = None,
    ) -> None:
        self.single_responses = single_responses or []
        self.stream_responses = stream_responses or []
        self.commands: list[str] = []

    def open(self) -> None:
        return None

    def close(self) -> None:
        return None

    def transact(self, command: str) -> str:
        self.commands.append(command)
        if not self.single_responses:
            raise AssertionError("No fake single-line response queued.")
        return self.single_responses.pop(0)

    def transact_many(
        self,
        command: str,
        should_stop: Callable[[str], bool],
        max_lines: int = 64,
    ) -> list[str]:
        self.commands.append(command)
        if not self.stream_responses:
            raise AssertionError("No fake stream response queued.")
        lines = self.stream_responses.pop(0)
        self.assert_stream_finished(lines, should_stop)
        return lines

    @staticmethod
    def assert_stream_finished(lines: list[str], should_stop: Callable[[str], bool]) -> None:
        if not lines or not should_stop(lines[-1]):
            raise AssertionError("Fake stream does not satisfy stop predicate.")


class ServiceTests(unittest.TestCase):
    def test_get_info(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = CredentialManager(
                port="COM_TEST",
                repository=CredentialRepository(Path(temp_dir) / "mirror.sqlite3"),
                transport=FakeTransport(single_responses=["OK|I|1|6|512|15|23|48|191"]),
            )

            info = manager.get_info()
            self.assertEqual(info.api_version, 1)
            self.assertEqual(info.free_bytes, 512)
            self.assertEqual(info.max_line_len, 191)

    def test_sync_from_device_replaces_local_mirror(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = CredentialRepository(Path(temp_dir) / "mirror.sqlite3")
            repo.insert_credential(Credential(99, "Old", "old", "old"))
            manager = CredentialManager(
                port="COM_TEST",
                repository=repo,
                transport=FakeTransport(
                    stream_responses=[
                        [
                            "OK|B|2|384|4|6",
                            "ITEM|1|GitHub|user@example.com|ghp_example",
                            r"ITEM|3|Router|admin|pa\|ss\\word",
                            "END|B",
                        ]
                    ]
                ),
            )

            dump = manager.sync_from_device()
            self.assertEqual(dump.count, 2)
            self.assertEqual(manager.last_dump, dump)
            self.assertEqual(
                repo.list_credentials(),
                [
                    Credential(1, "GitHub", "user@example.com", "ghp_example"),
                    Credential(3, "Router", "admin", r"pa|ss\word"),
                ],
            )

    def test_create_edit_delete_refreshes_from_device(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = CredentialRepository(Path(temp_dir) / "mirror.sqlite3")
            transport = FakeTransport(
                single_responses=["OK|C|12", "OK|E|12", "OK|D|12"],
                stream_responses=[
                    [
                        "OK|B|1|384|13|6",
                        "ITEM|12|Portal|usuario|Senha123",
                        "END|B",
                    ],
                    [
                        "OK|B|1|352|13|6",
                        "ITEM|12|Portal|novo.usuario|Senha123",
                        "END|B",
                    ],
                    [
                        "OK|B|0|512|13|6",
                        "END|B",
                    ],
                ],
            )
            manager = CredentialManager(
                port="COM_TEST",
                repository=repo,
                transport=transport,
            )

            created = manager.create_credential("Portal", "usuario", "Senha123")
            self.assertEqual(created, Credential(12, "Portal", "usuario", "Senha123"))
            self.assertIsNotNone(manager.last_dump)
            self.assertEqual(manager.last_dump.free_bytes, 384)

            updated = manager.edit_credential(12, usuario="novo.usuario")
            self.assertEqual(updated, Credential(12, "Portal", "novo.usuario", "Senha123"))
            self.assertIsNotNone(manager.last_dump)
            self.assertEqual(manager.last_dump.free_bytes, 352)

            deleted = manager.delete_credential(12)
            self.assertEqual(deleted, Credential(12, "Portal", "novo.usuario", "Senha123"))
            self.assertIsNotNone(manager.last_dump)
            self.assertEqual(manager.last_dump.free_bytes, 512)
            self.assertEqual(repo.list_credentials(), [])

            self.assertEqual(
                transport.commands,
                [
                    "C|Portal|usuario|Senha123",
                    "B",
                    "E|12||novo.usuario|",
                    "B",
                    "D|12",
                    "B",
                ],
            )

    def test_device_error_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = CredentialManager(
                port="COM_TEST",
                repository=CredentialRepository(Path(temp_dir) / "mirror.sqlite3"),
                transport=FakeTransport(single_responses=["ERR|E|NF"]),
            )

            with self.assertRaises(DeviceRejectedError):
                manager.edit_credential(99, usuario="novo.usuario")


if __name__ == "__main__":
    unittest.main()
