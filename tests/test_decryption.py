import os

import pytest

from encryption import DecryptionError
from encryption.decrypt import decrypt_bytes, decrypt_file
from encryption.encrypt import encrypt_bytes, encrypt_file


def test_round_trip():
    blob = encrypt_bytes(b"hello world", "password123", "note.txt")
    name, data = decrypt_bytes(blob, "password123")
    assert name == "note.txt" and data == b"hello world"


def test_wrong_password():
    blob = encrypt_bytes(b"hello", "password123", "a.txt")
    with pytest.raises(DecryptionError):
        decrypt_bytes(blob, "wrongpassword")


def test_tampered_file_detected():
    blob = bytearray(encrypt_bytes(b"hello", "password123", "a.txt"))
    blob[-1] ^= 1
    with pytest.raises(DecryptionError):
        decrypt_bytes(bytes(blob), "password123")


def test_invalid_file():
    with pytest.raises(DecryptionError):
        decrypt_bytes(b"this is not an encrypted file at all", "password123")


def test_file_round_trip_binary(tmp_path):
    src, enc, out = tmp_path / "a.bin", tmp_path / "a.enc", tmp_path / "a.out"
    original = os.urandom(5000)
    src.write_bytes(original)
    encrypt_file(str(src), str(enc), "password123", "a.bin")
    name, size = decrypt_file(str(enc), str(out), "password123")
    assert name == "a.bin" and size == 5000 and out.read_bytes() == original
