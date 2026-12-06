# File Encryption & Decryption Tool

A web app to encrypt and decrypt files with a password, built with **Flask, SQLite, Bootstrap 5** and
**AES-256-GCM**. Passwords and keys are never stored - only file metadata and an activity log.

## Problem and scope
People often need to protect a file before sharing or storing it, but command-line tools are hard for beginners.
This project gives a simple browser interface on top of standard, well-reviewed cryptography.

**In scope:** password-based file encryption/decryption, file management, activity history, dashboard.
**Out of scope:** user accounts, multi-user isolation, key recovery, files above 50 MB, HTTPS termination
(see *Limitations*).

## Features
| Requirement | Implementation |
|---|---|
| File selection | Upload form (max 50 MB) or choose a stored file |
| Password management | Min length, confirm field, strength meter, secure random generator, show/hide |
| Encryption | AES-256-GCM, key = PBKDF2-HMAC-SHA256 (600,000 iterations) from password + random 16-byte salt, random 12-byte nonce |
| Decryption | GCM tag authenticates data; wrong password or any modification is detected |
| File management | Dashboard table with download and delete (removes file from disk and database) |
| Activity history | Encrypt / decrypt / download / delete / blocked, with status, message, IP and time; filterable |
| Error handling | Custom exceptions, flash messages, 400/404/413/429/500 pages |
| Dashboard | Counts of encrypted, decrypted, total and failed activities + recent activity |

## Architecture
```
Browser (Bootstrap, JS)
        |
   app.py  (Flask routes, CSRF, security headers, rate limit, error handlers)
     |            |
encryption/    database/
 encrypt.py     models.py  -> SQLite (instance/database.db)
 decrypt.py
     |
 uploads/ -> encrypted_files/ , decrypted_files/   (random file names on disk)
```
- `encryption/` has no Flask code, so it can be tested and reused alone.
- `app.py` uses an application factory (`create_app`), which lets tests use a temporary database and folders.
- Files are stored on disk under random UUID names; the real name lives only in the database and inside the
  encrypted payload.

### Encrypted file format
```
"FET1" (4) | SALT (16) | NONCE (12) | AES-GCM( name_len(2) | name | data ) + 16-byte tag
```
The header is passed as GCM *associated data*, so changing it also fails authentication.

## Setup
```bash
python -m venv venv
venv\Scripts\activate            # Linux/Mac: source venv/bin/activate
pip install -e ".[dev]"          # or: pip install -r requirements.txt
python app.py                    # http://127.0.0.1:5000
```
Production-like run: set `SECRET_KEY` first (`export SECRET_KEY=<long random string>`). Debug mode is **off**
unless you set `FLASK_DEBUG=1`.

## Testing and quality
```bash
pytest --cov=encryption --cov=database --cov=app --cov-report=term-missing
ruff check .
```
28 tests cover: encrypt/decrypt round-trips (text and binary), wrong password, tampered and invalid files,
database functions, every route, CSRF, lockout, path-traversal file names, delete from disk, security headers
and the upload size limit (about 96% line coverage). GitHub Actions (`.github/workflows/ci.yml`) runs lint and
tests on Python 3.10, 3.11 and 3.12 for every push.

## Security
| Threat | Protection |
|---|---|
| Weak key from a password | PBKDF2-SHA256, 600k iterations, unique random salt per file |
| Data modified or wrong password | AES-GCM authentication tag |
| Nonce / salt reuse | Fresh `os.urandom` values for every file |
| Password guessing on the web form | After 5 failed decrypts in 5 minutes from one IP, further tries get HTTP 429 |
| CSRF | Per-session token checked on every POST |
| Path traversal / odd file names | `secure_filename` + random on-disk names |
| XSS / clickjacking | Jinja auto-escaping, Content-Security-Policy, `X-Frame-Options: DENY`, `nosniff` |
| Plaintext left behind | Temporary uploads are deleted right after processing |
| Cookie theft | `HttpOnly`, `SameSite=Lax` |

### Limitations (honest list)
- **No user accounts:** anyone who can open the site can see and download the stored files. Run it locally or
  put authentication in front of it before sharing it.
- Lost password = lost file. There is no recovery.
- Whole file is read into memory (hence the 50 MB limit); very large files would need chunked encryption.
- The rate limit is per IP, which is easy to bypass behind a proxy; use HTTPS and a real WSGI server
  (e.g. gunicorn) for deployment.
- Stored decrypted files are plaintext on disk until deleted.

## Screenshots
Add your screenshots in a `screenshots/` folder and link them here:

| Dashboard | Encrypt | Decrypt | History |
|---|---|---|---|
| `<img width="1331" height="598" alt="dashbord " src="https://github.com/user-attachments/assets/89577f71-fe60-48f5-af52-69ef26c9bd2b" />
` | `<img width="1228" height="585" alt="encryption" src="https://github.com/user-attachments/assets/032961aa-50ee-4fe7-9a5f-3617941832f7" />
` | `<img width="1250" height="591" alt="decryption" src="https://github.com/user-attachments/assets/3e4a1eb6-2daa-432b-a24c-538af377fac5" />
` | `<img width="1216" height="601" alt="history" src="https://github.com/user-attachments/assets/e029d394-5898-4d7b-9302-d2ab0929aa77" />
` |

## Project structure
```
app.py  config.py  pyproject.toml  requirements.txt
encryption/ (encrypt.py, decrypt.py)   database/models.py
templates/  static/{css,js}/           tests/
uploads/  encrypted_files/  decrypted_files/  instance/
```

## Author
Prins Gajera - Cyber Security & Digital Forensics 
Silver Oak University

## License
MIT
#   f i l e - e n c r y p t i o n - t o o l 
 
 
