# FR72 Windows Desktop Alert

FR72 displays a Windows message dialog when monitored activity reaches
the high-risk threshold (70/100).

## Alert details
- Risk score
- Detection reason
- Latest backup availability
- SHA-256 verification status
- Reminder to review the dashboard before recovery

## Safety and behaviour
- Low and medium risk events do not trigger this popup.
- Alerts run in a background thread so monitoring can continue.
- A 60-second cooldown reduces repeated popup interruptions.
- The alert does not delete, quarantine, or restore files.
- The feature uses the Windows built-in MessageBox API.
- On non-Windows systems, the popup is skipped.

This is an educational prototype notification, not an operating-system
security enforcement mechanism.
