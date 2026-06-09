from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    router_ip: str
    ping_targets: list[str]
    dns_test_domains: list[str]
    expected_download_mbps: float
    expected_upload_mbps: float
    check_interval_minutes: int
    database_path: Path
    telegram_bot_token: str
    telegram_chat_id: str
    enable_telegram: bool

    @classmethod
    def load(cls) -> "Settings":
        load_dotenv()
        return cls(
            router_ip=os.getenv("ROUTER_IP", "192.168.1.1"),
            ping_targets=_split_csv(os.getenv("PING_TARGETS", "8.8.8.8,1.1.1.1")),
            dns_test_domains=_split_csv(
                os.getenv("DNS_TEST_DOMAINS", "google.com,cloudflare.com,youtube.com")
            ),
            expected_download_mbps=float(os.getenv("EXPECTED_DOWNLOAD_MBPS", "100")),
            expected_upload_mbps=float(os.getenv("EXPECTED_UPLOAD_MBPS", "10")),
            check_interval_minutes=int(os.getenv("CHECK_INTERVAL_MINUTES", "5")),
            database_path=Path(os.getenv("DATABASE_PATH", "data/router_doctor.db")),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
            enable_telegram=_as_bool(os.getenv("ENABLE_TELEGRAM", "false")),
        )

    @property
    def telegram_configured(self) -> bool:
        return bool(
            self.enable_telegram
            and self.telegram_bot_token.strip()
            and self.telegram_chat_id.strip()
        )
