from __future__ import annotations

from src.checks.dns_check import check_dns_health
from src.checks.internet_check import check_internet_connection
from src.checks.packet_loss_check import check_packet_loss
from src.checks.ping_check import check_ping_latency, check_router_ping
from src.checks.speed_check import check_internet_speed
from src.config import Settings


class MonitorAgent:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def run_checks(self) -> list[dict]:
        return [
            check_internet_connection(),
            check_router_ping(self.settings.router_ip),
            check_ping_latency(self.settings.ping_targets),
            check_packet_loss(self.settings.ping_targets),
            check_dns_health(self.settings.dns_test_domains),
            check_internet_speed(
                self.settings.expected_download_mbps,
                self.settings.expected_upload_mbps,
            ),
        ]
