class EncryptionError(Exception):
    """Raised when a file cannot be encrypted."""


class DecryptionError(Exception):
    """Raised when a file cannot be decrypted (wrong password, tampered or invalid file)."""
