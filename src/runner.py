from __future__ import annotations

from src.agents.alert_agent import AlertAgent
from src.agents.diagnosis_agent import DiagnosisAgent
from src.agents.monitor_agent import MonitorAgent
from src.config import Settings
from src.database import Database


def run_health_check(settings: Settings, database: Database) -> tuple[list[dict], dict, bool]:
    database.init_db()
    monitor = MonitorAgent(settings)
    diagnosis_agent = DiagnosisAgent()
    alert_agent = AlertAgent(settings, database)

    results = monitor.run_checks()
    database.insert_check_results(results)

    diagnosis = diagnosis_agent.diagnose(results)
    database.insert_diagnosis(diagnosis)

    alert_sent = alert_agent.handle_alert(diagnosis)
    return results, diagnosis, alert_sent
