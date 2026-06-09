from __future__ import annotations

from src.utils.network import result, run_windows_ping


def check_ping_latency(targets: list[str], high_latency_ms: float = 120.0) -> dict:
    measurements = []
    try:
        for target in targets:
            stats = run_windows_ping(target, count=4)
            measurements.append(
                {
                    "target": target,
                    "average_ms": stats.average_ms,
                    "loss_percent": stats.loss_percent,
                    "received": stats.packets_received,
                    "sent": stats.packets_sent,
                }
            )

        averages = [
            item["average_ms"] for item in measurements if item["average_ms"] is not None
        ]
        if not averages:
            return result(
                "ping_latency",
                "bad",
                None,
                "ms",
                "Could not measure ping latency to any target.",
                {"targets": measurements},
            )

        avg_ms = round(sum(averages) / len(averages), 2)
        status = "warning" if avg_ms > high_latency_ms else "healthy"
        message = (
            "Average ping is high."
            if status == "warning"
            else "Average ping is healthy."
        )
        return result(
            "ping_latency",
            status,
            avg_ms,
            "ms",
            message,
            {"targets": measurements, "threshold_ms": high_latency_ms},
        )
    except Exception as exc:
        return result(
            "ping_latency",
            "bad",
            None,
            "ms",
            "Ping latency check failed.",
            {"error": str(exc), "targets": targets},
        )


def check_router_ping(router_ip: str, high_latency_ms: float = 20.0) -> dict:
    try:
        stats = run_windows_ping(router_ip, count=4)
        if stats.average_ms is None:
            return result(
                "router_ping",
                "bad",
                None,
                "ms",
                "Router did not respond to ping.",
                {"router_ip": router_ip, "loss_percent": stats.loss_percent},
            )

        status = "warning" if stats.average_ms > high_latency_ms else "healthy"
        return result(
            "router_ping",
            status,
            stats.average_ms,
            "ms",
            "Router ping is high." if status == "warning" else "Router ping is healthy.",
            {"router_ip": router_ip, "loss_percent": stats.loss_percent},
        )
    except Exception as exc:
        return result(
            "router_ping",
            "bad",
            None,
            "ms",
            "Router ping check failed.",
            {"router_ip": router_ip, "error": str(exc)},
        )
