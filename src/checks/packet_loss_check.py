from __future__ import annotations

from src.utils.network import result, run_windows_ping


def check_packet_loss(targets: list[str], warning_loss: float = 2.0, bad_loss: float = 10.0) -> dict:
    measurements = []
    try:
        for target in targets:
            stats = run_windows_ping(target, count=10)
            measurements.append(
                {
                    "target": target,
                    "loss_percent": stats.loss_percent,
                    "received": stats.packets_received,
                    "sent": stats.packets_sent,
                }
            )

        if not measurements:
            return result(
                "packet_loss",
                "bad",
                None,
                "%",
                "No packet loss targets were configured.",
            )

        avg_loss = round(
            sum(item["loss_percent"] for item in measurements) / len(measurements), 2
        )
        if avg_loss >= bad_loss:
            status = "bad"
            message = "Packet loss is high."
        elif avg_loss >= warning_loss:
            status = "warning"
            message = "Packet loss is elevated."
        else:
            status = "healthy"
            message = "Packet loss is healthy."

        return result(
            "packet_loss",
            status,
            avg_loss,
            "%",
            message,
            {"targets": measurements, "warning_loss": warning_loss, "bad_loss": bad_loss},
        )
    except Exception as exc:
        return result(
            "packet_loss",
            "bad",
            None,
            "%",
            "Packet loss check failed.",
            {"error": str(exc), "targets": targets},
        )
