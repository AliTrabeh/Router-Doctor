from __future__ import annotations


STATUS_RANK = {
    "healthy": 0,
    "warning": 1,
    "bad": 2,
    "critical": 3,
}


class DiagnosisAgent:
    def diagnose(self, check_results: list[dict]) -> dict:
        by_name = {item.get("name"): item for item in check_results}
        statuses = self._effective_statuses(by_name, check_results)
        overall_status = max(statuses, key=lambda status: STATUS_RANK.get(status, 1))

        internet = by_name.get("internet_connection", {})
        router_ping = by_name.get("router_ping", {})
        ping = by_name.get("ping_latency", {})
        packet_loss = by_name.get("packet_loss", {})
        dns = by_name.get("dns_health", {})
        speed = by_name.get("internet_speed", {})

        cause = "Internet connection appears healthy."
        actions = ["Keep monitoring for recurring issues."]

        if internet.get("status") == "critical":
            return self._diagnosis(
                "critical",
                "Internet appears to be down.",
                [
                    "Check the modem and router power/cable connections.",
                    "Restart the modem and router.",
                    "Check whether your ISP has an outage.",
                    "Contact the ISP if the connection does not return.",
                ],
            )

        if self._has_real_local_issue(router_ping, ping, packet_loss):
            cause = "Local/router/Wi-Fi issue suspected because router ping and internet quality are both degraded."
            actions = [
                "Move closer to the router or test using Ethernet.",
                "Restart the router if the issue continues.",
                "Check for heavy local Wi-Fi usage or interference.",
            ]
            if router_ping.get("status") == "bad":
                overall_status = "bad"

        elif packet_loss.get("status") in {"bad", "warning"}:
            cause = "Packet loss detected. Possible ISP congestion or unstable local connection."
            actions = [
                "Stop background downloads.",
                "Test using Ethernet if possible.",
                "Restart the router if the issue continues.",
                "Contact the ISP if packet loss repeats.",
            ]

        elif dns.get("status") in {"bad", "warning"}:
            cause = "DNS issue detected."
            actions = [
                "Try switching DNS servers to 1.1.1.1 or 8.8.8.8.",
                "Restart the router to refresh DNS settings.",
                "Contact the ISP if DNS failures continue.",
            ]

        elif ping.get("status") == "warning":
            cause = (
                "High latency detected. Possible ISP congestion or local Wi-Fi/router issue."
            )
            actions = [
                "Stop background downloads.",
                "Test using Ethernet if possible.",
                "Restart the router if the issue continues.",
                "Contact the ISP if the problem repeats.",
            ]

        elif speed.get("status") in {"bad", "warning"}:
            cause, actions = self._speed_diagnosis(speed, router_ping)

        elif router_ping.get("status") in {"warning", "bad"}:
            cause = (
                "Router did not respond to ping, but internet quality checks look healthy. "
                "The router may block ping, so this is not enough by itself to prove a local problem."
            )
            actions = [
                "Confirm the router IP in .env matches your default gateway.",
                "Open the router admin page in a browser and check whether it is reachable.",
                "Only restart the router if other devices also have internet problems.",
            ]
            overall_status = max(
                ["warning", overall_status], key=lambda status: STATUS_RANK.get(status, 1)
            )

        if self._looks_like_isp_congestion(ping, packet_loss, router_ping):
            cause = "Possible ISP congestion: internet latency or loss is degraded while router ping is healthy."
            actions = [
                "Test again at a different time of day.",
                "Check whether other devices are saturating the connection.",
                "Contact the ISP if congestion repeats during peak hours.",
            ]

        return self._diagnosis(overall_status, cause, actions)

    def _effective_statuses(
        self, by_name: dict[str, dict], check_results: list[dict]
    ) -> list[str]:
        statuses = []
        router_ping = by_name.get("router_ping", {})
        ping = by_name.get("ping_latency", {})
        packet_loss = by_name.get("packet_loss", {})
        dns = by_name.get("dns_health", {})

        for item in check_results:
            status = item.get("status", "warning")
            if item.get("name") == "router_ping" and router_ping.get("status") == "bad":
                if (
                    ping.get("status") == "healthy"
                    and packet_loss.get("status") == "healthy"
                    and dns.get("status") == "healthy"
                ):
                    status = "warning"
            statuses.append(status)
        return statuses or ["warning"]

    def _has_real_local_issue(
        self, router_ping: dict, ping: dict, packet_loss: dict
    ) -> bool:
        router_bad = router_ping.get("status") in {"warning", "bad"}
        internet_quality_bad = ping.get("status") in {"warning", "bad"} or packet_loss.get(
            "status"
        ) in {"warning", "bad"}
        return router_bad and internet_quality_bad

    def _speed_diagnosis(self, speed: dict, router_ping: dict) -> tuple[str, list[str]]:
        details = speed.get("details", {})
        bottleneck = details.get("bottleneck", "internet")
        download = details.get("download_mbps")
        upload = details.get("upload_mbps")
        expected_download = details.get("expected_download_mbps")
        expected_upload = details.get("expected_upload_mbps")

        if bottleneck == "upload":
            cause = (
                f"Upload speed is the main problem: {upload} Mbps measured "
                f"against {expected_upload} Mbps expected."
            )
            actions = [
                "Pause cloud backups, video calls, torrents, and large uploads.",
                "Run another speed test while connected by Ethernet if possible.",
                "Restart the router if upload stays low after stopping uploads.",
                "Contact the ISP and report low upload speed if it repeats.",
            ]
        elif bottleneck == "download":
            cause = (
                f"Download speed is the main problem: {download} Mbps measured "
                f"against {expected_download} Mbps expected."
            )
            actions = [
                "Pause streaming, game downloads, and large file downloads.",
                "Run another speed test while connected by Ethernet if possible.",
                "Restart the router if download stays low with no other traffic.",
                "Contact the ISP and report low download speed if it repeats.",
            ]
        else:
            cause = "Slow speed detected compared with the expected plan speed."
            actions = [
                "Pause large downloads, uploads, or cloud backups.",
                "Run another speed test using Ethernet.",
                "Restart the router if speeds remain low.",
                "Contact the ISP if speeds stay below plan expectations.",
            ]

        if router_ping.get("status") == "bad":
            actions.append(
                "Router ping also failed, but many routers block ping. Verify the router IP before treating that as the cause."
            )
        return cause, actions

    def _looks_like_isp_congestion(
        self, ping: dict, packet_loss: dict, router_ping: dict
    ) -> bool:
        internet_degraded = ping.get("status") == "warning" or packet_loss.get(
            "status"
        ) in {"warning", "bad"}
        return internet_degraded and router_ping.get("status") == "healthy"

    def _diagnosis(
        self, overall_status: str, likely_cause: str, recommended_actions: list[str]
    ) -> dict:
        return {
            "overall_status": overall_status,
            "likely_cause": likely_cause,
            "recommended_actions": recommended_actions,
        }
