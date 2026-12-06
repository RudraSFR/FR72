# FR72 Anti-Ransomware: Behaviour-Based Detection and Backup-Based Recovery Prototype

**Course:** CS508 — Minor Project (5th Semester, B.Tech CSE)  
**Institution:** RGPV Bhopal / Rustamji Institute of Technology (RJIT)  
**Mentor:** Dr. Jagdish Makhijani  
**Submission Target:** December 20, 2026 (Working Cutoff: December 15, 2026)

## Team Members
- **Rudra Pratap Tiwari** — Team Leader, Research & Analysis, Integration & Coordination
- **Shivansh Mishra** — Developer, Behaviour-Based Detection Module
- **Rishu Sharma** — Testing & Documentation

---

## 1. Abstract
Ransomware attacks rapidly alter, rename, or encrypt user files and demand payment for recovery. Because signature-only detection often misses new or modified variants, behavioural monitoring combined with verified backups provides a practical defensive baseline. This project presents **FR72 Anti-Ransomware**, an educational defensive prototype developed in Python for controlled testing on a designated `test_files/` directory. The system monitors file-system events in real time, computes a sliding-window behaviour risk score (`0–100`), logs events to SQLite, generates defensive incident-response guidance, provides SHA-256 backup creation and restore support, and displays status on a local Flask web dashboard.

## 2. Problem Statement
Students and small environments often lack visibility into sudden burst file modifications, suspicious file extensions, and clean recovery readiness after simulated or suspicious file changes. A lightweight, transparent, and testable local prototype is needed to demonstrate how behavioural heuristics, incident response steps, and integrity-checked backups work together.

## 3. Scope & Ethical Boundaries
- Operates strictly as an educational defensive prototype inside a controlled `test_files/` workspace.
- Does **not** include live ransomware payloads, exploit code, or system-wide kernel hooks.
- Does **not** claim to replace commercial Endpoint Detection and Response (EDR) or enterprise backup suites.

## 4. System Architecture & Modules
- **`src/monitor.py` (Behaviour-Based Detection & Logging):** Watches `test_files/` using `watchdog`, evaluates activity within a 10-second sliding window (burst events, repeated edits, deletions, and suspicious extensions such as `.locked`, `.enc`, `.encrypted`, `.crypt`, `.crypto`, `.ransom`, `.wnry`, `.locky`), calculates a `0–100` risk score, logs records to SQLite (`data/fr72.db`), and prints guidance on medium/high risk.
- **`src/incident_response.py` (Incident Response Guidance):** Maps risk scores (`high >= 70`, `medium >= 30`, `low < 30`) and backup verification state to clear defensive response actions.
- **`src/backup.py` (SHA-256 Backup & Restore):** Creates timestamped snapshots in `backups/`, records SHA-256 hashes in `manifest.json`, verifies file integrity, and restores clean files on `--restore`.
- **`src/app.py` (Local Flask Dashboard):** Serves a local web interface (`http://127.0.0.1:5000`) showing total events, high/medium risk counts, latest risk score, incident guidance, recent SQLite activity, and backup SHA-256 status.

## 5. Testing & Verification
Automated unit and integration tests in `tests/` verify:
1. **Detection (`tests/test_detection.py`):** Low-risk single edits, medium-risk multi-file changes, high-risk burst activity, high-risk suspicious extension renames, and sliding-window expiration.
2. **Incident Response (`tests/test_incident_response.py`):** Guidance levels and backup verification messaging across high, medium, and low risk scores.
3. **Dashboard (`tests/test_dashboard.py`):** HTTP `200` rendering of Incident Response Guidance and Backup and Recovery Status sections.
4. **Backup & Restore (`tests/test_backup.py`):** Snapshot creation, simulated file loss/lock rename, and clean restoration.

## 6. Limitations & Future Scope
- **Limitations:** Heuristic thresholds (`WINDOW_SECONDS = 10`, `MEDIUM_THRESHOLD = 4`, `HIGH_THRESHOLD = 8`) are tuned for controlled test scenarios and can produce false positives/negatives under unusual workloads; scoped to `test_files/`.
- **Future Scope:** Add configurable policy profiles, process-level context correlation (where permitted), richer exportable incident reports, and broader test suites.

## 7. Actual Results and Conclusion

The project was verified through automated tests, syntax validation, dashboard execution, controlled file-activity demonstrations, and backup-recovery checks. All 10 automated unit and integration tests passed. The Python compile check completed successfully, and the Flask dashboard returned HTTP 200 OK.

During the controlled demonstration, FR72 registered a medium-risk activity score of 35/100. The backup module successfully created a snapshot containing nine files, and all nine files passed SHA-256 integrity verification. Restore functionality was separately verified in an isolated temporary directory, where all nine files were restored successfully.

FR72 demonstrates how behaviour-based monitoring, risk scoring, incident-response guidance, dashboard visibility, and integrity-checked backups can work together in a small defensive prototype. It is an educational project and is not intended to replace professional endpoint security products.
