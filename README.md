# FR72 Anti-Ransomware

Behaviour-based ransomware detection and backup-based recovery prototype developed as a 5th-semester B.Tech CSE Minor Project-I (CS-508) at RJIT (RGPV).

> Academic & Safety Note: User-mode academic prototype evaluated on harmless sample files in controlled directories; no live malware execution, kernel minifilter drivers, or hardware HSM vaults.

## Key Features
- Real-Time Monitoring (`src/monitor.py`): `watchdog` tracking for create, modify, rename, move, and delete events.
- Sliding-Window Detection: Burst scoring using `WINDOW_SECONDS` and `EVENT_THRESHOLD` with `INFO`, `WARNING`, and `CRITICAL` alerts.
- SQLite Persistence (`src/database.py`): Events, alerts, backup manifests, and runtime configuration.
- SHA-256 Backup & Recovery (`src/backup.py`): Timestamped snapshots with SHA-256 verification (`Verified` / `Mismatch`).
- Flask SOC Dashboard & APIs (`src/app.py`): Local UI at `[http://127.0.0.1:5000](http://127.0.0.1:5000)`, assistant, and guided incident response.
- Desktop Controls & Packaging: Tray (`src/tray.py`), floating/popup alerts (`src/notifier.py`), safe simulation (`src/simulate.py`), and `FR72.spec`.

## Setup & Run (Windows)
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py

## Tests & Packaging
python -m unittest discover tests -v
pyinstaller --noconfirm --clean FR72.spec

## Repository Notes
- Portfolio mirror: `RudraSFR/FR72`
- College submission context (`0902cs`) kept separate/private.
