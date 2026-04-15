from __future__ import annotations

import unittest

from pc_client.protocol import (
    CommandTooLongError,
    build_create_command,
    build_delete_command,
    build_edit_command,
    escape_text,
    parse_response,
)


class ProtocolTests(unittest.TestCase):
    def test_escape_text_supports_firmware_sequences(self) -> None:
        self.assertEqual(
            escape_text("A|\n\r\t\b\\"),
            r"A\|\n\r\t\b\\",
        )

    def test_build_edit_command_uses_empty_fields_for_no_change(self) -> None:
        self.assertEqual(
            build_edit_command(3, name=None, username="novo.usuario", password=""),
            "E|3||novo.usuario|",
        )

    def test_build_delete_command(self) -> None:
        self.assertEqual(build_delete_command(12), "D|12")

    def test_create_command_enforces_line_limit(self) -> None:
        with self.assertRaises(CommandTooLongError):
            build_create_command("A" * 92, "", "")

    def test_parse_ok_response(self) -> None:
        response = parse_response("OK|C|12")
        self.assertEqual(response.status, "OK")
        self.assertEqual(response.command, "C")
        self.assertEqual(response.credential_id, 12)

    def test_parse_err_response_without_id(self) -> None:
        response = parse_response("ERR|E")
        self.assertEqual(response.status, "ERR")
        self.assertEqual(response.command, "E")
        self.assertIsNone(response.credential_id)


if __name__ == "__main__":
    unittest.main()
