# FR72 Anti-Ransomware

## 1. Project Overview

FR72 Anti-Ransomware is a lightweight cybersecurity prototype designed to identify suspicious file activities through behaviour-based monitoring. It provides explainable risk alerts, maintains incident records, and supports backup-based file recovery with SHA-256 integrity verification.

## 2. Objectives

- Monitor file activities in a dedicated test directory.
- Identify suspicious patterns in file operations.
- Generate explainable risk alerts.
- Maintain incident logs using SQLite.
- Create and verify backups.
- Support safe backup-based recovery.
- Provide a simple local web dashboard.

## 3. Key Features

- Behaviour-based file activity monitoring.
- Risk scoring and explainable alerts.
- SQLite-based event logging.
- Backup creation and verification.
- SHA-256 file integrity checking.
- Backup-based recovery.
- Local web dashboard.

## 4. Technology Stack

- Python 3.13
- Flask
- SQLite
- Watchdog
- hashlib and shutil
- HTML, CSS and JavaScript
- Git and GitHub
- Visual Studio Code

## 5. Project Structure

- `src/monitor.py` – File activity monitoring and detection.
- `src/backup.py` – Backup creation, verification and recovery.
- `src/app.py` – Local web dashboard.
- `test_files/` – Dedicated directory for harmless testing.
- `backups/` – Backup storage.
- `data/` – SQLite database storage.

## 6. Safety Scope

The prototype is designed to operate within a dedicated test directory using harmless test files. It is an academic prototype and is not intended to replace commercial antivirus software.

## 7. Team Members and Responsibilities

- Rudra Tiwari – Team Leader, Research and Analysis, Dashboard Integration.
- Shivansh Mishra – Developer, Behaviour-Based Detection Module.
- Rishu Sharma – Testing and Documentation.

## 8. Academic Details

Course: CS508 – Minor Project  
Department: Computer Science and Engineering  
Institution/College: RGPV Bhopal/Rjit BSF Tekkenpur
