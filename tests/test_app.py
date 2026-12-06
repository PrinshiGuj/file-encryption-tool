import io
import os


def encrypt(client, token, name="note.txt", content=b"top secret", pw="Passw0rd!", confirm=None):
    return client.post("/encrypt", data={
        "_csrf": token("/encrypt"), "file": (io.BytesIO(content), name),
        "password": pw, "confirm_password": pw if confirm is None else confirm,
    }, follow_redirects=True)


def decrypt(client, token, pw, file_id="1", upload=None):
    data = {"_csrf": token("/decrypt"), "password": pw}
    if upload:
        data["file"] = upload
    else:
        data["file_id"] = file_id
    return client.post("/decrypt", data=data, follow_redirects=True)


def test_pages_load(client):
    for path in ("/", "/encrypt", "/decrypt", "/history"):
        assert client.get(path).status_code == 200


def test_encrypt_stores_ciphertext_not_plaintext(client, token, app):
    r = encrypt(client, token)
    assert "encrypted successfully" in r.get_data(as_text=True)
    files = os.listdir(app.config["ENCRYPTED_FOLDER"])
    assert len(files) == 1
    blob = open(os.path.join(app.config["ENCRYPTED_FOLDER"], files[0]), "rb").read()
    assert b"top secret" not in blob
    assert os.listdir(app.config["UPLOAD_FOLDER"]) == []        # temp upload removed


def test_full_round_trip_and_download(client, token):
    encrypt(client, token)
    r = decrypt(client, token, "Passw0rd!")
    assert "decrypted successfully" in r.get_data(as_text=True)
    assert client.get("/download/2").data == b"top secret"


def test_decrypt_by_uploading_enc_file(client, token):
    encrypt(client, token)
    enc_bytes = client.get("/download/1").data
    r = decrypt(client, token, "Passw0rd!", upload=(io.BytesIO(enc_bytes), "note.txt.enc"))
    assert "decrypted successfully" in r.get_data(as_text=True)


def test_wrong_password_is_logged(client, token):
    encrypt(client, token)
    r = decrypt(client, token, "wrong-password")
    assert "Wrong password" in r.get_data(as_text=True)
    assert "failed" in client.get("/history?status=failed").get_data(as_text=True)


def test_lockout_after_too_many_failures(client, token):
    encrypt(client, token)
    for _ in range(3):
        decrypt(client, token, "wrong-password")
    r = client.post("/decrypt", data={"_csrf": token("/decrypt"), "file_id": "1", "password": "Passw0rd!"})
    assert r.status_code == 429
    assert "Too many failed attempts" in r.get_data(as_text=True)


def test_password_validation(client, token):
    assert "at least 8" in encrypt(client, token, pw="123").get_data(as_text=True)
    assert "do not match" in encrypt(client, token, confirm="Different1!").get_data(as_text=True)


def test_no_file_selected(client, token):
    r = client.post("/encrypt", data={"_csrf": token(), "password": "Passw0rd!",
                                      "confirm_password": "Passw0rd!"}, follow_redirects=True)
    assert "select a file" in r.get_data(as_text=True)


def test_csrf_required(client):
    assert client.post("/encrypt", data={}).status_code == 400


def test_malicious_filename_is_sanitised(client, token):
    encrypt(client, token, name="../../evil.txt")
    html = client.get("/").get_data(as_text=True)
    assert "evil.txt" in html and "../" not in html


def test_delete_removes_file_from_disk(client, token, app):
    encrypt(client, token)
    client.post("/delete/1", data={"_csrf": token("/")})
    assert os.listdir(app.config["ENCRYPTED_FOLDER"]) == []
    assert client.get("/download/1").status_code == 404


def test_404_page(client):
    assert client.get("/nope").status_code == 404


def test_security_headers(client):
    h = client.get("/").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in h["Content-Security-Policy"]


def test_file_too_large(app, client, token):
    app.config["MAX_CONTENT_LENGTH"] = 100
    t = token()
    r = client.post("/encrypt", data={"_csrf": t, "file": (io.BytesIO(b"x" * 5000), "big.txt"),
                                      "password": "Passw0rd!", "confirm_password": "Passw0rd!"},
                    follow_redirects=True)
    assert "too large" in r.get_data(as_text=True)
