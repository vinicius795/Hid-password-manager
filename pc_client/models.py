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
