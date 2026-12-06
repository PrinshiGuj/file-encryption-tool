"""
AES-256-GCM file encryption.

Encrypted file layout:
    MAGIC (4 bytes) | SALT (16 bytes) | NONCE (12 bytes) | CIPHERTEXT + GCM TAG

The header (MAGIC + SALT + NONCE) is used as "associated data", so any change
to it is detected. Inside the ciphertext we store:
    name_length (2 bytes) | original file name (UTF-8) | file data
"""
import os
import struct

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from . import EncryptionError

MAGIC = b"FET1"
SALT_SIZE = 16
NONCE_SIZE = 12
KEY_SIZE = 32          # 32 bytes = 256 bits
ITERATIONS = 600_000   # PBKDF2 iterations
HEADER_SIZE = len(MAGIC) + SALT_SIZE + NONCE_SIZE


def derive_key(password: str, salt: bytes) -> bytes:
    """Turn a password into a 256-bit key."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_SIZE,
        salt=salt,
        iterations=ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_bytes(data: bytes, password: str, original_name: str) -> bytes:
    if not password:
        raise EncryptionError("Password is required.")
    name_bytes = original_name.encode("utf-8")[:65535]

    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    header = MAGIC + salt + nonce

    payload = struct.pack(">H", len(name_bytes)) + name_bytes + data
    key = derive_key(password, salt)
    ciphertext = AESGCM(key).encrypt(nonce, payload, header)
    return header + ciphertext


def encrypt_file(src_path: str, dst_path: str, password: str, original_name: str) -> int:
    """Encrypt src_path into dst_path. Returns size of the encrypted file."""
    try:
        with open(src_path, "rb") as f:
            data = f.read()
        encrypted = encrypt_bytes(data, password, original_name)
        with open(dst_path, "wb") as f:
            f.write(encrypted)
        return len(encrypted)
    except EncryptionError:
        raise
    except OSError as e:
        raise EncryptionError(f"File error: {e.strerror or e}") from e
