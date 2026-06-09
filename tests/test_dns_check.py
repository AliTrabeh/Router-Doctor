import socket

from src.checks import dns_check


def test_dns_health_is_healthy_when_domains_resolve(monkeypatch) -> None:
    def fake_getaddrinfo(domain, port):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    result = dns_check.check_dns_health(["example.com", "cloudflare.com"])

    assert result["name"] == "dns_health"
    assert result["status"] == "healthy"
    assert result["value"] is not None
    assert len(result["details"]["domains"]) == 2


def test_dns_health_is_bad_when_all_domains_fail(monkeypatch) -> None:
    def fake_getaddrinfo(domain, port):
        raise socket.gaierror("mock failure")

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    result = dns_check.check_dns_health(["example.com", "cloudflare.com"])

    assert result["status"] == "bad"
    assert result["value"] is None
    assert "failed" in result["message"].lower()


def test_dns_health_is_warning_when_some_domains_fail(monkeypatch) -> None:
    def fake_getaddrinfo(domain, port):
        if domain == "bad.example":
            raise socket.gaierror("mock failure")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    result = dns_check.check_dns_health(["example.com", "bad.example"])

    assert result["status"] == "warning"
    assert result["value"] is not None
