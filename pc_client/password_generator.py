from __future__ import annotations

import secrets
from dataclasses import dataclass
from random import Random

LOWERCASE_CHARS = "abcdefghijklmnopqrstuvwxyz"
UPPERCASE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGIT_CHARS = "0123456789"
SPECIAL_CHARS = "!@#$%^&*()-_=+[]{};:,.?/"
DEFAULT_PASSWORD_LENGTH = 16


class PasswordGenerationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class PasswordGenerationOptions:
    length: int = DEFAULT_PASSWORD_LENGTH
    use_lowercase: bool = True
    use_uppercase: bool = True
    use_digits: bool = True
    use_special: bool = True


def generate_password(
    options: PasswordGenerationOptions,
    rng: Random | secrets.SystemRandom | None = None,
) -> str:
    selected_sets = _selected_character_sets(options)
    if options.length <= 0:
        raise PasswordGenerationError("O tamanho da senha deve ser maior que zero.")
    if not selected_sets:
        raise PasswordGenerationError("Selecione ao menos um conjunto de caracteres.")
    if options.length < len(selected_sets):
        raise PasswordGenerationError(
            "O tamanho da senha deve ser pelo menos igual ao numero de conjuntos selecionados."
        )

    random_source = rng or secrets.SystemRandom()
    password_chars = [random_source.choice(characters) for characters in selected_sets]
    all_characters = "".join(selected_sets)

    remaining_length = options.length - len(password_chars)
    password_chars.extend(random_source.choice(all_characters) for _ in range(remaining_length))
    random_source.shuffle(password_chars)
    return "".join(password_chars)


def _selected_character_sets(options: PasswordGenerationOptions) -> list[str]:
    selected: list[str] = []
    if options.use_lowercase:
        selected.append(LOWERCASE_CHARS)
    if options.use_uppercase:
        selected.append(UPPERCASE_CHARS)
    if options.use_digits:
        selected.append(DIGIT_CHARS)
    if options.use_special:
        selected.append(SPECIAL_CHARS)
    return selected
