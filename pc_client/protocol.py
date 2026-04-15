from __future__ import annotations

from dataclasses import dataclass
from typing import Final

MAX_COMMAND_BYTES: Final[int] = 95
BAUDRATE: Final[int] = 115200
LINE_TERMINATOR: Final[str] = "\n"
SUPPORTED_COMMANDS: Final[frozenset[str]] = frozenset({"C", "E", "D"})

_ESCAPE_MAP: Final[dict[str, str]] = {
    "\n": r"\n",
    "\r": r"\r",
    "\t": r"\t",
    "\b": r"\b",
    "\\": r"\\",
    "|": r"\|",
}


class ProtocolError(ValueError):
    pass


class CommandTooLongError(ProtocolError):
    pass


@dataclass(frozen=True, slots=True)
class DeviceResponse:
    status: str
    command: str
    credential_id: int | None = None


def escape_text(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Text fields must be strings.")
    return "".join(_ESCAPE_MAP.get(char, char) for char in value)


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
    if not isinstance(line, str):
        raise TypeError("Serial responses must be strings.")

    cleaned = line.strip()
    parts = cleaned.split("|")
    if len(parts) not in {2, 3}:
        raise ProtocolError(f"Malformed response: {line!r}")

    status = parts[0]
    command = parts[1]

    if status not in {"OK", "ERR"}:
        raise ProtocolError(f"Unsupported response status: {status!r}")
    if command not in SUPPORTED_COMMANDS:
        raise ProtocolError(f"Unsupported response command: {command!r}")

    credential_id: int | None = None
    if len(parts) == 3 and parts[2] != "":
        try:
            credential_id = int(parts[2], 10)
        except ValueError as exc:
            raise ProtocolError(f"Invalid credential id in response: {parts[2]!r}") from exc

    if status == "OK" and credential_id is None:
        raise ProtocolError(f"OK response is missing the credential id: {line!r}")

    return DeviceResponse(status=status, command=command, credential_id=credential_id)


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
