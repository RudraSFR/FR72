import hashlib
import json
import sqlite3
from pathlib import Path

from flask import Flask, render_template_string, redirect, url_for


# ==========================================
# FR72 ANTI-RANSOMWARE DASHBOARD
# ==========================================

app = Flask(__name__)

PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "data" / "fr72.db"
BACKUP_DIR = PROJECT_DIR / "backups"


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

def get_database_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def get_dashboard_data():

    if not DB_PATH.exists():
        return {
            "error": "Database not found.",
            "total": 0,
            "high": 0,
            "medium": 0,
            "latest": [],
            "latest_score": 0
        }

    try:
        connection = get_database_connection()

        total = connection.execute(
            "SELECT COUNT(*) FROM events"
        ).fetchone()[0]

        high = connection.execute(
            "SELECT COUNT(*) FROM events WHERE risk_score >= 70"
        ).fetchone()[0]

        medium = connection.execute(
            "SELECT COUNT(*) FROM events WHERE risk_score >= 30 AND risk_score < 70"
        ).fetchone()[0]

        latest = connection.execute(
            """
            SELECT id, timestamp, action, file_path, risk_score, reason
            FROM events
            ORDER BY id DESC
            LIMIT 20
            """
        ).fetchall()

        latest_score = latest[0]["risk_score"] if latest else 0

        connection.close()

        return {
            "error": None,
            "total": total,
            "high": high,
            "medium": medium,
            "latest": latest,
            "latest_score": latest_score
        }

    except sqlite3.Error as error:
        return {
            "error": str(error),
            "total": 0,
            "high": 0,
            "medium": 0,
            "latest": [],
            "latest_score": 0
        }


# ==========================================
# BACKUP STATUS AND SHA-256 VERIFICATION
# ==========================================

def calculate_hash(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def get_latest_backup_status():

    if not BACKUP_DIR.exists():
        return {
            "available": False,
            "name": "No backup found",
            "verified": False,
            "file_count": 0,
            "message": "Backup folder not found."
        }

    backups = [
        folder for folder in BACKUP_DIR.iterdir()
        if folder.is_dir() and folder.name.startswith("backup_")
    ]

    backups.sort(
        key=lambda folder: folder.stat().st_mtime,
        reverse=True
    )

    if not backups:
        return {
            "available": False,
            "name": "No backup found",
            "verified": False,
            "file_count": 0,
            "message": "Create your first backup using backup.py."
        }

    latest_backup = backups[0]
    manifest_path = latest_backup / "manifest.json"

    if not manifest_path.exists():
        return {
            "available": True,
            "name": latest_backup.name,
            "verified": False,
            "file_count": 0,
            "message": "Manifest file missing."
        }

    try:
        with open(manifest_path, "r", encoding="utf-8") as file:
            manifest = json.load(file)

        files_data = manifest.get("files", manifest)

        if not isinstance(files_data, dict) or not files_data:
            return {
                "available": True,
                "name": latest_backup.name,
                "verified": False,
                "file_count": 0,
                "message": "Invalid or empty backup manifest."
            }

        verified_count = 0

        for relative_name, expected_hash in files_data.items():

            relative_path = Path(relative_name)

            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise ValueError("Unsafe path in backup manifest.")

            source = (latest_backup / relative_path).resolve()

            try:
                source.relative_to(latest_backup.resolve())
            except ValueError:
                raise ValueError("Backup path is outside backup folder.")

            if not source.is_file():
                raise FileNotFoundError(f"Missing file: {relative_name}")

            actual_hash = calculate_hash(source)

            if actual_hash != expected_hash:
                raise ValueError(f"Hash mismatch: {relative_name}")

            verified_count += 1

        return {
            "available": True,
            "name": latest_backup.name,
            "verified": True,
            "file_count": verified_count,
            "message": "SHA-256 verification successful."
        }

    except (OSError, ValueError, json.JSONDecodeError) as error:
        return {
            "available": True,
            "name": latest_backup.name,
            "verified": False,
            "file_count": 0,
            "message": str(error)
        }


# ==========================================
# DASHBOARD HTML
# ==========================================

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>FR72 Anti-Ransomware Dashboard</title>

    <meta http-equiv="refresh" content="15">

    <style>

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: Arial, sans-serif;
            background: #101827;
            color: #e5e7eb;
            padding: 25px;
        }

        .container {
            max-width: 1200px;
            margin: auto;
        }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 15px;
            margin-bottom: 30px;
        }

        h1 {
            color: #ffffff;
            font-size: 28px;
        }

        .subtitle {
            color: #9ca3af;
            margin-top: 8px;
        }

        .refresh {
            background: #2563eb;
            color: white;
            padding: 11px 18px;
            text-decoration: none;
            border-radius: 7px;
        }

        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 18px;
            margin-bottom: 28px;
        }

        .card {
            background: #1e293b;
            padding: 23px;
            border-radius: 12px;
            border: 1px solid #334155;
        }

        .card h3 {
            color: #9ca3af;
            font-size: 14px;
            margin-bottom: 14px;
        }

        .number {
            font-size: 32px;
            font-weight: bold;
            color: #ffffff;
        }

        .section {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 22px;
            margin-bottom: 25px;
            overflow-x: auto;
        }

        .section h2 {
            margin-bottom: 18px;
            font-size: 20px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            min-width: 750px;
        }

        th, td {
            padding: 13px;
            text-align: left;
            border-bottom: 1px solid #334155;
            font-size: 13px;
        }

        th {
            color: #93c5fd;
        }

        td {
            color: #d1d5db;
        }

        .risk {
            font-weight: bold;
        }

        .high {
            color: #f87171;
        }

        .medium {
            color: #fbbf24;
        }

        .low {
            color: #4ade80;
        }

        .status {
            padding: 7px 12px;
            border-radius: 6px;
            display: inline-block;
            font-size: 13px;
            font-weight: bold;
        }

        .success {
            background: #14532d;
            color: #86efac;
        }

        .warning {
            background: #713f12;
            color: #fde68a;
        }

        .error {
            background: #7f1d1d;
            color: #fecaca;
        }

        .backup-info {
            line-height: 2;
            color: #d1d5db;
        }

        .backup-info strong {
            color: white;
        }

        footer {
            text-align: center;
            color: #64748b;
            margin-top: 30px;
            font-size: 13px;
        }

        .empty {
            color: #9ca3af;
            padding: 15px 0;
        }

        .message {
            background: #7f1d1d;
            color: #fecaca;
            padding: 12px;
            border-radius: 7px;
            margin-bottom: 18px;
        }

        @media (max-width: 600px) {
            body {
                padding: 14px;
            }

            h1 {
                font-size: 22px;
            }
        }

    </style>
