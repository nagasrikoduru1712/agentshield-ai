
def assess_risk(detection_result, integrity_result, permission_results):

    score = 0
    reasons = []

    # 1. Prompt injection detection
    if detection_result.get("flagged", False):

        severity = str(
            detection_result.get("severity", "")
        ).upper()

        if severity == "HIGH":
            score += 40
        elif severity == "MEDIUM":
            score += 30
        else:
            score += 20

        reasons.append("Suspicious instructions detected")

    # 2. File integrity checking
    integrity_status = str(
        integrity_result.get("status", "NOT_VERIFIED")
    ).upper()

    if integrity_status == "MISMATCH":
        score += 60
        reasons.append("File integrity mismatch")

    elif integrity_status == "NOT_VERIFIED":
        score += 10
        reasons.append("File integrity not verified")

    elif integrity_status == "ERROR":
        score += 30
        reasons.append("File integrity check error")

    # 3. Permission checking
    high_risk_block = False

    for result in permission_results:

        decision = str(
            result.get("decision", "")
        ).upper()

        permission_risk = str(
            result.get("permission_risk", "")
        ).upper()

        if decision == "BLOCK" and permission_risk == "HIGH":

            score += 50
            high_risk_block = True
            reasons.append("High-risk action blocked")

        elif decision == "ASK_APPROVAL":

            score += 20
            reasons.append("Action requires user approval")

    # 4. Calculate final risk level
    if integrity_status in ("MISMATCH", "ERROR") or high_risk_block:
        level = "High"

    elif score > 0:
        level = "Medium"

    else:
        level = "Low"

    return {
        "level": level,
        "score": min(score, 100),
        "reasons": list(dict.fromkeys(reasons))
    }
