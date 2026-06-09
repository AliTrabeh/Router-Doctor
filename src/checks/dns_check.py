from __future__ import annotations

import socket
import time

from src.utils.network import result


def check_dns_health(domains: list[str], slow_threshold_ms: float = 800.0) -> dict:
    measurements = []
    try:
        for domain in domains:
            started = time.perf_counter()
            try:
                addresses = socket.getaddrinfo(domain, None)
                elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
                measurements.append(
                    {
                        "domain": domain,
                        "ok": True,
                        "elapsed_ms": elapsed_ms,
                        "address_count": len(addresses),
                    }
                )
            except socket.gaierror as exc:
                elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
                measurements.append(
                    {
                        "domain": domain,
                        "ok": False,
                        "elapsed_ms": elapsed_ms,
                        "error": str(exc),
                    }
                )

        failures = [item for item in measurements if not item["ok"]]
        successful = [item for item in measurements if item["ok"]]
        if len(failures) == len(measurements):
            return result(
                "dns_health",
                "bad",
                None,
                "ms",
                "DNS resolution failed for all test domains.",
                {"domains": measurements},
            )

        avg_ms = round(
            sum(item["elapsed_ms"] for item in successful) / len(successful), 2
        )
        if failures:
            status = "warning"
            message = "DNS resolution failed for some domains."
        elif avg_ms > slow_threshold_ms:
            status = "warning"
            message = "DNS resolution is slow."
        else:
            status = "healthy"
            message = "DNS resolution is healthy."

        return result(
            "dns_health",
            status,
            avg_ms,
            "ms",
            message,
            {"domains": measurements, "slow_threshold_ms": slow_threshold_ms},
        )
    except Exception as exc:
        return result(
            "dns_health",
            "bad",
            None,
            "ms",
            "DNS health check failed.",
            {"error": str(exc), "domains": domains},
        )
