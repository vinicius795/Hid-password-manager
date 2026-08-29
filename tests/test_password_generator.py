from __future__ import annotations

import random
import unittest

from pc_client.password_generator import (
    DIGIT_CHARS,
    LOWERCASE_CHARS,
    SPECIAL_CHARS,
    UPPERCASE_CHARS,
    PasswordGenerationError,
    PasswordGenerationOptions,
    generate_password,
)


class PasswordGeneratorTests(unittest.TestCase):
    def test_generate_password_uses_selected_sets(self) -> None:
        password = generate_password(
            PasswordGenerationOptions(length=16),
            rng=random.Random(123),
        )

        self.assertEqual(len(password), 16)
        self.assertTrue(any(char in LOWERCASE_CHARS for char in password))
        self.assertTrue(any(char in UPPERCASE_CHARS for char in password))
        self.assertTrue(any(char in DIGIT_CHARS for char in password))
        self.assertTrue(any(char in SPECIAL_CHARS for char in password))

    def test_generate_password_can_use_single_set(self) -> None:
        password = generate_password(
            PasswordGenerationOptions(
                length=12,
                use_lowercase=False,
                use_uppercase=False,
                use_digits=True,
                use_special=False,
            ),
            rng=random.Random(123),
        )

        self.assertEqual(len(password), 12)
        self.assertTrue(all(char in DIGIT_CHARS for char in password))

    def test_generate_password_rejects_missing_sets(self) -> None:
        with self.assertRaises(PasswordGenerationError):
            generate_password(
                PasswordGenerationOptions(
                    length=12,
                    use_lowercase=False,
                    use_uppercase=False,
                    use_digits=False,
                    use_special=False,
                )
            )

    def test_generate_password_rejects_length_shorter_than_selected_sets(self) -> None:
        with self.assertRaises(PasswordGenerationError):
            generate_password(PasswordGenerationOptions(length=3))


if __name__ == "__main__":
    unittest.main()
