from __future__ import annotations

import unittest

from pc_client.protocol import (
    CommandTooLongError,
    build_backup_command,
    build_create_command,
    build_delete_command,
    build_edit_command,
    build_info_command,
    escape_text,
    parse_backup_header,
    parse_info_response,
    parse_item_line,
    parse_response,
    split_escaped_fields,
    unescape_text,
)


class ProtocolTests(unittest.TestCase):
    def test_escape_text_supports_firmware_sequences(self) -> None:
        self.assertEqual(
            escape_text("A|\n\r\t\b\\"),
            r"A\|\n\r\t\b\\",
        )

    def test_unescape_text_supports_dump_sequences(self) -> None:
        self.assertEqual(unescape_text(r"pa\|ss\\word"), r"pa|ss\word")

    def test_split_fields_respects_escaped_pipe(self) -> None:
        self.assertEqual(
            split_escaped_fields(r"ITEM|3|Router|admin|pa\|ss\\word"),
            ["ITEM", "3", "Router", "admin", r"pa\|ss\\word"],
        )

    def test_split_fields_preserves_text_spaces(self) -> None:
        self.assertEqual(
            split_escaped_fields("ITEM|3| Router |admin|pass  \r\n"),
            ["ITEM", "3", " Router ", "admin", "pass  "],
        )

    def test_build_info_and_backup_commands(self) -> None:
        self.assertEqual(build_info_command(), "I")
        self.assertEqual(build_backup_command(), "B")

    def test_build_edit_command_uses_empty_fields_for_no_change(self) -> None:
        self.assertEqual(
            build_edit_command(3, name=None, username="novo.usuario", password=""),
            "E|3||novo.usuario|",
        )

    def test_build_delete_command(self) -> None:
        self.assertEqual(build_delete_command(12), "D|12")

    def test_create_command_enforces_line_limit(self) -> None:
        with self.assertRaises(CommandTooLongError):
            build_create_command("A" * 188, "", "")

    def test_parse_create_response(self) -> None:
        response = parse_response("OK|C|12")
        self.assertEqual(response.status, "OK")
        self.assertEqual(response.command, "C")
        self.assertEqual(response.credential_id, 12)

    def test_parse_err_response_with_code(self) -> None:
        response = parse_response("ERR|E|NF")
        self.assertEqual(response.status, "ERR")
        self.assertEqual(response.command, "E")
        self.assertEqual(response.error_code, "NF")

    def test_parse_info_response(self) -> None:
        info = parse_info_response("OK|I|1|6|512|15|23|48|191")
        self.assertEqual(info.api_version, 1)
        self.assertEqual(info.eeprom_version, 6)
        self.assertEqual(info.free_bytes, 512)
        self.assertEqual(info.max_line_len, 191)

    def test_parse_backup_header(self) -> None:
        header = parse_backup_header("OK|B|2|384|4|6")
        self.assertEqual(header.count, 2)
        self.assertEqual(header.free_bytes, 384)
        self.assertEqual(header.next_id, 4)
        self.assertEqual(header.eeprom_version, 6)

    def test_parse_item_line_unescapes_text_fields(self) -> None:
        credential = parse_item_line(r"ITEM|3|Router|admin|pa\|ss\\word")
        self.assertEqual(credential.id, 3)
        self.assertEqual(credential.name, "Router")
        self.assertEqual(credential.username, "admin")
        self.assertEqual(credential.password, r"pa|ss\word")


if __name__ == "__main__":
    unittest.main()
