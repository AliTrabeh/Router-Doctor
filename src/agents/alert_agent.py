from __future__ import annotations

from src.alerts.telegram import TelegramNotifier
from src.config import Settings
from src.database import Database


class AlertAgent:
    def __init__(self, settings: Settings, database: Database) -> None:
        self.settings = settings
        self.database = database

    def handle_alert(self, diagnosis: dict) -> bool:
        status = diagnosis.get("overall_status", "warning")
        if status not in {"bad", "critical"}:
            return False

        message = self._format_message(diagnosis)
        previous = self.database.get_latest_alert()
        if previous and previous["status"] == status and previous["message"] == message:
            return False

        if self.settings.telegram_configured:
            try:
                TelegramNotifier(
                    self.settings.telegram_bot_token,
                    self.settings.telegram_chat_id,
                ).send_message(message)
            except Exception as exc:
                safe_message = f"Telegram alert failed without exposing credentials: {exc}"
                self.database.insert_alert(status, safe_message)
                return False

        self.database.insert_alert(status, message)
        return True

    def _format_message(self, diagnosis: dict) -> str:
        actions = diagnosis.get("recommended_actions", [])
        action_text = "\n".join(f"- {action}" for action in actions)
        return (
            f"Router Doctor alert: {diagnosis.get('overall_status', 'unknown').upper()}\n"
            f"Likely cause: {diagnosis.get('likely_cause', 'Unknown')}\n"
            f"Recommended actions:\n{action_text}"
        )
