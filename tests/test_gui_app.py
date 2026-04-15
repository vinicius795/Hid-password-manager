from __future__ import annotations

import unittest

from pc_client.gui_app import mask_password, validate_credential_values
from pc_client.models import ApiInfo


INFO = ApiInfo(
    api_version=1,
    eeprom_version=6,
    max_items=8,
    max_name_len=15,
    max_username_len=23,
    max_password_len=48,
    max_line_len=191,
)


class GuiAppTests(unittest.TestCase):
    def test_mask_password_limits_visible_length(self) -> None:
        self.assertEqual(mask_password("Senha123"), "********")
        self.assertEqual(mask_password("x" * 20), "*" * 12)

    def test_validate_credential_values_accepts_valid_ascii_values(self) -> None:
        validate_credential_values("Portal", "usuario", "Senha123", INFO)

    def test_validate_credential_values_rejects_empty_values(self) -> None:
        with self.assertRaises(ValueError):
            validate_credential_values("", "usuario", "Senha123", INFO)

    def test_validate_credential_values_rejects_non_ascii_values(self) -> None:
        with self.assertRaises(ValueError):
            validate_credential_values("Portal", "usu\u00e1rio", "Senha123", INFO)

    def test_validate_credential_values_rejects_values_over_device_limits(self) -> None:
        with self.assertRaises(ValueError):
            validate_credential_values("N" * 16, "usuario", "Senha123", INFO)


if __name__ == "__main__":
    unittest.main()
