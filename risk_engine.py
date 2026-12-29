
def assess_risk(detection_result, integrity_result, permission_results):
    score = 0
    reasons = []

    # Check prompt injection detection
    if detection_result.get("flagged", False):
        score += 40
        reasons.append("Suspicious instructions detected")

    # Check file integrity
    integrity_status = integrity_result.get("status", "not_checked")

    if integrity_status == "mismatch":
        score += 60
        reasons.append("File integrity mismatch")

    # Check permission results
    for result in permission_results:
        decision = result.get("decision", "").lower()
        permission_risk = result.get("permission_risk", "").lower()

        if decision == "block" and permission_risk == "high":
            score += 50
            reasons.append("High-risk action blocked")

        elif decision == "ask approval":
            score += 20
            reasons.append("Action requires user approval")

    # Determine overall risk
    if integrity_status == "mismatch" or any(
        result.get("decision", "").lower() == "block"
        and result.get("permission_risk", "").lower() == "high"
        for result in permission_results
    ):
        level = "High"
    elif score > 0:
        level = "Medium"
    else:
        level = "Low"

    return {
        "level": level,
        "score": min(score, 100),
        "reasons": reasons
    }
