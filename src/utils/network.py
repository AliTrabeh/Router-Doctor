from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class PingStats:
    target: str
    packets_sent: int
    packets_received: int
    loss_percent: float
    average_ms: float | None
    raw_output: str


def run_windows_ping(target: str, count: int = 4, timeout_ms: int = 3000) -> PingStats:
    completed = subprocess.run(
        ["ping", "-n", str(count), "-w", str(timeout_ms), target],
        capture_output=True,
        text=True,
        timeout=max(5, int((count * timeout_ms / 1000) + 3)),
        check=False,
    )
    output = f"{completed.stdout}\n{completed.stderr}".strip()
    return parse_windows_ping_output(target, output, default_sent=count)


def parse_windows_ping_output(
    target: str, output: str, default_sent: int = 4
) -> PingStats:
    sent = default_sent
    received = 0
    loss = 100.0
    average_ms: float | None = None

    packet_match = re.search(
        r"Packets:\s*Sent\s*=\s*(\d+),\s*Received\s*=\s*(\d+),\s*Lost\s*=\s*(\d+)\s*\((\d+)%\s*loss\)",
        output,
        flags=re.IGNORECASE,
    )
    if packet_match:
        sent = int(packet_match.group(1))
        received = int(packet_match.group(2))
        loss = float(packet_match.group(4))

    average_match = re.search(
        r"Average\s*=\s*(\d+)\s*ms",
        output,
        flags=re.IGNORECASE,
    )
    if average_match:
        average_ms = float(average_match.group(1))

    return PingStats(
        target=target,
        packets_sent=sent,
        packets_received=received,
        loss_percent=loss,
        average_ms=average_ms,
        raw_output=output,
    )


def result(
    name: str,
    status: str,
    value: float | int | None,
    unit: str,
    message: str,
    details: dict | None = None,
) -> dict:
    return {
        "name": name,
        "status": status,
        "value": value,
        "unit": unit,
        "message": message,
        "details": details or {},
    }
