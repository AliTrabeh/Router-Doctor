from __future__ import annotations

import json
from typing import Any

from flask import Flask, jsonify, render_template

from src.agents.fix_agent import FixAgent
from src.config import Settings
from src.database import Database
from src.runner import run_health_check


def create_app(settings: Settings | None = None, database: Database | None = None) -> Flask:
    settings = settings or Settings.load()
    database = database or Database(settings.database_path)
    database.init_db()

    app = Flask(__name__)
    app.config["ROUTER_DOCTOR_SETTINGS"] = settings
    app.config["ROUTER_DOCTOR_DATABASE"] = database

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/status")
    def status():
        return jsonify(load_dashboard_data(database))

    @app.post("/api/run-check")
    def run_check():
        run_health_check(settings, database)
        return jsonify(load_dashboard_data(database))

    @app.post("/api/fix/<fix_name>")
    def run_fix(fix_name: str):
        fix_agent = FixAgent(settings)
        fixes = {
            "detect_gateway": fix_agent.detect_gateway,
            "flush_dns": fix_agent.flush_dns,
            "renew_ip": fix_agent.renew_ip,
            "show_network_processes": fix_agent.show_network_processes,
        }
        if fix_name not in fixes:
            return jsonify({"error": "Unknown fix action."}), 404

        attempt = fixes[fix_name]()
        database.insert_fix_attempt(attempt)
        return jsonify({"attempt": attempt, "dashboard": load_dashboard_data(database)})

    return app


def load_dashboard_data(database: Database) -> dict[str, Any]:
    latest_diagnosis = database.get_latest_diagnosis()
    latest_checks = database.get_latest_check_results_by_name()
    latest_fixes = database.fetch_recent_fix_attempts(limit=8)

    diagnosis = None
    if latest_diagnosis:
        diagnosis = {
            "overall_status": latest_diagnosis["overall_status"],
            "likely_cause": latest_diagnosis["likely_cause"],
            "recommended_actions": json.loads(
                latest_diagnosis["recommended_actions_json"]
            ),
            "timestamp": latest_diagnosis["timestamp"],
        }

    checks = []
    for row in latest_checks:
        checks.append(
            {
                "name": row["check_name"],
                "status": row["status"],
                "value": row["value"],
                "unit": row["unit"],
                "message": row["message"],
                "details": json.loads(row["details_json"]),
                "timestamp": row["timestamp"],
            }
        )

    fixes = []
    for row in latest_fixes:
        fixes.append(
            {
                "name": row["fix_name"],
                "status": row["status"],
                "message": row["message"],
                "details": json.loads(row["details_json"]),
                "timestamp": row["timestamp"],
            }
        )

    return {
        "diagnosis": diagnosis,
        "checks": checks,
        "fixes": fixes,
        "has_data": bool(diagnosis or checks),
    }
