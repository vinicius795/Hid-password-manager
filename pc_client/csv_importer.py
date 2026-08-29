from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from .models import ApiInfo


@dataclass(frozen=True, slots=True)
class ImportCandidate:
    name: str
    username: str
    password: str
    source_row: int


@dataclass(frozen=True, slots=True)
class SkippedImportRow:
    source_row: int
    reason: str


@dataclass(frozen=True, slots=True)
class ImportParseResult:
    candidates: tuple[ImportCandidate, ...]
    skipped: tuple[SkippedImportRow, ...]


def parse_password_csv(path: str | Path, info: ApiInfo) -> ImportParseResult:
    csv_path = Path(path)
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample)
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(handle, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError("CSV sem cabecalho.")

        candidates: list[ImportCandidate] = []
        skipped: list[SkippedImportRow] = []
        for source_row, row in enumerate(reader, start=2):
            candidate, reason = _row_to_candidate(row, source_row, info)
            if candidate is None:
                skipped.append(SkippedImportRow(source_row, reason or "linha ignorada"))
                continue
            candidates.append(candidate)

    return ImportParseResult(candidates=tuple(candidates), skipped=tuple(skipped))


def _row_to_candidate(
    row: dict[str, str],
    source_row: int,
    info: ApiInfo,
) -> tuple[ImportCandidate | None, str | None]:
    normalized_row = {(key or "").strip().lower(): (value or "").strip() for key, value in row.items()}

    if normalized_row.get("type") and normalized_row.get("type") != "password":
        return None, "tipo nao importavel"

    username = normalized_row.get("username", "")
    password = normalized_row.get("password", "")
    name = _derive_name(normalized_row)

    if not name:
        return None, "nome ausente"
    if not username:
        return None, "usuario ausente"
    if not password:
        return None, "senha ausente"

    name = name[: info.max_name_len]
    if len(username) > info.max_username_len:
        return None, f"usuario maior que {info.max_username_len}"
    if len(password) > info.max_password_len:
        return None, f"senha maior que {info.max_password_len}"
    if not _is_ascii(name) or not _is_ascii(username) or not _is_ascii(password):
        return None, "campo nao ASCII"

    return ImportCandidate(name=name, username=username, password=password, source_row=source_row), None


def _derive_name(row: dict[str, str]) -> str:
    name = row.get("name", "")
    if name:
        return name

    url = row.get("url", "")
    if not url:
        return ""

    parsed = urlparse(url)
    return parsed.hostname or url


def _is_ascii(value: str) -> bool:
    try:
        value.encode("ascii")
    except UnicodeEncodeError:
        return False
    return True
