# FR72 Anti-Ransomware — Test Results

## Environment
- OS: Windows 11
- Python: 3.13.15 (`.venv`)
- Working Directory: `C:\Users\Rudra\FR72-Shield`

## Automated Unit & Integration Tests (`unittest`)
- `tests/test_detection.py`: Single-file edit low-risk, moderate multi-file changes medium-risk, rapid multi-file burst high-risk, suspicious extension rename high-risk, and 10-second sliding window reset checks.
- `tests/test_dashboard.py`: Flask `/` route availability (`200 OK`) and rendering of Incident Response Guidance and Backup and Recovery Status sections.
- `tests/test_incident_response.py`: High-risk guidance with verified vs. unverified backup status, plus medium-risk and low-risk guidance checks.

## Verification Commands
- Syntax check: `python -m compileall -q src tests`
- Test runner: `python -m unittest discover -s tests -v`

## Actual Verification Results — 7 December 2026

| Verification | Result |
|---|---|
| Automated unit and integration tests | 10/10 PASSED |
| Python compile check | PASSED |
| Flask dashboard HTTP response | 200 OK |
| Live medium-risk demonstration | 35/100 — Medium Risk |
| Backup creation | 9 files backed up |
| SHA-256 integrity verification | 9/9 PASSED |
| Isolated restore verification | 9/9 files restored and verified |

### Backup and Recovery Verification
A timestamped backup was created successfully. Its nine backed-up files passed SHA-256 integrity verification. The restore function was additionally tested in an isolated temporary directory to avoid modifying the original test workspace. All nine files were restored and verified successfully.

### Live Demonstration
The dashboard displayed monitored file-system activity, risk information, incident-response guidance, and recent event records. A controlled multi-file activity demonstration produced a medium-risk score of 35/100.

### Test Limitations
These results apply to the controlled academic test environment and do not establish protection against every real-world ransomware variant.
