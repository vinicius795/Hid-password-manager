from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

from .models import ApiInfo, BackupDump
from .repository import CredentialStore, MemoryCredentialRepository
from .service import CredentialManager
from .transport import PortInfo, list_available_ports


class DeviceDetectionError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ConnectedDevice:
    port: PortInfo
    info: ApiInfo
    dump: BackupDump


ManagerFactory = Callable[[str, CredentialStore, float], CredentialManager]
PortLister = Callable[[], list[PortInfo]]


def detect_device(
    repository: CredentialStore | None = None,
    timeout: float = 2.0,
    ports: Iterable[PortInfo] | None = None,
    list_ports_func: PortLister = list_available_ports,
    manager_factory: ManagerFactory | None = None,
) -> ConnectedDevice:
    store = repository or MemoryCredentialRepository()
    candidates = prioritize_ports(list(ports) if ports is not None else list_ports_func())
    if not candidates:
        raise DeviceDetectionError("No serial ports were found.")

    last_error: Exception | None = None
    factory = manager_factory or _default_manager_factory

    for port in candidates:
        manager = factory(port.device, store, timeout)
        try:
            info = manager.get_info()
            dump = manager.sync_from_device()
            return ConnectedDevice(port=port, info=info, dump=dump)
        except Exception as exc:
            last_error = exc
        finally:
            manager.close()

    details = f" Last error: {last_error}" if last_error is not None else ""
    raise DeviceDetectionError(f"No compatible API device was found.{details}")


def prioritize_ports(ports: list[PortInfo]) -> list[PortInfo]:
    return sorted(
        ports,
        key=lambda port: (
            0 if _looks_like_usb_serial(port) else 1,
            _natural_port_sort_key(port.device),
        ),
    )


def _default_manager_factory(
    port: str,
    repository: CredentialStore,
    timeout: float,
) -> CredentialManager:
    return CredentialManager(port=port, repository=repository, timeout=timeout)


def _looks_like_usb_serial(port: PortInfo) -> bool:
    haystack = f"{port.device} {port.description} {port.hwid}".upper()
    return "USB" in haystack or "VID:PID" in haystack


def _natural_port_sort_key(device: str) -> tuple[str, int]:
    prefix = "".join(char for char in device if not char.isdigit()).upper()
    digits = "".join(char for char in device if char.isdigit())
    number = int(digits) if digits else 0
    return prefix, number
