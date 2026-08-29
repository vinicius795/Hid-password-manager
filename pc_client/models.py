from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class Credential:
    id: int
    name: str
    username: str
    password: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ApiInfo:
    api_version: int
    eeprom_version: int
    free_bytes: int
    max_name_len: int
    max_username_len: int
    max_password_len: int
    max_line_len: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BackupDump:
    count: int
    free_bytes: int
    next_id: int
    eeprom_version: int
    credentials: tuple[Credential, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "count": self.count,
            "free_bytes": self.free_bytes,
            "next_id": self.next_id,
            "eeprom_version": self.eeprom_version,
            "credentials": [credential.to_dict() for credential in self.credentials],
        }
