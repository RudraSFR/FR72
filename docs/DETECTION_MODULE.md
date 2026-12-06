# Detection Module (`src/monitor.py`)

## How It Works
`monitor.py` watches the `test_files/` folder using `watchdog` and evaluates file changes inside a **10-second sliding window**. Every event gets a risk score between `0` and `100` along with a short explanation and is saved to `data/fr72.db`.

## Detection Rules
1. **10-Second Activity Burst:** Tracks `CREATED`, `MODIFIED`, `RENAMED/MOVED`, and `DELETED` events along with the number of unique files affected. Repeated edits on a single file are scored lower than rapid changes across multiple files (`>= 3` files).
2. **Suspicious Extensions & Renames:** Checks for ransomware-style extensions (`.locked`, `.enc`, `.encrypted`, `.crypt`, `.crypto`, `.ransom`, `.wnry`, `.locky`). Renaming a normal file to one of these extensions adds a higher penalty.
3. **Multi-File Deletion:** Adds extra risk if `>= 3` different files are deleted within 10 seconds.

## Risk Levels
- **Low Risk (`0 - 29`):** Normal single-file activity.
- **Medium Risk (`30 - 69`):** `>= 4` changes across `>= 2` files in 10s, repeated edits on one file, or an isolated suspicious extension.
- **High Risk (`70 - 100`):** `>= 8` events across `>= 3` files in 10s, or suspicious extension renames combined with multi-file activity.

## Running Tests
```powershell
python -m unittest discover -s tests -v
