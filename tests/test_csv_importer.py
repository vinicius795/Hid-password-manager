from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pc_client.csv_importer import parse_password_csv
from pc_client.models import ApiInfo


INFO = ApiInfo(
    api_version=1,
    eeprom_version=6,
    free_bytes=512,
    max_name_len=15,
    max_username_len=23,
    max_password_len=48,
    max_line_len=191,
)


class CsvImporterTests(unittest.TestCase):
    def test_parse_google_passwords_csv(self) -> None:
        csv_path = _write_csv(
            self,
            "name,url,username,password,note\n"
            "example.com,https://example.com,user@example.com,Senha123,\n"
        )

        result = parse_password_csv(csv_path, INFO)

        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].name, "example.com")
        self.assertEqual(result.candidates[0].username, "user@example.com")
        self.assertEqual(result.candidates[0].password, "Senha123")
        self.assertEqual(result.skipped, ())

    def test_parse_nordpass_skips_non_password_types(self) -> None:
        csv_path = _write_csv(
            self,
            "name,url,username,password,type\n"
            "Folder,,,folderpass,folder\n"
            "Portal,https://portal.local,usuario,Senha123,password\n"
        )

        result = parse_password_csv(csv_path, INFO)

        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].name, "Portal")
        self.assertEqual(len(result.skipped), 1)
        self.assertEqual(result.skipped[0].reason, "tipo nao importavel")

    def test_parse_truncates_name_but_rejects_long_username_or_password(self) -> None:
        csv_path = _write_csv(
            self,
            "name,url,username,password,type\n"
            "NomeMuitoGrandeParaTela,,usuario,Senha123,password\n"
            "Portal,,usuario_muito_grande_para_placa,Senha123,password\n"
            "Portal2,,usuario,%s,password\n" % ("S" * 49)
        )

        result = parse_password_csv(csv_path, INFO)

        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].name, "NomeMuitoGrande")
        self.assertEqual(len(result.skipped), 2)

    def test_parse_rejects_non_ascii_fields(self) -> None:
        csv_path = _write_csv(
            self,
            "name,url,username,password,type\n"
            "Portal,,usu\u00e1rio,Senha123,password\n"
        )

        result = parse_password_csv(csv_path, INFO)

        self.assertEqual(result.candidates, ())
        self.assertEqual(result.skipped[0].reason, "campo nao ASCII")


def _write_csv(testcase: unittest.TestCase, content: str) -> Path:
    temp_dir = tempfile.TemporaryDirectory()
    testcase.addCleanup(temp_dir.cleanup)
    path = Path(temp_dir.name) / "passwords.csv"
    path.write_text(content, encoding="utf-8")
    return path


if __name__ == "__main__":
    unittest.main()
