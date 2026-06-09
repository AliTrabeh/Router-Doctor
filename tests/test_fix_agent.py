from src.agents.fix_agent import (
    parse_default_gateway,
    parse_process_connection_summary,
)


def test_parse_default_gateway_from_same_line() -> None:
    output = """
Windows IP Configuration

Wireless LAN adapter Wi-Fi:
   Default Gateway . . . . . . . . . : 192.168.1.1
"""

    assert parse_default_gateway(output) == "192.168.1.1"


def test_parse_default_gateway_from_next_line() -> None:
    output = """
Ethernet adapter Ethernet:
   Default Gateway . . . . . . . . . :
                                       10.0.0.1
"""

    assert parse_default_gateway(output) == "10.0.0.1"


def test_parse_process_connection_summary() -> None:
    output = """
1234,7,chrome
88,2,svchost
bad line
"""

    processes = parse_process_connection_summary(output)

    assert processes == [
        {"process_id": 1234, "connection_count": 7, "process_name": "chrome"},
        {"process_id": 88, "connection_count": 2, "process_name": "svchost"},
    ]
