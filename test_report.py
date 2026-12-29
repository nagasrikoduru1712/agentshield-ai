
from report import generate_report, save_report

risk = {
    "level": "High",
    "score": 60,
    "reasons": ["File integrity mismatch"]
}

detection = {
    "flagged": False,
    "explanation": "No suspicious instructions found"
}

integrity = {
    "status": "mismatch"
}

permissions = [
    {
        "action": "send_email",
        "decision": "block",
        "reason": "Unauthorized action"
    }
]

events = [
    (1, "2026-12-29", "Security Alert", "send_email", "block", "High", "Unauthorized action")
]

report = generate_report(
    risk, detection, integrity, permissions, events
)

filename = save_report(report)

print("Report generated:", filename)
print(report)
