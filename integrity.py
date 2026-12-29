"""SHA-256 integrity check against a trusted reference hash."""
import hashlib
import hmac
import re


def calculate_hash(file_path):
    """Return the SHA-256 of a file path, or of bytes already in memory."""
    sha = hashlib.sha256()
    if isinstance(file_path, bytes):
        sha.update(file_path)
    else:
        with open(file_path, "rb") as handle:
            for block in iter(lambda: handle.read(65536), b""):
                sha.update(block)
    return sha.hexdigest()


def _result(status, message, file_hash=None, trusted_hash=None):
    return {"status": status, "verified": status == "VERIFIED", "file_hash": file_hash,
            "trusted_hash": trusted_hash, "message": message}


def verify_integrity(file_path, trusted_hash=None):
    """status is VERIFIED, MISMATCH, NOT_VERIFIED or ERROR."""
    try:
        actual = calculate_hash(file_path)
    except (OSError, TypeError) as error:
        return _result("ERROR", f"Could not read file: {error}")
    trusted = str(trusted_hash or "").strip().lower()
    if not trusted:
        return _result("NOT_VERIFIED", "No trusted hash given, so changes cannot be ruled out.", actual)
    if not re.fullmatch(r"[0-9a-f]{64}", trusted):
        return _result("ERROR", "Trusted hash must be 64 hexadecimal characters.", actual, trusted)
    if hmac.compare_digest(actual, trusted):
        return _result("VERIFIED", "File matches the trusted hash. This does not mean its content is safe.",
                       actual, trusted)
    return _result("MISMATCH", "File differs from the trusted version. Do not process it.", actual, trusted)
