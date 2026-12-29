import hashlib

from integrity import calculate_hash, verify_integrity


def test_hash(tmp_path):
    path = tmp_path / "a.txt"
    path.write_bytes(b"hello")
    assert calculate_hash(path) == hashlib.sha256(b"hello").hexdigest()


def test_match_mismatch_missing(tmp_path):
    path = tmp_path / "a.txt"
    path.write_bytes(b"hello")
    trusted = calculate_hash(path)
    assert verify_integrity(path, trusted)["status"] == "VERIFIED"
    assert verify_integrity(path)["status"] == "NOT_VERIFIED"
    assert verify_integrity(path, "abc")["status"] == "ERROR"
    path.write_bytes(b"hello changed")
    assert verify_integrity(path, trusted)["status"] == "MISMATCH"
