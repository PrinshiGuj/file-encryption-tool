import os
import secrets
import uuid

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from config import Config
from database import models
from encryption import DecryptionError, EncryptionError
from encryption.decrypt import decrypt_file
from encryption.encrypt import encrypt_file


def create_app(config_overrides=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    for folder in (app.config["UPLOAD_FOLDER"], app.config["ENCRYPTED_FOLDER"],
                   app.config["DECRYPTED_FOLDER"], os.path.dirname(app.config["DATABASE"])):
        os.makedirs(folder, exist_ok=True)
    models.init_db(app.config["DATABASE"])

    # ---------- helpers ----------
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.template_filter("filesize")
    def filesize(n):
        n = float(n or 0)
        for unit in ("B", "KB", "MB", "GB"):
            if n < 1024 or unit == "GB":
                return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
            n /= 1024

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' https://cdn.jsdelivr.net; "
            "style-src 'self' https://cdn.jsdelivr.net; "
            "font-src https://cdn.jsdelivr.net; "
            "img-src 'self' data:; frame-ancestors 'none'"
        )
        return resp

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("_csrf", "")
            if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
                abort(400, "Invalid or missing security token. Please reload the page.")

    def log(action, filename, status, message=""):
        models.log_activity(action, filename, status, message, request.remote_addr)

    def save_upload(file_storage):
        """Save an uploaded file under a random name. Returns (temp_path, safe_original_name)."""
        original = secure_filename(file_storage.filename or "")
        if not original:
            raise ValueError("Please select a file.")
        temp_path = os.path.join(app.config["UPLOAD_FOLDER"], uuid.uuid4().hex)
        file_storage.save(temp_path)
        return temp_path, original

    def check_password(password, confirm=None):
        if len(password) < app.config["MIN_PASSWORD_LENGTH"]:
            raise ValueError(f"Password must be at least {app.config['MIN_PASSWORD_LENGTH']} characters.")
        if confirm is not None and password != confirm:
            raise ValueError("Passwords do not match.")

    def remove_quietly(path):
        try:
            os.remove(path)
        except OSError:
            pass

    # ---------- dashboard + file management ----------
    @app.route("/")
    def index():
        return render_template(
            "index.html",
            stats=models.get_stats(),
            files=models.list_files(),
            recent=models.list_activity(limit=5),
        )

    @app.route("/download/<int:file_id>")
    def download(file_id):
        record = models.get_file(file_id)
        if not record:
            abort(404)
        folder = app.config["ENCRYPTED_FOLDER"] if record["kind"] == "encrypted" else app.config["DECRYPTED_FOLDER"]
        name = record["original_name"] + (".enc" if record["kind"] == "encrypted" else "")
        log("download", name, "success")
        return send_from_directory(folder, record["stored_name"], as_attachment=True, download_name=name)

    @app.route("/delete/<int:file_id>", methods=["POST"])
    def delete(file_id):
        record = models.get_file(file_id)
        if not record:
            abort(404)
        folder = app.config["ENCRYPTED_FOLDER"] if record["kind"] == "encrypted" else app.config["DECRYPTED_FOLDER"]
        remove_quietly(os.path.join(folder, record["stored_name"]))
        models.delete_file(file_id)
        log("delete", record["original_name"], "success")
        flash(f"'{record['original_name']}' deleted.", "success")
        return redirect(url_for("index"))

    # ---------- encrypt ----------
    @app.route("/encrypt", methods=["GET", "POST"])
    def encrypt():
        if request.method == "POST":
            temp_path, name = None, "unknown"
            try:
                upload = request.files.get("file")
                if not upload or not upload.filename:
                    raise ValueError("Please select a file.")
                name = secure_filename(upload.filename) or "unknown"
                password = request.form.get("password", "")
                check_password(password, request.form.get("confirm_password", ""))

                temp_path, name = save_upload(upload)
                stored = uuid.uuid4().hex + ".enc"
                size = encrypt_file(temp_path, os.path.join(app.config["ENCRYPTED_FOLDER"], stored), password, name)
                file_id = models.add_file(name, stored, "encrypted", size)
                log("encrypt", name, "success")
                flash(f"'{name}' encrypted successfully.", "success")
                return redirect(url_for("index", new=file_id))
            except (ValueError, EncryptionError) as e:
                log("encrypt", name, "failed", str(e))
                flash(str(e), "danger")
            finally:
                if temp_path:
                    remove_quietly(temp_path)
        return render_template("encrypt.html", min_len=app.config["MIN_PASSWORD_LENGTH"])

    # ---------- decrypt ----------
    @app.route("/decrypt", methods=["GET", "POST"])
    def decrypt():
        stored_files = models.list_files("encrypted")
        if request.method == "POST":
            if models.count_recent_failures("decrypt", request.remote_addr,
                                            app.config["LOCKOUT_MINUTES"]) >= app.config["MAX_FAILED_ATTEMPTS"]:
                log("blocked", "-", "failed", "Too many failed decrypt attempts")
                flash(f"Too many failed attempts. Try again in {app.config['LOCKOUT_MINUTES']} minutes.", "danger")
                return render_template("decrypt.html", stored_files=stored_files), 429
            temp_path, name = None, "unknown"
            try:
                password = request.form.get("password", "")
                if not password:
                    raise ValueError("Password is required.")

                upload = request.files.get("file")
                if upload and upload.filename:                      # option 1: upload a .enc file
                    temp_path, name = save_upload(upload)
                    src = temp_path
                else:                                               # option 2: pick a stored file
                    file_id = request.form.get("file_id", type=int)
                    record = models.get_file(file_id) if file_id else None
                    if not record or record["kind"] != "encrypted":
                        raise ValueError("Please choose a stored file or upload a .enc file.")
                    name = record["original_name"]
                    src = os.path.join(app.config["ENCRYPTED_FOLDER"], record["stored_name"])

                stored = uuid.uuid4().hex
                dst = os.path.join(app.config["DECRYPTED_FOLDER"], stored)
                try:
                    original_name, size = decrypt_file(src, dst, password)
                except DecryptionError:
                    remove_quietly(dst)
                    raise
                original_name = secure_filename(original_name) or "decrypted_file"
                file_id = models.add_file(original_name, stored, "decrypted", size)
                log("decrypt", original_name, "success")
                flash(f"'{original_name}' decrypted successfully. You can download it below.", "success")
                return redirect(url_for("index", new=file_id))
            except (ValueError, DecryptionError) as e:
                log("decrypt", name, "failed", str(e))
                flash(str(e), "danger")
            finally:
                if temp_path:
                    remove_quietly(temp_path)
        return render_template("decrypt.html", stored_files=stored_files)

    # ---------- history ----------
    @app.route("/history")
    def history():
        status = request.args.get("status") or None
        action = request.args.get("action") or None
        return render_template("history.html", rows=models.list_activity(status=status, action=action),
                               status=status, action=action)

    # ---------- error handling ----------
    @app.errorhandler(RequestEntityTooLarge)
    def too_large(e):
        flash("File is too large (maximum 50 MB).", "danger")
        return redirect(request.referrer or url_for("index"))

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, message=e.description), 400

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="The page or file you asked for was not found."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", code=500, message="Something went wrong on the server."), 500

    return app


if __name__ == "__main__":
    # Debug mode is OFF unless you run:  FLASK_DEBUG=1 python app.py
    create_app().run(debug=os.environ.get("FLASK_DEBUG") == "1")
