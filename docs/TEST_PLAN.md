# FR72 Anti-Ransomware — Test Plan

## 1. Purpose

This document defines the testing approach for the FR72 Anti-Ransomware prototype. Testing focuses on behaviour-based file monitoring, risk scoring, event logging, incident-response guidance, backup integrity, recovery and dashboard integration.

## 2. Testing Environment

- Operating System: Windows 11
- Programming Language: Python 3.13
- Framework: Flask
- Database: SQLite
- Monitoring Library: Watchdog
- Testing Framework: Python unittest
- Monitoring Directory: `test_files/`

## 3. Functional Test Cases

| Test ID | Test Description | Expected Result |
|---|---|---|
| TC01 | Create a harmless test file | Creation event is recorded |
| TC02 | Modify a test file | Modification event is recorded |
| TC03 | Rename a test file | Rename activity is recorded |
| TC04 | Delete a test file | Deletion event is recorded |
| TC05 | Create a backup | Timestamped backup is created |
| TC06 | Verify backup integrity | SHA-256 verification succeeds for unchanged files |
| TC07 | Restore a backup | Verified manifest-listed files are restored |
| TC08 | Open the Flask dashboard | Dashboard displays available event data |
| TC09 | Generate normal file activity | Activity is evaluated and logged |
| TC10 | Generate controlled suspicious activity | Risk score and guidance are generated |
| TC11 | Generate high-risk activity | Desktop alert handling is tested |
| TC12 | Modify a backup file | Backup verification reports an integrity mismatch |

## 4. Testing Status

Automated unit and integration tests cover detection, incident response, backup creation and recovery, backup verification, dashboard rendering and desktop alerts.

Controlled detection and false-positive evaluation have been completed for the scenarios documented in `FALSE_POSITIVE_EVALUATION.md`.

The updated backup restoration test also checks that unrelated files are preserved.

## 5. Evaluation Parameters

- Correct recording of monitored file-system events.
- Behaviour-based risk scoring.
- Explainability of risk alerts.
- Normal-activity false-positive observations.
- Detection of selected suspicious activity patterns.
- Backup availability and SHA-256 integrity.
- Successful restoration of manifest-listed files.
- Preservation of unrelated files during restoration.
- Dashboard and desktop alert functionality.

## 6. Known Limitations

The prototype monitors only a dedicated test directory. File-reading operations are not currently monitored. Detection relies on heuristic rules and does not guarantee protection against every ransomware variant.

All testing is performed using harmless files and controlled activity.

## 7. Future Work

- Expand controlled test scenarios.
- Improve detection rules and configurable thresholds.
- Add process-level context where permitted.
- Improve incident report export.
- Improve the dashboard and desktop application interface.
- Evaluate optional AI-assisted incident explanation and response recommendations.
