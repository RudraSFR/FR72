# FR72 Anti-Ransomware

* **Full Title:** FR72 Anti-Ransomware: Behaviour-Based Detection and Backup-Based Recovery Prototype
* **Course:** CS508 — Minor Project (5th Semester, B.Tech CSE)
* **Institution:** RGPV Bhopal / Rustamji Institute of Technology (RJIT)
* **Mentor:** Dr. Jagdish Makhijani

## 1. Overview

FR72 Anti-Ransomware is a defensive cybersecurity prototype built with Python, Flask, `watchdog`, `pystray`, and `tkinter`. It monitors file-system activity inside a target directory, evaluates behaviour-based risk within a sliding time window, flags suspicious extensions or activity bursts, logs events to SQLite (`data/fr72.db`), triggers desktop notifications and alert popups, provides incident-response guidance, supports SHA-256 snapshot backup/verification/recovery, and exposes a local Flask web dashboard (`http://127.0.0.1:5000`).

> **Scope Note:** This is an educational defensive prototype operating on controlled test files and simulated workflows. It is not real ransomware and does not replace commercial kernel-level endpoint protection or isolated immutable backups.

## 2. Key Features

* **Real-Time Behaviour Monitoring (`src/monitor.py`):** Tracks file creation, modification, rename/move, deletion, and suspicious extension bursts within a configurable sliding time window and threshold, emitting `INFO`, `WARNING`, and `CRITICAL` alerts.
* **SHA-256 Backup, Verification & Recovery (`src/backup.py`):** Creates snapshots of monitored files, computes SHA-256 hashes for integrity verification, and restores files cleanly.
* **SQLite Persistence & Settings (`src/database.py`):** Stores monitoring events, backup records, and configurable parameters (watched directory, thresholds, time window, monitoring state) in `data/fr72.db`.
* **Local Flask Dashboard & APIs (`src/app.py`, `templates/`, `static/`):** Serves Dashboard, Alerts, Recovery, Assistant, Guide, and Settings views at `http://127.0.0.1:5000` along with JSON/action endpoints.
* **Incident Response & Assistant (`src/incident_response.py`, `src/assistant.py`):** Offers structured containment, recovery, and verification steps alongside rule-based guidance.
* **Desktop Launcher, Tray, Control Box & Alerts (`main.py`, `src/tray.py`, `src/notifier.py`):** Supports standalone PyInstaller builds (`dist/FR72.exe`), system tray actions, a movable/minimizable/closable `FR72 Monitor` widget, desktop toast notifications, and center alert popups.
* **Controlled Simulation (`src/simulate.py`):** Runs safe dummy test workflows on controlled test files to demonstrate detection, alerting, and recovery end-to-end.

## 3. Project Structure

```text
Fr72-Anti-Ransomware/
├── main.py                      # Application entry point (Flask, monitor, tray, widget)
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
├── src/
│   ├── app.py                   # Flask web routes, dashboard context & APIs
│   ├── monitor.py               # File-system watcher & sliding-window detector
│   ├── backup.py                # Snapshot backup, SHA-256 check & restore logic
│   ├── database.py              # SQLite schema, event/backup storage & settings
│   ├── simulate.py              # Safe dummy simulation flow
│   ├── notifier.py              # Desktop toast & popup alert handler
│   ├── tray.py                  # System tray menu & floating monitor control box
│   ├── assistant.py             # Rule-based response assistant
│   └── incident_response.py     # Incident response guidance rules
├── templates/                   # HTML templates for the Flask dashboard
├── static/                      # Stylesheets and static assets
├── tests/                       # Unit tests (dashboard, alerts, detection, incident response)
├── docs/                        # Module and test notes
├── data/                        # Local SQLite database (fr72.db)
├── backups/                     # Snapshot backup storage
└── test_files/                  # Controlled test files directory