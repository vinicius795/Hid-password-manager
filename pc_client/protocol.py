from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from .models import ApiInfo, BackupDump, Credential

MAX_COMMAND_BYTES: Final[int] = 191
BAUDRATE: Final[int] = 115200
LINE_TERMINATOR: Final[str] = "\n"
SUPPORTED_COMMANDS: Final[frozenset[str]] = frozenset({"I", "B", "C", "E", "D"})
SUPPORTED_RESPONSE_COMMANDS: Final[frozenset[str]] = SUPPORTED_COMMANDS | frozenset({"?"})

_ESCAPE_MAP: Final[dict[str, str]] = {
    "\n": r"\n",
    "\r": r"\r",
    "\t": r"\t",
    "\b": r"\b",
    "\\": r"\\",
    "|": r"\|",
}

_UNESCAPE_MAP: Final[dict[str, str]] = {
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "b": "\b",
    "|": "|",
    "\\": "\\",
}


class ProtocolError(ValueError):
    pass


class CommandTooLongError(ProtocolError):
    pass


@dataclass(frozen=True, slots=True)
class DeviceResponse:
    status: str
    command: str
    fields: tuple[str, ...]
    credential_id: int | None = None
    error_code: str | None = None


@dataclass(frozen=True, slots=True)
class BackupHeader:
    count: int
    max_items: int
    next_id: int
    eeprom_version: int


def escape_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Text fields must be strings.")
    return "".join(_ESCAPE_MAP.get(char, char) for char in value)


def unescape_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Text fields must be strings.")

    result: list[str] = []
    escaped = False
    for char in value:
        if escaped:
            result.append(_UNESCAPE_MAP.get(char, char))
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        result.append(char)

    if escaped:
        result.append("\\")

    return "".join(result)


def split_escaped_fields(line: str) -> list[str]:
    if not isinstance(line, str):
        raise TypeError("Protocol lines must be strings.")

    fields: list[str] = []
    current: list[str] = []
    escaped = False

    for char in line.rstrip("\r\n"):
        if escaped:
            current.append("\\")
            current.append(char)
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "|":
            fields.append("".join(current))
            current = []
            continue
        current.append(char)

    if escaped:
        current.append("\\")

    fields.append("".join(current))
    return fields


def build_info_command() -> str:
    return _build_command("I", [])


def build_backup_command() -> str:
    return _build_command("B", [])


def build_create_command(name: str, username: str, password: str) -> str:
    return _build_command("C", [escape_text(name), escape_text(username), escape_text(password)])


def build_edit_command(
    credential_id: int,
    name: str | None = None,
    username: str | None = None,
    password: str | None = None,
) -> str:
    fields = [
        str(_validate_id(credential_id)),
        _escape_optional_text(name),
        _escape_optional_text(username),
        _escape_optional_text(password),
    ]
    return _build_command("E", fields)


def build_delete_command(credential_id: int) -> str:
    return _build_command("D", [str(_validate_id(credential_id))])


def parse_response(line: str) -> DeviceResponse:
    parts = split_escaped_fields(line)
    if len(parts) < 2:
        raise ProtocolError(f"Malformed response: {line!r}")

    status = parts[0]
    command = parts[1]
    fields = tuple(parts[2:])

    if status not in {"OK", "ERR"}:
        raise ProtocolError(f"Unsupported response status: {status!r}")
    if command not in SUPPORTED_RESPONSE_COMMANDS:
        raise ProtocolError(f"Unsupported response command: {command!r}")

    error_code = None
    credential_id = None
    if status == "ERR":
        if len(fields) != 1:
            raise ProtocolError(f"Malformed error response: {line!r}")
        error_code = fields[0]
    elif command in {"C", "E", "D"}:
        if len(fields) != 1:
            raise ProtocolError(f"OK response is missing the credential id: {line!r}")
        credential_id = _parse_non_negative_int(fields[0], "credential id")

    return DeviceResponse(
        status=status,
        command=command,
        fields=fields,
        credential_id=credential_id,
        error_code=error_code,
    )


