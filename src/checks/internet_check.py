from __future__ import annotations

import requests

from src.utils.network import result


def check_internet_connection(url: str = "https://www.google.com/generate_204") -> dict:
    try:
        response = requests.get(url, timeout=5)
        if response.status_code < 400:
            return result(
                "internet_connection",
                "healthy",
                1,
                "reachable",
                "Internet connection is reachable.",
                {"url": url, "status_code": response.status_code},
            )
        return result(
            "internet_connection",
            "bad",
            0,
            "reachable",
            "Internet endpoint returned an unhealthy response.",
            {"url": url, "status_code": response.status_code},
        )
    except requests.RequestException as exc:
        return result(
            "internet_connection",
            "critical",
            0,
            "reachable",
            "Internet connection check failed.",
            {"url": url, "error": str(exc)},
        )
