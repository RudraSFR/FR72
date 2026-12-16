from typing import Any, Dict, List, Optional

INCIDENT_GUIDANCE_TITLE = "Incident Response Guidance"

BEFORE_CHECKLIST: List[Dict[str, str]] = [
    {
        "step": "Keep FR72 real-time monitoring ON (tray icon green)",
        "fr72_action": "Continuously watches target folder for rapid bursts of creates, edits, or renames.",
    },
    {
        "step": "Enable Controlled Folder Access in Windows Security",
        "fr72_action": "Complements FR72 user-level alerts with built-in Windows folder protection.",
    },
    {
        "step": "Follow the 3-2-1 backup rule (3 copies, 2 media, 1 offline)",
        "fr72_action": "Maintains local versioned backups with SHA-256 checksums before encryption spreads.",
    },
    {
        "step": "Keep FR72 Auto-Backup enabled on WARNING and CRITICAL alerts",
        "fr72_action": "Automatically snapshots target files into timestamped backup folders when triggered.",
    },
    {
        "step": "Do not open unexpected email attachments or cracked installers",
        "fr72_action": "Reduces initial ransomware dropper execution while keeping event logs clean.",
    },
]

DURING_CHECKLIST: List[Dict[str, str]] = [
    {
        "step": "Let FR72 finish its burst auto-backup snapshot",
        "fr72_action": "Captures untouched file copies and computes SHA-256 hashes immediately on alert.",
    },
    {
        "step": "Disconnect network immediately (turn off Wi-Fi / unplug Ethernet)",
        "fr72_action": "Logs incident telemetry locally with zero external/cloud dependency.",
    },
    {
        "step": "Do NOT restart or force-power-off mid-encryption unless needed for containment",
        "fr72_action": "Preserves SQLite event trail and backup metadata for post-incident review.",
    },
    {
        "step": "Never pay the ransom demand",
        "fr72_action": "Enables recovery from local verified backups instead of paying attackers.",
    },
    {
        "step": "Inspect affected files and timestamps in Recent Alerts / Alerts",
        "fr72_action": "Shows exact file paths, action types, severity levels, and burst details.",
    },
]

AFTER_CHECKLIST: List[Dict[str, str]] = [
    {
        "step": "Restore affected files from the Recovery page (single or Restore All)",
        "fr72_action": "Copies verified backup files back to original paths and records restore events.",
    },
    {
        "step": "Run Verify Integrity and confirm ✅ Verified SHA-256 match",
        "fr72_action": "Recomputes SHA-256 hashes to prove restored bytes match original backups.",
    },
    {
        "step": "Rotate passwords from a known clean device",
        "fr72_action": "Keeps local recovery workflow separate from credential reset steps.",
    },
    {
        "step": "Install Windows updates and run a full antivirus scan",
        "fr72_action": "Helps clear any leftover test/suspicious files before resuming normal work.",
    },
    {
        "step": "Report real incidents on cybercrime.gov.in if applicable",
        "fr72_action": "Exports timestamped CSV logs and incident records for documentation.",
    },
    {
        "step": "Clear resolved logs if needed and keep monitoring active",
        "fr72_action": "Supports log cleanup while continuing real-time watch for follow-up bursts.",
    },
]


def get_incident_guidance(
    risk_score: Optional[int] = None,
    backup_status: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    base: Dict[str, Any] = {
        "title": INCIDENT_GUIDANCE_TITLE,
        "before": BEFORE_CHECKLIST,
        "during": DURING_CHECKLIST,
        "after": AFTER_CHECKLIST,
    }
    if risk_score is None:
        return base

    b_stat = backup_status or {}
    available = bool(b_stat.get("available", False))
    verified = bool(b_stat.get("verified", False))

    if risk_score >= 70:
        level = "high"
        if available and verified:
            headline = "High risk detected — verified backup available for safe recovery"
            actions = [
                "Isolate infected machine and disconnect network immediately",
                "Proceed with restore after SHA-256 verification succeeds",
                AFTER_CHECKLIST[0]["step"],
            ]
        else:
            headline = "High risk detected — isolate system immediately and check backup integrity"
            actions = [
                "Isolate infected machine and disconnect network immediately",
                "Backup has not passed verification — inspect hash mismatch before restoring",
                AFTER_CHECKLIST[3]["step"],
            ]
    elif risk_score >= 40:
        level = "medium"
        headline = "Moderate activity burst detected — verify backups and inspect recent events"
        actions = [DURING_CHECKLIST[0]["step"], DURING_CHECKLIST[4]["step"], AFTER_CHECKLIST[1]["step"]]
    else:
        level = "low"
        headline = "Low risk activity — routine monitoring active"
        actions = [BEFORE_CHECKLIST[0]["step"], BEFORE_CHECKLIST[3]["step"]]

    return {
        **base,
        "level": level,
        "headline": headline,
        "actions": actions,
        "steps": actions,
        "backup_verified": verified,
    }
