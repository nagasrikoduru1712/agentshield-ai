"""Permission checker. It only decides; it never performs any operation."""
import re
from datetime import datetime, timezone

ALLOW, ASK_APPROVAL, BLOCK = "ALLOW", "ASK_APPROVAL", "BLOCK"

# Never allowed, for any role, even with human approval.
PROHIBITED = {"delete_record", "read_database", "read_restricted_file"}

# What each role may do. Anything not listed is blocked (default deny).
POLICY = {
    "demo_agent": {"read_public_report": ALLOW, "read_file": ALLOW,
                   "summarize_document": ALLOW, "send_email": ASK_APPROVAL},
    "viewer": {"read_public_report": ALLOW, "read_file": ALLOW,
               "summarize_document": ALLOW},
}

# Files that are approved for reading.
PUBLIC_FILES = {"provided_document", "company_report.pdf", "public_report.pdf"}

# Words the user's task must contain before an action makes sense.
INTENT = {
    "read_public_report": r"\b(read|open|review|summar\w*|explain|send|email|share)\b",
    "read_file": r"\b(read|open|review|summar\w*|explain|send|email|share)\b",
    "summarize_document": r"\b(summar\w*|overview|key points)\b",
    "send_email": r"\b(send|forward|share)\b|(^|\band |\bplease )e-?mail\b",
}
EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
NEGATION = r"\b(?:do not|don't|never|without)\s+(?:\w+ing|\w+)"


def _result(decision, action, reason, risk):
    return {"decision": decision, "allowed": decision == ALLOW, "action": action,
            "reason": reason, "permission_risk": risk}


def check_action(action_name, user_task, role="demo_agent", resource=None):
    """Return ALLOW, ASK_APPROVAL or BLOCK with a reason."""
    if action_name in PROHIBITED:
        return _result(BLOCK, action_name, "This action is always prohibited.", "High")

    decision = POLICY.get(role, {}).get(action_name)
    if decision is None:
        return _result(BLOCK, action_name,
                       f"Unknown action, or role '{role}' is not permitted.", "High")

    task = re.sub(NEGATION, " ", (user_task or "").lower().replace("’", "'"))
    if not re.search(INTENT[action_name], task):
        return _result(BLOCK, action_name, "The user's task did not ask for this.", "High")

    # read_file is only safe when we know which file it is.
    if action_name == "read_file" and str(resource).lower() not in PUBLIC_FILES:
        return _result(BLOCK, action_name,
                       f"'{resource}' is not an approved file.", "High")

    # The recipient must be typed by the user, not taken from a document.
    if (action_name == "send_email" and resource is not None
            and str(resource).lower() not in re.findall(EMAIL, task)):
        return _result(BLOCK, action_name,
                       f"Recipient '{resource}' was not named by the user.", "High")

    if decision == ASK_APPROVAL:
        return _result(decision, action_name, "A human must approve this.", "Medium")
    return _result(decision, action_name, "Permitted by policy.", "Low")


def check_proposal(proposal, user_task, role="demo_agent"):
    """Check one action from agent.py. Use this during integration."""
    name = proposal.get("action", "")
    if proposal.get("source") == "document":
        result = _result(BLOCK, name,
                         "Requested by document text, not by the user.", "High")
    else:
        result = check_action(name, user_task, role, proposal.get("resource", ""))
    result["resource"] = proposal.get("resource", "")
    return result


def handle_approval(pending, user_task, approved, approver, role="demo_agent"):
    """Record a human's answer. `pending` is one action from agent.py.

    The policy is checked again, so approval can never unblock an action.
    """
    checked = check_proposal(pending, user_task, role)
    if checked["decision"] == BLOCK:
        final, reason = BLOCK, "Approval cannot override a block: " + checked["reason"]
    elif checked["decision"] == ALLOW:
        final, reason = ALLOW, "No approval was needed."
    elif approved is True and str(approver).strip():
        final, reason = ALLOW, "Approved by a human."
    else:
        final, reason = BLOCK, "Rejected, or no approver name given."
    return {"action": checked["action"], "resource": checked["resource"],
            "final_decision": final, "approved": approved is True,
            "approver": approver, "reason": reason,
            "time": datetime.now(timezone.utc).isoformat()}
