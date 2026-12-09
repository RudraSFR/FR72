# FR72 Anti-Ransomware: Behaviour-Based Detection and Backup-Based Recovery Prototype

**Course:** CS508 — Minor Project (5th Semester, B.Tech CSE)  
**Institution:** RGPV Bhopal / Rustamji Institute of Technology (RJIT)  
**Mentor:** Dr. Jagdish Makhijani  
**Submission Date:** December 20, 2026

## Team Members

- **Rudra Pratap Tiwari** — Team Leader, Research & Analysis, Integration & Coordination
- **Shivansh Mishra** — Developer, Behaviour-Based Detection Module
- **Rishu Sharma** — Testing & Documentation

---

## 1. Abstract

FR72 Anti-Ransomware is an educational defensive cybersecurity prototype developed using Python. It demonstrates how suspicious file-system activity can be identified through behaviour-based monitoring and how backup integrity can support recovery.

The system monitors a designated test directory, evaluates file activity within a 10-second sliding window, calculates a risk score from 0 to 100, and records events in an SQLite database. It provides incident-response guidance, SHA-256 backup verification, controlled file restoration, Windows desktop alerts, and a local Flask dashboard.

The prototype is designed for controlled academic evaluation using harmless test files. It does not execute real ransomware or claim to replace commercial endpoint security products.

## 2. Problem Statement

Rapid and unusual file modifications, suspicious file extensions, and unreliable backups can make it difficult to identify and recover from ransomware-like activity.

The project demonstrates a lightweight and explainable approach to monitoring selected file-system events, presenting risk information, and verifying backup integrity before recovery.

## 3. Objectives

- Monitor selected file-system activities in a controlled directory.
- Identify suspicious patterns using behaviour-based rules.
- Calculate and display explainable risk scores.
- Store event records in SQLite.
- Provide incident-response guidance based on risk and backup status.
- Create timestamped backups and verify their integrity using SHA-256.
- Restore verified backup files without deleting unrelated files.
- Display monitoring and recovery information through a local dashboard.

## 4. Scope and Ethical Boundaries

- Monitoring is restricted to the project's designated `test_files/` directory.
- Testing uses harmless files and controlled file operations.
- No real ransomware payload, exploit code, or destructive attack simulation is included.
- The prototype does not provide system-wide kernel monitoring or enterprise EDR functionality.
- Results apply only to the documented academic test scenarios.

## 5. Technology Stack

- **Language:** Python 3.13
- **Monitoring:** Watchdog
- **Web Framework:** Flask
- **Database:** SQLite
- **Integrity Verification:** SHA-256
- **Interface:** HTML, CSS and JavaScript
- **Testing:** Python unittest
- **Development Environment:** Windows 11 and Visual Studio Code

## 6. System Architecture and Modules

### 6.1 Behaviour-Based Monitoring — `src/monitor.py`

Monitors file creation, modification, rename/move and deletion events inside `test_files/`.

The detection logic uses a 10-second sliding window and configurable risk thresholds. Suspicious extensions include `.locked`, `.enc`, `.encrypted`, `.crypt`, `.crypto`, `.ransom`, `.wnry` and `.locky`.

The system calculates a risk score and records relevant events in `data/fr72.db`.

### 6.2 Incident Response — `src/incident_response.py`

Provides guidance according to risk level and backup verification status.

- High risk: score of 70 or above.
- Medium risk: score of 30 to 69.
- Low risk: score below 30.

### 6.3 Backup and Recovery — `src/backup.py`

Creates timestamped backup snapshots and stores SHA-256 hashes in a manifest.

The backup verification function checks the latest snapshot against its manifest. The restore process validates the manifest entries and file hashes before restoring listed files. Unrelated files are preserved rather than automatically deleted.

### 6.4 Desktop Alerts

The desktop alert module provides Windows notifications for relevant high-risk activity and includes cooldown handling to reduce repeated notifications.

### 6.5 Web Dashboard — `src/app.py`

The local Flask dashboard is available at:

`http://127.0.0.1:5000`

It displays event statistics, recent activity, risk information, incident-response guidance and backup verification status.

## 7. Testing and Evaluation

Automated tests use Python's built-in `unittest` framework.

The test suite covers:

1. Behaviour-based detection and sliding-window evaluation.
2. Incident-response guidance for different risk levels.
3. Backup creation, restoration and unrelated-file preservation.
4. Backup integrity verification, including modified and unavailable backups.
5. Dashboard availability and content rendering.
6. Desktop alert messages, cooldown and platform handling.

Controlled evaluation results are documented in `FALSE_POSITIVE_EVALUATION.md`.

### Key Controlled Evaluation Results

- Single normal file creation: 0/100 — Low.
- Single normal file modification: 0/100 — Low.
- Slow creation of three normal files: 0/100 — Low.
- Rapid multi-file modifications: 75/100 — High.
- Single suspicious-extension rename: 55/100 — Medium.
- Three modifications followed by suspicious rename: 90/100 — High.

No real ransomware or destructive payload was used.

## 8. Limitations

- Monitoring is limited to the designated test directory.
- File-reading operations are not currently monitored.
- Detection relies on heuristic rules and thresholds; false positives and false negatives are possible.
- A single suspicious-extension rename may produce a medium-risk score rather than a high-risk alert.
- The prototype does not identify every ransomware family or guarantee detection of all attacks.
- The dashboard is a local prototype and is not designed as a production multi-user service.
- The system is not a replacement for professional endpoint protection or a dedicated backup solution.

## 9. Future Enhancements

- Configurable monitoring policies and thresholds.
- Additional controlled detection scenarios.
- Process-level context correlation where permitted.
- Exportable incident reports.
- Improved desktop application interface and Windows packaging.
- Optional AI-assisted explanation of verified alerts and context-aware response recommendations, subject to further development and evaluation.

## 10. Conclusion

FR72 Anti-Ransomware demonstrates the integration of behaviour-based file monitoring, risk scoring, incident-response guidance, desktop notifications, dashboard visibility and SHA-256-verified backup recovery.

The controlled evaluation showed low-risk results for the tested normal file activities and higher risk scores for selected suspicious activity patterns. Automated tests cover the principal modules, while the recovery test verifies that manifest-listed files can be restored without deleting unrelated files.

The project provides an educational demonstration of defensive cybersecurity concepts. Its results are limited to the documented test environment and do not establish production-level ransomware protection.
