import json

from src.database import Database


def test_database_inserts_and_reads_check_results(tmp_path) -> None:
    db = Database(tmp_path / "router_doctor.db")
    db.init_db()

    db.insert_check_result(
        {
            "name": "ping_latency",
            "status": "healthy",
            "value": 24.5,
            "unit": "ms",
            "message": "Average ping is healthy.",
            "details": {"target": "8.8.8.8"},
        }
    )

    rows = db.fetch_recent_check_results()

    assert len(rows) == 1
    assert rows[0]["check_name"] == "ping_latency"
    assert rows[0]["status"] == "healthy"
    assert json.loads(rows[0]["details_json"]) == {"target": "8.8.8.8"}


def test_database_inserts_and_reads_diagnosis(tmp_path) -> None:
    db = Database(tmp_path / "router_doctor.db")
    db.init_db()

    db.insert_diagnosis(
        {
            "overall_status": "warning",
            "likely_cause": "High latency detected.",
            "recommended_actions": ["Stop background downloads."],
        }
    )

    rows = db.fetch_recent_diagnoses()

    assert len(rows) == 1
    assert rows[0]["overall_status"] == "warning"
    assert json.loads(rows[0]["recommended_actions_json"]) == [
        "Stop background downloads."
    ]


def test_database_latest_alert(tmp_path) -> None:
    db = Database(tmp_path / "router_doctor.db")
    db.init_db()

    db.insert_alert("bad", "first")
    db.insert_alert("critical", "second")

    latest = db.get_latest_alert()

    assert latest is not None
    assert latest["status"] == "critical"
    assert latest["message"] == "second"


def test_database_inserts_and_reads_fix_attempts(tmp_path) -> None:
    db = Database(tmp_path / "router_doctor.db")
    db.init_db()

    db.insert_fix_attempt(
        {
            "name": "flush_dns",
            "status": "success",
            "message": "Windows DNS resolver cache was flushed.",
            "details": {"returncode": 0},
        }
    )

    rows = db.fetch_recent_fix_attempts()

    assert len(rows) == 1
    assert rows[0]["fix_name"] == "flush_dns"
    assert rows[0]["status"] == "success"
    assert json.loads(rows[0]["details_json"]) == {"returncode": 0}