</head>

<body>

<div class="container">

    <header>

        <div>
            <h1>FR72 Anti-Ransomware</h1>
            <p class="subtitle">
                Behaviour-Based Detection and Backup-Based Recovery
            </p>
        </div>

        <a href="/" class="refresh">Refresh Dashboard</a>

    </header>


    {% if data.error %}
        <div class="message">
            Database Error: {{ data.error }}
        </div>
    {% endif %}


    <div class="cards">

        <div class="card">
            <h3>Total Monitored Events</h3>
            <div class="number">{{ data.total }}</div>
        </div>

        <div class="card">
            <h3>High Risk Events</h3>
            <div class="number">{{ data.high }}</div>
        </div>

        <div class="card">
            <h3>Medium Risk Events</h3>
            <div class="number">{{ data.medium }}</div>
        </div>

        <div class="card">
            <h3>Latest Risk Score</h3>
            <div class="number">{{ data.latest_score }}/100</div>
        </div>

    </div>


    <div class="section">

        <h2>Recent File Activity</h2>

        {% if data.latest %}

        <table>

            <thead>
                <tr>
                    <th>ID</th>
                    <th>Timestamp</th>
                    <th>Action</th>
                    <th>File Path</th>
                    <th>Risk Score</th>
                    <th>Reason</th>
                </tr>
            </thead>

            <tbody>

                {% for event in data.latest %}

                <tr>

                    <td>{{ event.id }}</td>

                    <td>{{ event.timestamp }}</td>

                    <td>{{ event.action }}</td>

                    <td>{{ event.file_path }}</td>

                    <td>
                        {% if event.risk_score >= 70 %}
                            <span class="risk high">
                                {{ event.risk_score }}/100
                            </span>
                        {% elif event.risk_score >= 30 %}
                            <span class="risk medium">
                                {{ event.risk_score }}/100
                            </span>
                        {% else %}
                            <span class="risk low">
                                {{ event.risk_score }}/100
                            </span>
                        {% endif %}
                    </td>

                    <td>{{ event.reason }}</td>

                </tr>

                {% endfor %}

            </tbody>

        </table>

        {% else %}

            <p class="empty">No monitoring events recorded yet.</p>

        {% endif %}

    </div>


    <div class="section">

        <h2>Backup and Recovery Status</h2>

        <div class="backup-info">

            <p>
                <strong>Latest Backup:</strong>
                {{ backup.name }}
            </p>

            <p>
                <strong>Backup Availability:</strong>

                {% if backup.available %}
                    <span class="status success">Available</span>
                {% else %}
                    <span class="status warning">Not Available</span>
                {% endif %}
            </p>

            <p>
                <strong>SHA-256 Integrity:</strong>

                {% if backup.verified %}
                    <span class="status success">Verified</span>
                {% elif backup.available %}
                    <span class="status error">Verification Failed</span>
                {% else %}
                    <span class="status warning">Not Checked</span>
                {% endif %}
            </p>

            <p>
                <strong>Files Verified:</strong>
                {{ backup.file_count }}
            </p>

            <p>
                <strong>Status Message:</strong>
                {{ backup.message }}
            </p>

        </div>

    </div>


    <footer>
        FR72 Anti-Ransomware | Local Monitoring Dashboard
        <br>
        Prototype for academic and educational purposes
    </footer>

</div>

</body>
</html>
"""


# ==========================================
# DASHBOARD ROUTE
# ==========================================

@app.route("/")
def dashboard():

    data = get_dashboard_data()
    backup = get_latest_backup_status()

    return render_template_string(
        DASHBOARD_HTML,
        data=data,
        backup=backup
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    print("\n======================================")
    print(" FR72 ANTI-RANSOMWARE DASHBOARD")
    print("======================================")
    print("Dashboard: http://127.0.0.1:5000")
    print("Press CTRL+C to stop the server.")
    print("======================================\n")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )