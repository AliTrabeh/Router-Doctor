from __future__ import annotations

import re
import subprocess

from src.config import Settings


class FixAgent:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def detect_gateway(self) -> dict:
        completed = self._run_command(["ipconfig"])
        gateway = parse_default_gateway(completed.stdout or "")
        if gateway:
            status = "success"
            message = f"Detected default gateway: {gateway}."
        else:
            status = "failed"
            message = "Could not detect a default gateway from ipconfig output."

        configured = self.settings.router_ip
        return self._attempt(
            "detect_gateway",
            status,
            message,
            {
                "detected_gateway": gateway,
                "configured_router_ip": configured,
                "matches_config": bool(gateway and gateway == configured),
            },
        )

    def flush_dns(self) -> dict:
        completed = self._run_command(["ipconfig", "/flushdns"])
        status = "success" if completed.returncode == 0 else "failed"
        message = (
            "Windows DNS resolver cache was flushed."
            if status == "success"
            else "DNS cache flush failed."
        )
        return self._attempt(
            "flush_dns",
            status,
            message,
            self._command_details(completed),
        )

    def renew_ip(self) -> dict:
        completed = self._run_command(["ipconfig", "/renew"], timeout=60)
        status = "success" if completed.returncode == 0 else "failed"
        message = (
            "Windows IP lease renew command completed."
            if status == "success"
            else "Windows IP lease renew command failed."
        )
        return self._attempt(
            "renew_ip",
            status,
            message,
            self._command_details(completed),
        )

    def show_network_processes(self) -> dict:
        command = (
            "$groups = Get-NetTCPConnection | "
            "Where-Object { $_.State -eq 'Established' -and $_.OwningProcess -ne 0 } | "
            "Group-Object OwningProcess | Sort-Object Count -Descending | Select-Object -First 8; "
            "foreach ($group in $groups) { "
            "$process = Get-Process -Id $group.Name -ErrorAction SilentlyContinue; "
            "\"$($group.Name),$($group.Count),$($process.ProcessName)\" "
            "}"
        )
        completed = self._run_powershell(command)
        processes = parse_process_connection_summary(completed.stdout)
        status = "success" if completed.returncode == 0 else "failed"
        message = (
            "Collected processes with established network connections."
            if status == "success"
            else "Could not collect network process information."
        )
        return self._attempt(
            "show_network_processes",
            status,
            message,
            {
                "processes": processes,
                "returncode": completed.returncode,
                "stderr": completed.stderr.strip()[:1000],
            },
        )

    def _run_command(
        self, command: list[str], timeout: int = 20
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )

    def _run_powershell(
        self, command: str, timeout: int = 20
    ) -> subprocess.CompletedProcess[str]:
        return self._run_command(
            ["powershell", "-NoProfile", "-Command", command],
            timeout=timeout,
        )

    def _command_details(self, completed: subprocess.CompletedProcess[str]) -> dict:
        return {
            "returncode": completed.returncode,
            "stdout": completed.stdout.strip()[:2000],
            "stderr": completed.stderr.strip()[:1000],
        }

    def _attempt(
        self, name: str, status: str, message: str, details: dict | None = None
    ) -> dict:
        return {
            "name": name,
            "status": status,
            "message": message,
            "details": details or {},
        }


def parse_default_gateway(ipconfig_output: str) -> str | None:
    lines = ipconfig_output.splitlines()
    for index, line in enumerate(lines):
        if "Default Gateway" not in line:
            continue

        candidates = [line]
        if index + 1 < len(lines):
            candidates.append(lines[index + 1])

        for candidate in candidates:
            match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", candidate)
            if match:
                return match.group(1)
    return None


def parse_process_connection_summary(output: str) -> list[dict]:
    processes = []
    for line in output.splitlines():
        parts = [part.strip() for part in line.split(",", 2)]
        if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
            continue
        processes.append(
            {
                "process_id": int(parts[0]),
                "connection_count": int(parts[1]),
                "process_name": parts[2] if len(parts) > 2 else "",
            }
        )
    return processes
