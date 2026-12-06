
import pytest

from encryption import EncryptionError
from encryption.encrypt import HEADER_SIZE, encrypt_bytes, encrypt_file


def test_encrypted_data_differs_from_original():
    data = b"secret data"
    assert data not in encrypt_bytes(data, "password123", "a.txt")


def test_same_input_gives_different_output():
    # random salt + nonce every time
    assert encrypt_bytes(b"x", "password123", "a.txt") != encrypt_bytes(b"x", "password123", "a.txt")


def test_header_present():
    blob = encrypt_bytes(b"x", "password123", "a.txt")
    assert blob[:4] == b"FET1" and len(blob) > HEADER_SIZE


def test_empty_password_rejected():
    with pytest.raises(EncryptionError):
        encrypt_bytes(b"x", "", "a.txt")


def test_encrypt_file_missing_source(tmp_path):
    with pytest.raises(EncryptionError):
        encrypt_file(str(tmp_path / "nope.txt"), str(tmp_path / "out.enc"), "password123", "nope.txt")
