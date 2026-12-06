@'
# FR72 Anti-Ransomware

**Full Title:** FR72 Anti-Ransomware: Behaviour-Based Detection and Backup-Based Recovery Prototype  
**Course:** CS508 — Minor Project (5th Semester, B.Tech CSE)  
**Institution:** RGPV Bhopal / Rustamji Institute of Technology (RJIT)  
**Mentor:** Dr. Jagdish Makhijani  

## 1. Overview
FR72 Anti-Ransomware is a defensive academic cybersecurity prototype that monitors file-system activity inside a controlled `test_files/` directory, evaluates behaviour-based risk within a sliding time window, flags suspicious extensions or bursts, logs events to SQLite (`data/fr72.db`), provides defensive incident-response guidance, and displays status on a local Flask web dashboard.

> Scope Note: This is an educational defensive prototype operating on controlled test files. It is not ransomware and does not replace commercial endpoint protection.

## 2. Project Structure
```text
FR72-Shield/
├── README.md
├── requirements.txt
├── src/
│   ├── monitor.py
│   ├── incident_response.py
│   └── app.py
├── tests/
│   ├── test_detection.py
│   ├── test_dashboard.py
│   └── test_incident_response.py
├── docs/
│   ├── DETECTION_MODULE.md
│   └── TEST_RESULTS.md
├── data/
│   └── fr72.db
├── backups/
└── test_files/