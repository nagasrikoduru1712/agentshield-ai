
from datetime import datetime


def generate_report(risk_result, detection_result, integrity_result, permission_results, events):

    report = []

    report.append("AGENTSHIELD AI - SECURITY ASSESSMENT REPORT")
    report.append("=" * 50)
    report.append(f"Generated: {datetime.now()}")
    report.append("")

    report.append("1. OVERALL RISK ASSESSMENT")
    report.append(f"Risk Level: {risk_result.get('level', 'Unknown')}")
    report.append(f"Risk Score: {risk_result.get('score', 0)}")
    report.append("Reasons:")

    for reason in risk_result.get("reasons", []):
        report.append(f"- {reason}")

    report.append("")
    report.append("2. PROMPT INJECTION DETECTION")
    report.append(f"Flagged: {detection_result.get('flagged', False)}")
    report.append(f"Explanation: {detection_result.get('explanation', 'Not available')}")

    report.append("")
    report.append("3. FILE INTEGRITY")
    report.append(f"Status: {integrity_result.get('status', 'not_checked')}")

    report.append("")
    report.append("4. PERMISSION ASSESSMENT")

    for result in permission_results:
        report.append(f"Action: {result.get('action', 'Unknown')}")
        report.append(f"Decision: {result.get('decision', 'Unknown')}")
        report.append(f"Reason: {result.get('reason', 'Not available')}")
        report.append("")

    report.append("5. SECURITY EVENT HISTORY")

    for event in events:
        report.append(str(event))

    report.append("")
    report.append("End of Report")

    return "\n".join(report)


def save_report(report_text):
    filename = "AgentShield_Security_Report.txt"

    with open(filename, "w", encoding="utf-8") as file:
        file.write(report_text)

    return filename
