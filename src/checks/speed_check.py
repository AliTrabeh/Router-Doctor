from __future__ import annotations

from src.utils.network import result


def check_internet_speed(
    expected_download_mbps: float,
    expected_upload_mbps: float,
    warn_ratio: float = 0.7,
    bad_ratio: float = 0.4,
) -> dict:
    try:
        import speedtest

        tester = speedtest.Speedtest()
        tester.get_best_server()
        download_mbps = round(tester.download() / 1_000_000, 2)
        upload_mbps = round(tester.upload() / 1_000_000, 2)

        download_ratio = download_mbps / expected_download_mbps if expected_download_mbps else 1
        upload_ratio = upload_mbps / expected_upload_mbps if expected_upload_mbps else 1
        worst_ratio = min(download_ratio, upload_ratio)
        bottleneck = "download" if download_ratio <= upload_ratio else "upload"

        if worst_ratio < bad_ratio:
            status = "bad"
            message = f"{bottleneck.title()} speed is much slower than expected."
        elif worst_ratio < warn_ratio:
            status = "warning"
            message = f"{bottleneck.title()} speed is slower than expected."
        else:
            status = "healthy"
            message = "Internet speed is healthy."

        return result(
            "internet_speed",
            status,
            download_mbps,
            "Mbps download",
            message,
            {
                "download_mbps": download_mbps,
                "upload_mbps": upload_mbps,
                "expected_download_mbps": expected_download_mbps,
                "expected_upload_mbps": expected_upload_mbps,
                "download_ratio": round(download_ratio, 3),
                "upload_ratio": round(upload_ratio, 3),
                "bottleneck": bottleneck,
            },
        )
    except Exception as exc:
        return result(
            "internet_speed",
            "warning",
            None,
            "Mbps",
            "Internet speed check failed or speedtest service was unavailable.",
            {"error": str(exc)},
        )
