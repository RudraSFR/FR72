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
