from __future__ import annotations

import unittest

from pc_client.device_detection import DeviceDetectionError, detect_device, prioritize_ports
from pc_client.models import ApiInfo, BackupDump, Credential
from pc_client.repository import MemoryCredentialRepository
from pc_client.transport import PortInfo


INFO = ApiInfo(
    api_version=1,
    eeprom_version=6,
    free_bytes=512,
    max_name_len=15,
    max_username_len=23,
    max_password_len=48,
    max_line_len=191,
)


class FakeManager:
    def __init__(
        self,
        port: str,
        repository: MemoryCredentialRepository,
        behavior: dict[str, list[Credential] | Exception],
    ) -> None:
        self.port = port
        self.repository = repository
        self.behavior = behavior
        self.closed = False

    def get_info(self) -> ApiInfo:
        value = self.behavior[self.port]
        if isinstance(value, Exception):
            raise value
        return INFO

    def sync_from_device(self) -> BackupDump:
        value = self.behavior[self.port]
        if isinstance(value, Exception):
            raise value
        self.repository.replace_all(value)
        return BackupDump(
            count=len(value),
            free_bytes=512,
            next_id=9,
            eeprom_version=6,
            credentials=tuple(value),
        )

    def close(self) -> None:
        self.closed = True


class DeviceDetectionTests(unittest.TestCase):
    def test_prioritize_ports_prefers_usb_serial(self) -> None:
        ports = [
            PortInfo("COM2", "Porta de comunicacao", "ACPI\\PNP0501\\1"),
            PortInfo("COM10", "Dispositivo Serial USB", "USB VID:PID=303A:80C2"),
        ]

        self.assertEqual([port.device for port in prioritize_ports(ports)], ["COM10", "COM2"])

    def test_detect_device_chooses_first_compatible_usb_port(self) -> None:
        repo = MemoryCredentialRepository()
        calls: list[str] = []
        ports = [
            PortInfo("COM2", "Porta de comunicacao", "ACPI\\PNP0501\\1"),
            PortInfo("COM10", "Dispositivo Serial USB", "USB VID:PID=303A:80C2"),
        ]
        behavior = {
            "COM10": [Credential(1, "GitHub", "user", "token")],
            "COM2": RuntimeError("wrong device"),
        }

        def factory(port, repository, timeout):
            calls.append(port)
            return FakeManager(port, repository, behavior)

        connected = detect_device(
            repository=repo,
            ports=ports,
            manager_factory=factory,
        )

        self.assertEqual(connected.port.device, "COM10")
        self.assertEqual(calls, ["COM10"])
        self.assertEqual(repo.list_credentials(), [Credential(1, "GitHub", "user", "token")])

    def test_detect_device_ignores_failed_port(self) -> None:
        repo = MemoryCredentialRepository()
        calls: list[str] = []
        ports = [
            PortInfo("COM10", "USB Serial", "USB VID:PID=1111:2222"),
            PortInfo("COM11", "USB Serial", "USB VID:PID=303A:80C2"),
        ]
        behavior = {
            "COM10": RuntimeError("timeout"),
            "COM11": [Credential(2, "Router", "admin", "senha")],
        }

        def factory(port, repository, timeout):
            calls.append(port)
            return FakeManager(port, repository, behavior)

        connected = detect_device(
            repository=repo,
            ports=ports,
            manager_factory=factory,
        )

        self.assertEqual(connected.port.device, "COM11")
        self.assertEqual(calls, ["COM10", "COM11"])
        self.assertEqual(repo.list_credentials(), [Credential(2, "Router", "admin", "senha")])

    def test_detect_device_reports_no_compatible_device(self) -> None:
        ports = [PortInfo("COM10", "USB Serial", "USB VID:PID=1111:2222")]
        behavior = {"COM10": RuntimeError("timeout")}

        def factory(port, repository, timeout):
            return FakeManager(port, repository, behavior)

        with self.assertRaises(DeviceDetectionError):
            detect_device(ports=ports, manager_factory=factory)


if __name__ == "__main__":
    unittest.main()
