from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication

from pc_client.csv_importer import ImportCandidate, ImportParseResult
from pc_client.gui_app import (
    DARK_THEME,
    ImportPreviewDialog,
    LIGHT_THEME,
    api_info_with_dump_free_bytes,
    build_stylesheet,
    estimate_credential_bytes,
    load_saved_theme,
    mask_password,
    next_theme,
    next_table_sort_state,
    save_theme,
    sort_credentials_for_table,
    validate_credential_values,
)
from pc_client.models import ApiInfo, BackupDump, Credential


INFO = ApiInfo(
    api_version=1,
    eeprom_version=6,
    free_bytes=512,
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

    def test_estimate_credential_bytes_uses_ascii_payload_plus_overhead(self) -> None:
        self.assertEqual(estimate_credential_bytes("", "", ""), 0)
        self.assertEqual(estimate_credential_bytes("Portal", "usuario", "Senha123"), 29)

    def test_api_info_uses_backup_dump_free_bytes(self) -> None:
        dump = BackupDump(
            count=1,
            free_bytes=384,
            next_id=2,
            eeprom_version=7,
            credentials=(Credential(1, "Portal", "usuario", "Senha123"),),
        )

        updated = api_info_with_dump_free_bytes(INFO, dump)

        self.assertEqual(updated.free_bytes, 384)
        self.assertEqual(updated.eeprom_version, 7)
        self.assertEqual(updated.max_password_len, INFO.max_password_len)

    def test_import_preview_select_all_respects_free_bytes(self) -> None:
        _get_app()
        dialog = ImportPreviewDialog(_import_result(3), free_bytes=54)
        self.addCleanup(dialog.deleteLater)

        self.assertTrue(dialog.select_all_checkbox.isChecked())
        self.assertEqual([item.source_row for item in dialog.selected_candidates()], [2, 3])

        dialog.select_all_checkbox.setChecked(False)
        self.assertEqual(dialog.selected_candidates(), [])

        dialog.select_all_checkbox.setChecked(True)
        self.assertEqual([item.source_row for item in dialog.selected_candidates()], [2, 3])

    def test_import_preview_select_all_follows_manual_row_changes(self) -> None:
        _get_app()
        dialog = ImportPreviewDialog(_import_result(2), free_bytes=100)
        self.addCleanup(dialog.deleteLater)

        self.assertTrue(dialog.select_all_checkbox.isChecked())

        first_checkbox = dialog.table.item(0, 0)
        self.assertIsNotNone(first_checkbox)
        first_checkbox.setCheckState(Qt.CheckState.Unchecked)

        self.assertFalse(dialog.select_all_checkbox.isChecked())
        self.assertEqual([item.source_row for item in dialog.selected_candidates()], [3])

    def test_import_preview_blocks_selection_over_free_bytes(self) -> None:
        _get_app()
        dialog = ImportPreviewDialog(_import_result(1), free_bytes=10)
        self.addCleanup(dialog.deleteLater)

        checkbox = dialog.table.item(0, 0)
        self.assertIsNotNone(checkbox)
        checkbox.setCheckState(Qt.CheckState.Checked)

        self.assertFalse(dialog.import_button.isEnabled())

    def test_table_sort_state_cycles_id_from_descending_to_default(self) -> None:
        self.assertEqual(next_table_sort_state(None, None, 0), (0, "desc"))
        self.assertEqual(next_table_sort_state(0, "desc", 0), (0, "asc"))
        self.assertEqual(next_table_sort_state(0, "asc", 0), (None, None))

    def test_table_sort_state_cycles_text_from_alphabetical_to_default(self) -> None:
        self.assertEqual(next_table_sort_state(None, None, 1), (1, "asc"))
        self.assertEqual(next_table_sort_state(1, "asc", 1), (1, "desc"))
        self.assertEqual(next_table_sort_state(1, "desc", 1), (None, None))

    def test_sort_credentials_for_table_preserves_default_order(self) -> None:
        credentials = _credentials_for_sorting()

        result = sort_credentials_for_table(credentials, None, None)

        self.assertEqual([credential.id for credential in result], [2, 10, 1])

    def test_sort_credentials_for_table_sorts_id_numerically(self) -> None:
        credentials = _credentials_for_sorting()

        descending = sort_credentials_for_table(credentials, 0, "desc")
        ascending = sort_credentials_for_table(credentials, 0, "asc")

        self.assertEqual([credential.id for credential in descending], [10, 2, 1])
        self.assertEqual([credential.id for credential in ascending], [1, 2, 10])

    def test_sort_credentials_for_table_sorts_text_case_insensitively(self) -> None:
        credentials = _credentials_for_sorting()

        by_name = sort_credentials_for_table(credentials, 1, "asc")
        by_username = sort_credentials_for_table(credentials, 2, "asc")

        self.assertEqual([credential.id for credential in by_name], [10, 2, 1])
        self.assertEqual([credential.id for credential in by_username], [1, 10, 2])

    def test_load_saved_theme_defaults_to_light(self) -> None:
        settings = _theme_settings(self)

        self.assertEqual(load_saved_theme(settings), LIGHT_THEME)

    def test_next_theme_toggles_between_light_and_dark(self) -> None:
        self.assertEqual(next_theme(LIGHT_THEME), DARK_THEME)
        self.assertEqual(next_theme(DARK_THEME), LIGHT_THEME)

    def test_save_theme_persists_and_reloads(self) -> None:
        settings = _theme_settings(self)
        save_theme(settings, DARK_THEME)

        reloaded = QSettings(settings.fileName(), QSettings.Format.IniFormat)

        self.assertEqual(load_saved_theme(reloaded), DARK_THEME)

    def test_build_stylesheet_uses_selected_palette(self) -> None:
        self.assertIn("#F7FAF8", build_stylesheet(LIGHT_THEME))
        self.assertIn("#101513", build_stylesheet(DARK_THEME))


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _import_result(count: int) -> ImportParseResult:
    return ImportParseResult(
        candidates=tuple(
            ImportCandidate(
                name=f"Portal {index}",
                username=f"user{index}",
                password=f"Senha{index}",
                source_row=index + 2,
            )
            for index in range(count)
        ),
        skipped=(),
    )


def _credentials_for_sorting() -> tuple[Credential, ...]:
    return (
        Credential(id=2, name="Beta", username="maria", password="b"),
        Credential(id=10, name="alpha", username="joao", password="a"),
        Credential(id=1, name="Gamma", username="ana", password="c"),
    )


def _theme_settings(testcase: unittest.TestCase) -> QSettings:
    temp_dir = tempfile.TemporaryDirectory()
    testcase.addCleanup(temp_dir.cleanup)
    return QSettings(
        str(Path(temp_dir.name) / "settings.ini"),
        QSettings.Format.IniFormat,
    )


if __name__ == "__main__":
    unittest.main()
