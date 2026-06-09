from src.agents.diagnosis_agent import DiagnosisAgent


def make_result(name: str, status: str, value=None) -> dict:
    return {
        "name": name,
        "status": status,
        "value": value,
        "unit": "",
        "message": "",
        "details": {},
    }


def test_diagnosis_reports_critical_when_internet_down() -> None:
    diagnosis = DiagnosisAgent().diagnose(
        [
            make_result("internet_connection", "critical", 0),
            make_result("router_ping", "healthy", 2),
            make_result("ping_latency", "bad", None),
            make_result("packet_loss", "bad", 100),
            make_result("dns_health", "bad", None),
            make_result("internet_speed", "warning", None),
        ]
    )

    assert diagnosis["overall_status"] == "critical"
    assert "down" in diagnosis["likely_cause"].lower()


def test_diagnosis_detects_local_router_issue() -> None:
    diagnosis = DiagnosisAgent().diagnose(
        [
            make_result("internet_connection", "healthy", 1),
            make_result("router_ping", "bad", None),
            make_result("ping_latency", "warning", 180),
            make_result("packet_loss", "healthy", 0),
            make_result("dns_health", "healthy", 20),
            make_result("internet_speed", "healthy", 100),
        ]
    )

    assert diagnosis["overall_status"] == "bad"
    assert "router" in diagnosis["likely_cause"].lower()


def test_diagnosis_detects_isp_congestion_when_router_is_healthy() -> None:
    diagnosis = DiagnosisAgent().diagnose(
        [
            make_result("internet_connection", "healthy", 1),
            make_result("router_ping", "healthy", 2),
            make_result("ping_latency", "warning", 180),
            make_result("packet_loss", "healthy", 0),
            make_result("dns_health", "healthy", 20),
            make_result("internet_speed", "healthy", 100),
        ]
    )

    assert diagnosis["overall_status"] == "warning"
    assert "isp congestion" in diagnosis["likely_cause"].lower()


def test_diagnosis_detects_dns_issue() -> None:
    diagnosis = DiagnosisAgent().diagnose(
        [
            make_result("internet_connection", "healthy", 1),
            make_result("router_ping", "healthy", 2),
            make_result("ping_latency", "healthy", 20),
            make_result("packet_loss", "healthy", 0),
            make_result("dns_health", "bad", None),
            make_result("internet_speed", "healthy", 100),
        ]
    )

    assert diagnosis["overall_status"] == "bad"
    assert "dns" in diagnosis["likely_cause"].lower()


def test_router_ping_failure_alone_is_not_bad_when_quality_is_healthy() -> None:
    diagnosis = DiagnosisAgent().diagnose(
        [
            make_result("internet_connection", "healthy", 1),
            make_result("router_ping", "bad", None),
            make_result("ping_latency", "healthy", 20),
            make_result("packet_loss", "healthy", 0),
            make_result("dns_health", "healthy", 20),
            make_result("internet_speed", "healthy", 100),
        ]
    )

    assert diagnosis["overall_status"] == "warning"
    assert "may block ping" in diagnosis["likely_cause"].lower()


def test_speed_diagnosis_identifies_upload_bottleneck() -> None:
    speed = make_result("internet_speed", "bad", 80)
    speed["details"] = {
        "download_mbps": 80,
        "upload_mbps": 3,
        "expected_download_mbps": 100,
        "expected_upload_mbps": 10,
        "bottleneck": "upload",
    }

    diagnosis = DiagnosisAgent().diagnose(
        [
            make_result("internet_connection", "healthy", 1),
            make_result("router_ping", "bad", None),
            make_result("ping_latency", "healthy", 20),
            make_result("packet_loss", "healthy", 0),
            make_result("dns_health", "healthy", 20),
            speed,
        ]
    )

    assert diagnosis["overall_status"] == "bad"
    assert "upload speed is the main problem" in diagnosis["likely_cause"].lower()
