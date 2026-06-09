from __future__ import annotations

import argparse
import time

from apscheduler.schedulers.blocking import BlockingScheduler

from src.config import Settings
from src.database import Database
from src.runner import run_health_check


def print_summary(results: list[dict], diagnosis: dict, alert_sent: bool) -> None:
    print("\nRouter Doctor Health Summary")
    print("=" * 30)
    for item in results:
        value = item.get("value")
        unit = item.get("unit", "")
        value_text = "n/a" if value is None else f"{value} {unit}".strip()
        print(f"- {item['name']}: {item['status']} ({value_text})")
        print(f"  {item['message']}")

    print("\nDiagnosis")
    print(f"- Status: {diagnosis['overall_status']}")
    print(f"- Likely cause: {diagnosis['likely_cause']}")
    print("- Recommended actions:")
    for action in diagnosis.get("recommended_actions", []):
        print(f"  - {action}")
    print(f"- Telegram alert sent: {'yes' if alert_sent else 'no'}")
    print()


def run_once(settings: Settings, database: Database) -> dict:
    results, diagnosis, alert_sent = run_health_check(settings, database)
    print_summary(results, diagnosis, alert_sent)
    return diagnosis


def run_scheduled(settings: Settings, database: Database) -> None:
    scheduler = BlockingScheduler()
    scheduler.add_job(
        lambda: run_once(settings, database),
        "interval",
        minutes=settings.check_interval_minutes,
    )

    print(
        "Router Doctor scheduled mode started. "
        f"Interval: {settings.check_interval_minutes} minutes."
    )
    print("Running first check now. Press Ctrl+C to stop.")
    run_once(settings, database)
    scheduler.start()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Router Doctor network health MVP")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once", action="store_true", help="Run one full health check.")
    mode.add_argument("--schedule", action="store_true", help="Run checks repeatedly.")
    mode.add_argument("--init-db", action="store_true", help="Initialize the SQLite database.")
    mode.add_argument("--gui", action="store_true", help="Start the local web GUI.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.load()
    database = Database(settings.database_path)

    if args.init_db:
        database.init_db()
        print(f"Database initialized at {settings.database_path}")
        return

    if args.once:
        run_once(settings, database)
        return

    if args.schedule:
        try:
            run_scheduled(settings, database)
        except (KeyboardInterrupt, SystemExit):
            print("\nRouter Doctor stopped.")
            time.sleep(0.1)

    if args.gui:
        from src.web.app import create_app

        app = create_app(settings, database)
        print("Router Doctor GUI running at http://127.0.0.1:5000")
        app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
