from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

try:
    import serial
    from serial.tools import list_ports
except ImportError as exc:  # pragma: no cover - depends on local environment.
    serial = None
    list_ports = None
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None

from .protocol import BAUDRATE, LINE_TERMINATOR


class TransportError(RuntimeError):
    pass


class MissingDependencyError(TransportError):
    pass


class SerialTimeoutError(TransportError):
    pass


@dataclass(frozen=True, slots=True)
class PortInfo:
    device: str
    description: str
    hwid: str


class SerialLineTransport:
    def __init__(
        self,
        port: str,
        baudrate: int = BAUDRATE,
        response_timeout: float = 2.0,
        settle_time: float = 0.4,
    ) -> None:
        _require_pyserial()
        self.port = port
        self.baudrate = baudrate
        self.response_timeout = response_timeout
        self.settle_time = settle_time
        self._serial: serial.Serial | None = None

    def open(self) -> None:
        if self._serial is not None and self._serial.is_open:
            return

        try:
            self._serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=0.1,
                write_timeout=self.response_timeout,
            )
        except serial.SerialException as exc:
            raise TransportError(f"Could not open serial port {self.port}.") from exc

        time.sleep(self.settle_time)
        self._serial.reset_input_buffer()
        self._serial.reset_output_buffer()

    def close(self) -> None:
        if self._serial is not None:
            self._serial.close()
            self._serial = None

    def transact(self, line: str) -> str:
        self.open()
        assert self._serial is not None

        try:
            self._serial.reset_input_buffer()
            self._write_line(line)
            return self._read_line()
        except serial.SerialTimeoutException as exc:
            raise SerialTimeoutError(f"Timed out while writing to {self.port}.") from exc
        except serial.SerialException as exc:
            raise TransportError(f"Serial communication failed on {self.port}.") from exc

    def transact_many(
        self,
        line: str,
        should_stop: Callable[[str], bool],
        max_lines: int = 64,
    ) -> list[str]:
        self.open()
        assert self._serial is not None

        try:
            self._serial.reset_input_buffer()
            self._write_line(line)
            lines: list[str] = []
            for _ in range(max_lines):
                response_line = self._read_line()
                lines.append(response_line)
                if should_stop(response_line):
                    return lines
        except serial.SerialTimeoutException as exc:
            raise SerialTimeoutError(f"Timed out while writing to {self.port}.") from exc
        except serial.SerialException as exc:
            raise TransportError(f"Serial communication failed on {self.port}.") from exc

        raise TransportError(
            f"Response from {self.port} did not finish within {max_lines} lines."
        )

    def _write_line(self, line: str) -> None:
        assert self._serial is not None
        payload = (line + LINE_TERMINATOR).encode("ascii")
        self._serial.write(payload)
        self._serial.flush()

    def _read_line(self) -> str:
        assert self._serial is not None
        deadline = time.monotonic() + self.response_timeout
        buffer = bytearray()

        while time.monotonic() < deadline:
            chunk = self._serial.read(1)
            if not chunk:
                continue

            value = chunk[0]
            if value == 13:
                continue
            if value == 10:
                if not buffer:
                    continue
                try:
                    return buffer.decode("ascii")
                except UnicodeDecodeError as exc:
                    raise TransportError("Device response is not valid ASCII.") from exc

            buffer.append(value)

        raise SerialTimeoutError(
            f"No response received from {self.port} within {self.response_timeout:.1f}s."
        )

    def __enter__(self) -> "SerialLineTransport":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def list_available_ports() -> list[PortInfo]:
    _require_pyserial()
    assert list_ports is not None

    ports = [
        PortInfo(
            device=port.device,
            description=port.description or "",
            hwid=port.hwid or "",
        )
        for port in list_ports.comports()
    ]
    return sorted(ports, key=lambda item: item.device)


def _require_pyserial() -> None:
    if serial is None:
        raise MissingDependencyError(
            "pyserial is not installed. Install dependencies with: python -m pip install -r requirements.txt"
        ) from _IMPORT_ERROR
