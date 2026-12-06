import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Set SECRET_KEY as an environment variable in production
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    ENCRYPTED_FOLDER = os.path.join(BASE_DIR, "encrypted_files")
    DECRYPTED_FOLDER = os.path.join(BASE_DIR, "decrypted_files")
    DATABASE = os.path.join(BASE_DIR, "instance", "database.db")

    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB upload limit
    MIN_PASSWORD_LENGTH = 8

    # Brute-force protection: block decrypt attempts after too many failures
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_MINUTES = 5

    # Cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
