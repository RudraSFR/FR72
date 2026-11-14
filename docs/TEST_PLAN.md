# FR72 Anti-Ransomware – Test Plan

## 1. Purpose

This document defines the testing activities planned for the FR72 Anti-Ransomware prototype. Testing focuses on behaviour-based file activity monitoring, incident logging, backup verification, recovery and dashboard integration.

## 2. Testing Environment

- Operating System: Windows 11
- Programming Language: Python 3.13
- Framework: Flask
- Database: SQLite
- Monitoring Library: Watchdog
- Testing Directory: test_files/

## 3. Test Cases

| Test ID | Test Description | Expected Result |
|---|---|---|
| TC01 | Create a harmless test file | File creation event is recorded |
| TC02 | Modify a test file | Modification event is recorded |
| TC03 | Rename a test file | Rename activity is recorded |
| TC04 | Delete a test file | Deletion event is recorded |
| TC05 | Create a backup | Backup is created successfully |
| TC06 | Verify backup integrity | SHA-256 verification succeeds for unchanged files |
| TC07 | Restore a backup | Selected files are restored successfully |
| TC08 | Open the Flask dashboard | Dashboard displays available event data |
| TC09 | Generate normal file activity | Event appears in the monitoring system and dashboard |

## 4. Testing Status

The backup creation, verification and recovery workflow has been tested successfully.

The local dashboard and monitoring integration have also been tested.

Additional detection testing and false-positive evaluation remain part of the ongoing work.

## 5. Evaluation Parameters

- Detection of relevant file activities.
- Correctness of event logging.
- Explainability of risk alerts.
- False-positive observations during normal activity.
- Backup integrity verification.
- Successful recovery of backed-up files.
- Dashboard data presentation.

## 6. Limitations

The prototype operates within a dedicated test directory. Its results are based on controlled academic testing and do not establish protection against every ransomware variant.

## 7. Future Work

- Improve behaviour-based detection.
- Reduce false-positive alerts.
- Expand testing coverage.
- Improve dashboard presentation.
- Complete documentation and final evaluation.