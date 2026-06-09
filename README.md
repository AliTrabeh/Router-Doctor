# Router Doctor

Router Doctor is a light MVP for monitoring home internet health. It runs simple checks, stores results in SQLite, diagnoses likely causes, prints a console summary, and can optionally send Telegram alerts for important degraded states.

## MVP Features

- Internet connection check
- Ping latency check
- Packet loss check
- DNS health check
- Internet speed check
- Router ping support for local/router/Wi-Fi diagnosis
- Safe fix tools for gateway detection, DNS flush, IP lease renew, and network process visibility
- SQLite history for check results, diagnoses, alerts, and fix attempts
- Optional Telegram alerts through the Bot API
- Scheduled runs with APScheduler

## Setup on Windows PowerShell

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and adjust the values for your network:

```env
ROUTER_IP=192.168.1.1
PING_TARGETS=8.8.8.8,1.1.1.1
DNS_TEST_DOMAINS=google.com,cloudflare.com,youtube.com
EXPECTED_DOWNLOAD_MBPS=100
EXPECTED_UPLOAD_MBPS=10
CHECK_INTERVAL_MINUTES=5
DATABASE_PATH=data/router_doctor.db

TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
ENABLE_TELEGRAM=false
```

Telegram is optional. Router Doctor will not crash if Telegram settings are missing. Alerts are only sent when `ENABLE_TELEGRAM=true`, `TELEGRAM_BOT_TOKEN` is set, `TELEGRAM_CHAT_ID` is set, and the diagnosis status is `bad` or `critical`.

## Usage

Initialize the database:

```powershell
python main.py --init-db
```

Run one health check and exit:

```powershell
python main.py --once
```

Run scheduled checks:

```powershell
python main.py --schedule
```

Stop scheduled mode with `Ctrl+C`.

Start the local GUI:

```powershell
python main.py --gui
```

Then open:

```text
http://127.0.0.1:5000
```

The GUI shows the latest overall status, likely problem, recommended actions, and detailed cards for internet connection, speed, ping, packet loss, DNS, and router ping. Use the **Run Health Check** button to trigger a fresh check from the page.

The **Fix Tools** panel can run safe local actions:

- **Detect Router IP**: reads the Windows default gateway and compares it with `ROUTER_IP`.
- **Flush DNS Cache**: runs `ipconfig /flushdns`.
- **Renew IP Lease**: runs `ipconfig /renew`.
- **Show Network Apps**: lists processes with established network connections.

Router Doctor logs fix attempts in SQLite. It does not change router admin settings, Wi-Fi settings, firewall rules, or kill applications.

## Tests

Run tests:

```powershell
pytest
```

## Notes

- This MVP uses Windows-compatible `ping` through `subprocess`.
- Failed checks return structured results instead of crashing the app.
- Speed tests can take time and depend on the public speedtest service being available.
- Telegram tokens are not printed by the app.
