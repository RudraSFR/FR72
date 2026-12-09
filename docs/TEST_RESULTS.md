# FR72 Anti-Ransomware — Test Results

## 1. Test Environment

- Operating System: Windows 11
- Python: 3.13.15
- Environment: Project virtual environment (`.venv`)
- Working Directory: `C:\Users\Rudra\FR72-Anti-Ransomware`
- Monitoring Directory: `test_files/`
- Test Framework: Python `unittest`

## 2. Automated Unit and Integration Tests

The automated test suite covers the following modules:

| Test Module | Coverage |
|---|---|
| `test_detection.py` | Single-file activity, multi-file behaviour, suspicious extensions and sliding-window evaluation |
| `test_incident_response.py` | Low, medium and high-risk guidance with backup status |
| `test_backup.py` | Backup creation, restoration and preservation of unrelated files |
| `test_backup_status.py` | No backup, valid backup and modified backup verification |
| `test_dashboard.py` | Flask dashboard response and required sections |
| `test_desktop_alert.py` | Alert content, cooldown, background notification and platform handling |

## 3. Latest Automated Test Result — 9 December 2026

- Automated test suite: 18 tests.
- Latest run after safe-restore integration: completed without reported errors.
- Backup restore test confirmed that manifest-listed files were restored and an unrelated test file was preserved.

Run the following command to reproduce the test result:

`python -m unittest discover -s tests -v`

## 4. Controlled False-Positive and Detection Evaluation

| Test ID | Activity | Observed Result | Status |
|---|---|---|---|
| FP-01 | Create one normal text file | 0/100 — Low | PASS |
| FP-02 | Modify one normal text file | 0/100 — Low | PASS |
| FP-03 | Read normal files | No read event generated | LIMITATION |
| FP-04 | Create three files slowly | 0/100 — Low | PASS |
| DET-01 | Rapid modifications across three files | 75/100 — High | PASS |
| DET-02A | Single suspicious-extension rename | 55/100 — Medium | OBSERVED |
| DET-02B | Three modifications followed by suspicious rename | 90/100 — High | PASS |

### Interpretation

The tested normal file activities did not generate medium- or high-risk alerts.

Rapid multi-file modifications generated a high-risk score. A single suspicious-extension rename generated a medium-risk score, while the combined modification-and-rename scenario generated a high-risk score.

File-reading operations are not monitored by the current implementation. The reading scenario is therefore documented as a monitoring limitation, not as a successful read-event detection test.

These observations do not establish zero false positives or guaranteed detection of all ransomware.

## 5. Backup and Recovery Verification

The backup module creates timestamped snapshots and records file hashes in `manifest.json`.

The backup status function checks the latest snapshot against its recorded SHA-256 hashes.

The updated restore test verifies that:

- Backup files are checked against their manifest hashes.
- Manifest-listed files are restored.
- Unrelated files are preserved.
- The test-created backup and temporary test files are cleaned up after the test.

Latest restore test output confirmed restoration of 8 manifest-listed files and preservation of the unrelated test file.

## 6. Dashboard and Desktop Alert Verification

Previous dashboard verification returned HTTP 200 OK from the local Flask route.

Automated tests cover dashboard rendering and desktop alert behaviour, including alert cooldown and platform handling.

## 7. Verification Commands

Syntax check:

`python -m compileall -q src tests`

Automated tests:

`python -m unittest discover -s tests -v`

Whitespace and patch validation:

`git diff --check`

## 8. Limitations

- Tests use a controlled academic environment and harmless files.
- Monitoring is restricted to `test_files/`.
- File-reading operations are not tracked.
- Detection uses heuristic thresholds and can produce false positives or false negatives.
- Results do not demonstrate protection against every real-world ransomware variant.

## 9. Conclusion

The automated tests and controlled scenarios demonstrate the prototype's principal monitoring, alerting, dashboard, backup verification and recovery workflows. The results are limited to the scenarios documented in this report.