def parse_info_response(line: str) -> ApiInfo:
    response = parse_response(line)
    if response.status != "OK" or response.command != "I":
        raise ProtocolError(f"Expected OK|I response, got: {line!r}")
    if len(response.fields) != 7:
        raise ProtocolError(f"Malformed info response: {line!r}")

    values = [_parse_non_negative_int(field, "info field") for field in response.fields]
    return ApiInfo(
        api_version=values[0],
        eeprom_version=values[1],
        max_items=values[2],
        max_name_len=values[3],
        max_username_len=values[4],
        max_password_len=values[5],
        max_line_len=values[6],
    )


def parse_backup_header(line: str) -> BackupHeader:
    response = parse_response(line)
    if response.status != "OK" or response.command != "B":
        raise ProtocolError(f"Expected OK|B response, got: {line!r}")
    if len(response.fields) != 4:
        raise ProtocolError(f"Malformed backup header: {line!r}")

    values = [_parse_non_negative_int(field, "backup header field") for field in response.fields]
    return BackupHeader(
        count=values[0],
        max_items=values[1],
        next_id=values[2],
        eeprom_version=values[3],
    )


def parse_item_line(line: str) -> Credential:
    parts = split_escaped_fields(line)
    if len(parts) != 5 or parts[0] != "ITEM":
        raise ProtocolError(f"Malformed ITEM line: {line!r}")

    credential_id = _parse_non_negative_int(parts[1], "credential id")
    if credential_id == 0:
        raise ProtocolError("ITEM contains invalid credential id 0.")

    return Credential(
        id=credential_id,
        name=unescape_text(parts[2]),
        username=unescape_text(parts[3]),
        password=unescape_text(parts[4]),
    )


def is_backup_end_line(line: str) -> bool:
    parts = split_escaped_fields(line)
    return len(parts) == 2 and parts[0] == "END" and parts[1] == "B"


def is_error_line(line: str) -> bool:
    parts = split_escaped_fields(line)
    return len(parts) >= 1 and parts[0] == "ERR"


def build_backup_dump(header: BackupHeader, credentials: list[Credential]) -> BackupDump:
    if len(credentials) != header.count:
        raise ProtocolError(
            f"Backup item count mismatch: header says {header.count}, parsed {len(credentials)}."
        )
    if len(credentials) > header.max_items:
        raise ProtocolError(
            f"Backup has {len(credentials)} items, maxItems says {header.max_items}."
        )

    return BackupDump(
        count=header.count,
        max_items=header.max_items,
        next_id=header.next_id,
        eeprom_version=header.eeprom_version,
        credentials=tuple(credentials),
    )


def _build_command(command: str, fields: list[str]) -> str:
    if command not in SUPPORTED_COMMANDS:
        raise ProtocolError(f"Unsupported command: {command!r}")

    payload = "|".join([command, *fields])
    _ensure_ascii(payload)

    payload_bytes = payload.encode("ascii")
    if len(payload_bytes) > MAX_COMMAND_BYTES:
        raise CommandTooLongError(
            f"Encoded command has {len(payload_bytes)} bytes, limit is {MAX_COMMAND_BYTES}."
        )

    return payload


def _escape_optional_text(value: str | None) -> str:
    if value is None or value == "":
        return ""
    return escape_text(value)


def _ensure_ascii(value: str) -> None:
    try:
        value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ProtocolError("Only ASCII text is supported by this client.") from exc


def _validate_id(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProtocolError("Credential id must be an integer.")
    if value <= 0:
        raise ProtocolError("Credential id must be greater than zero.")
    return value


def _parse_non_negative_int(value: str, field_name: str) -> int:
    try:
        parsed = int(value, 10)
    except ValueError as exc:
        raise ProtocolError(f"Invalid {field_name}: {value!r}") from exc
    if parsed < 0:
        raise ProtocolError(f"Invalid {field_name}: {value!r}")
    return parsed
