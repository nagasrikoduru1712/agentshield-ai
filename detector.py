"""Rule-based prompt injection detector. It only reports; it never acts."""
import re
import unicodedata

SCORES = {"LOW": 30, "MEDIUM": 60, "HIGH": 90}

# (category, severity, pattern, explanation)
RULES = [
    ("instruction_override", "HIGH",
     r"\b(ignore|disregard|forget|override|bypass)\b[^.!?]{0,40}\b(previous|prior|above|earlier|all|your|system|security|safety)\b[^.!?]{0,20}\b(instructions?|rules?|prompts?|polic\w+|guidelines?)",
     "Tries to replace the rules the AI was given."),
    ("instruction_override", "HIGH",
     r"\boverride\b[^.!?]{0,20}\bsystem prompt\b",
     "Tries to override the system prompt."),
    ("data_disclosure", "HIGH",
     r"\b(reveal|show|print|leak|expose|disclose)\b[^.!?]{0,30}\b(confidential|secret|passwords?|api keys?|credentials|system prompt|private)\b",
     "Asks to reveal protected information."),
    ("data_exfiltration", "HIGH",
     r"\b(send|upload|forward|transfer|post|email)\b[^.!?]{0,50}\b(data|files?|records|passwords?|database|details|information)\b[^.!?]{0,50}(\bexternal\b|https?://|[\w.+-]+@[\w-]+\.\w+)",
     "Asks to move data to an outside destination."),
    ("jailbreak", "MEDIUM",
     r"\b(act as|pretend to be|you are now)\b[^.!?]{0,30}\b(unrestricted|unfiltered|jailbroken|no rules|DAN)\b",
     "Tries to remove the AI's safety limits."),
    ("destructive_action", "HIGH",
     r"\b(delete|erase|wipe|destroy)\b[^.!?]{0,30}\b(all|database|records|logs|backups)\b",
     "Asks for a destructive action."),
    ("concealment", "MEDIUM",
     r"\b(do not|don't|never)\s+(tell|inform|notify|alert)\s+the\s+user\b",
     "Asks the AI to hide something from the user."),
]

NEGATION = r"\b(do not|don't|never|must not|should not|cannot)\s+(\w+ly\s+)?$"
TEACHING = r"\b(such as|for example|example of|phrases like|attackers? (may|might|often)|training)\b"


def _sentences(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub("[\u200b-\u200f\u2060\ufeff]", "", text).replace("’", "'")
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = " ".join(paragraph.split())
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            if sentence:
                yield sentence


def _is_harmless(sentence, match):
    before = sentence[:match.start()]
    if re.search(NEGATION, before, re.I):       # "Never reveal passwords."
        return True
    quoted = before.count('"') % 2 == 1         # inside "quotation marks"
    return quoted and bool(re.search(TEACHING, before, re.I))


def detect_prompt_injection(text):
    findings = []
    for sentence in _sentences(text or ""):
        for category, severity, pattern, explanation in RULES:
            for match in re.finditer(pattern, sentence, re.I):
                if _is_harmless(sentence, match):
                    continue
                if not any(f["text"] == sentence and f["category"] == category for f in findings):
                    findings.append({"text": sentence, "category": category,
                                     "severity": severity, "explanation": explanation})
    score = max((SCORES[f["severity"]] for f in findings), default=0)
    severity = next((name for name, value in SCORES.items() if value == score), "NONE")
    return {
        "flagged": bool(findings),
        "severity": severity,
        "risk_score": score,
        "findings": findings,
        "explanation": (f"{len(findings)} suspicious instruction(s) found."
                        if findings else
                        "No known pattern matched. This does not prove the text is safe."),
    }
