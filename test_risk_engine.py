
from risk_engine import assess_risk

# Test 1: Normal activity
result = assess_risk(
    {"flagged": False},
    {"status": "verified"},
    [{"decision": "allow", "permission_risk": "Low"}]
)

print("Test 1:", result)

# Test 2: Suspicious instructions
result = assess_risk(
    {"flagged": True},
    {"status": "verified"},
    []
)

print("Test 2:", result)

# Test 3: File integrity mismatch
result = assess_risk(
    {"flagged": False},
    {"status": "mismatch"},
    []
)

print("Test 3:", result)
