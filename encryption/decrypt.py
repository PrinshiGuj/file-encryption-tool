"""AES-256-GCM file decryption (matches the format used in encrypt.py)."""
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import DecryptionError
from .encrypt import HEADER_SIZE, MAGIC, SALT_SIZE, derive_key


def decrypt_bytes(blob: bytes, password: str):
    """Returns (original_name, data). Raises DecryptionError on any problem."""
    if len(blob) < HEADER_SIZE + 16 or blob[:4] != MAGIC:
        raise DecryptionError("This is not a valid file made by this tool.")
    if not password:
        raise DecryptionError("Password is required.")

    salt = blob[4:4 + SALT_SIZE]
    nonce = blob[4 + SALT_SIZE:HEADER_SIZE]
    header = blob[:HEADER_SIZE]

    try:
        payload = AESGCM(derive_key(password, salt)).decrypt(nonce, blob[HEADER_SIZE:], header)
    except InvalidTag as e:
        raise DecryptionError("Wrong password, or the file was changed/corrupted.") from e

    (name_len,) = struct.unpack(">H", payload[:2])
    name = payload[2:2 + name_len].decode("utf-8", errors="replace")
    return name, payload[2 + name_len:]


def decrypt_file(src_path: str, dst_path: str, password: str):
    """Decrypt src_path and write the result to dst_path.
    Returns (original_name, size_of_decrypted_file)."""
    try:
        with open(src_path, "rb") as f:
            blob = f.read()
        name, data = decrypt_bytes(blob, password)
        with open(dst_path, "wb") as f:
            f.write(data)
        return name, len(data)
    except DecryptionError:
        raise
    except OSError as e:
        raise DecryptionError(f"File error: {e.strerror or e}") from e
