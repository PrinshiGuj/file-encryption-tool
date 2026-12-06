<div align="center">

# 🔐 File Encryption & Decryption Tool

**Encrypt and decrypt files with a password, right from your browser.**
Built with Flask, SQLite and AES-256-GCM.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-black?logo=flask)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)
![Encryption](https://img.shields.io/badge/Encryption-AES--256--GCM-green)
![Tests](https://img.shields.io/badge/tests-28%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-96%25-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

[Features](#-features) •
[Screenshots](#-screenshots) •
[Quick Start](#-quick-start) •
[How It Works](#-how-it-works) •
[Security](#-security) •
[Testing](#-testing)

</div>

---

## 📖 About

Protecting a file before sharing or storing it usually means using command-line tools that are hard for
beginners. This project provides a clean web interface on top of standard, well-reviewed cryptography.

Passwords and encryption keys are **never stored**. Only file metadata and an activity log are kept in the
database.

**In scope:** password-based file encryption/decryption, file management, activity history, dashboard.
**Out of scope:** user accounts, key recovery, files larger than 50 MB (see [Limitations](#-limitations)).

## ✨ Features

| Feature | Description |
|---|---|
| 📁 **File selection** | Upload a file (max 50 MB) or choose one that is already stored |
| 🔑 **Password management** | Minimum length check, confirm field, strength meter, secure random password generator, show/hide |
| 🔒 **Encryption** | AES-256-GCM with a key derived from your password (PBKDF2-SHA256, 600,000 iterations) |
| 🔓 **Decryption** | Wrong passwords and modified files are detected automatically |
| 🗂️ **File management** | List, download and delete encrypted and decrypted files |
| 📜 **Activity history** | Every action is logged with status, message, IP and time, with filters |
| 🛡️ **Error handling** | Clear messages and custom 400 / 404 / 413 / 429 / 500 pages |
| 📊 **Dashboard** | Totals for encrypted, decrypted and failed operations, plus recent activity |

## 🖼️ Screenshots

| Dashboard | Encrypt |
|:---:|:---:|
| ![Dashboard](screenshots/dashboard.png) | ![Encrypt](screenshots/encrypt.png) |

| Decrypt | History |
|:---:|:---:|
| ![Decrypt](screenshots/decrypt.png) | ![History](screenshots/history.png) |

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, Bootstrap 5, JavaScript |
| Backend | Python, Flask |
| Database | SQLite |
| Encryption | AES-256-GCM, PBKDF2-HMAC-SHA256 (`cryptography` library) |
| Testing and quality | pytest, pytest-cov, Ruff, GitHub Actions |

## 🚀 Quick Start

**Requirements:** Python 3.10 or newer.

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/file-encryption-tool.git
cd file-encryption-tool

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Linux / macOS

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

> For real use, set a fixed secret key first: `export SECRET_KEY=<long-random-string>`
> (Windows: `set SECRET_KEY=...`). Debug mode is off unless you set `FLASK_DEBUG=1`.

## 🧭 Usage

1. **Encrypt:** open *Encrypt*, select a file, enter and confirm a password, then click *Encrypt File*.
2. **Decrypt:** open *Decrypt*, choose a stored file (or upload a `.enc` file), enter the password and click
   *Decrypt File*.
3. **Manage:** use the Dashboard to download or delete files.
4. **Review:** open *History* to see every action and filter by status or type.

## ⚙️ How It Works

```
Password ──► PBKDF2-SHA256 (600k iterations + random salt) ──► 256-bit key
                                                                   │
File data ──► AES-256-GCM (random nonce) ◄─────────────────────────┘
                     │
                     ▼
        Encrypted file  =  header | ciphertext | authentication tag
```

### Encrypted file format

```
"FET1" (4 bytes) | salt (16) | nonce (12) | AES-GCM( name length (2) | file name | data ) + tag (16)
```

The header is authenticated as associated data, so changing it also makes decryption fail. The original file
name is stored inside the encrypted payload and restored on decryption.

### Project structure

```
file-encryption-tool/
├── app.py                  # Flask routes, CSRF, security headers, error handlers
├── config.py               # Settings
├── pyproject.toml          # Project metadata and tool configuration
├── requirements.txt
├── encryption/
│   ├── encrypt.py          # AES-256-GCM encryption
│   └── decrypt.py          # AES-256-GCM decryption
├── database/
│   └── models.py           # SQLite helpers (files, activity log)
├── templates/              # HTML pages
├── static/                 # CSS and JavaScript
├── tests/                  # Automated tests
├── screenshots/            # Images used in this README
├── uploads/  encrypted_files/  decrypted_files/  instance/
└── .github/workflows/ci.yml
```

## 🛡️ Security

| Threat | Protection |
|---|---|
| Weak key from a password | PBKDF2-SHA256, 600,000 iterations, unique random salt per file |
| Wrong password or modified data | AES-GCM authentication tag |
| Nonce or salt reuse | Fresh random values for every file |
| Password guessing | After 5 failed decrypts in 5 minutes from one IP, further tries return HTTP 429 |
| CSRF | Per-session token checked on every POST request |
| Path traversal and unsafe names | `secure_filename` and random file names on disk |
| XSS and clickjacking | Template auto-escaping, Content-Security-Policy, `X-Frame-Options: DENY`, `nosniff` |
| Leftover plaintext | Temporary uploads are deleted right after processing |
| Cookie theft | `HttpOnly` and `SameSite=Lax` cookies |

## ⚠️ Limitations

- **No user accounts.** Anyone who can open the site can see and download stored files. Run it locally, or add
  authentication before sharing it.
- A lost password means a lost file. There is no recovery.
- The whole file is read into memory, which is why uploads are limited to 50 MB.
- The rate limit is per IP address and can be bypassed behind a proxy. Use HTTPS and a production WSGI server
  (for example gunicorn) if you deploy it.
- Decrypted files stay on disk as plaintext until you delete them.

## 🧪 Testing

```bash
pip install -e ".[dev]"
pytest --cov=encryption --cov=database --cov=app --cov-report=term-missing
ruff check .
```

The 28 tests cover encrypt/decrypt round-trips (text and binary), wrong passwords, tampered and invalid files,
database functions, all routes, CSRF, lockout, unsafe file names, deletion from disk, security headers and the
upload size limit. GitHub Actions runs lint and tests on Python 3.10, 3.11 and 3.12 for every push.

## 🗺️ Roadmap

- [ ] User login and per-user file storage
- [ ] Chunked encryption for very large files
- [ ] Folder encryption (zip then encrypt)
- [ ] Secure deletion of original files
- [ ] Docker support

## 🤝 Contributing

Contributions are welcome.

1. Fork the repository
2. Create a branch: `git checkout -b feature/my-feature`
3. Make your changes and add tests
4. Run `pytest` and `ruff check .`
5. Commit, push and open a pull request

## 📄 License

Released under the [MIT License](LICENSE).

## 👤 Author

**Prins Gajera**
**MSC In Cyber Security & Digital Forensics** 

---

<div align="center">⭐ If you found this project useful, please give it a star.</div>
