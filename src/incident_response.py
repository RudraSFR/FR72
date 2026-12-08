
def get_incident_guidance(latest_score, backup):
    """
    Generate defensive incident-response guidance
    from the latest recorded risk score and backup status.
    This is guidance only, not automatic threat detection.
    """

    if latest_score >= 70:
        status = "High Risk Activity"
        level = "high"

        actions = [
            "Pause the controlled test activity.",
            "Review the latest monitoring events and their recorded reasons.",
            "Avoid modifying or deleting the affected test files.",
            "Check whether a recent backup is available.",
        ]

        if backup.get("verified"):
            actions.append(
                "A backup passed SHA-256 verification. "
                "Review its contents before considering recovery."
            )
        elif backup.get("available"):
            actions.append(
                "A backup exists but has not passed verification. "
                "Do not rely on it for recovery yet."
            )
        else:
            actions.append(
                "No usable backup is currently confirmed. "
                "Do not attempt recovery from an unverified source."
            )

    elif latest_score >= 30:
        status = "Medium Risk Activity"
        level = "medium"

        actions = [
            "Review recent file operations in the event log.",
            "Check whether repeated modifications were expected.",
            "Observe the controlled test folder for further unusual activity.",
            "Check the latest backup verification status.",
        ]

    else:
        status = "Normal Activity"
        level = "low"

        actions = [
            "No elevated risk was recorded for the latest event.",
            "Continue monitoring the controlled test folder.",
            "Keep backups and their integrity verification up to date.",
        ]

    return {
        "status": status,
        "level": level,
        "actions": actions,
        "score": latest_score,
    }

