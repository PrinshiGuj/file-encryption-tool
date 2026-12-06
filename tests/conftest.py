import re

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "ENCRYPTED_FOLDER": str(tmp_path / "enc"),
        "DECRYPTED_FOLDER": str(tmp_path / "dec"),
        "DATABASE": str(tmp_path / "test.db"),
        "MAX_FAILED_ATTEMPTS": 3,
    })


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def token(client):
    """Return a function that fetches a valid CSRF token from a page."""
    def _get(path="/encrypt"):
        html = client.get(path).get_data(as_text=True)
        return re.search(r'name="_csrf" value="(.+?)"', html).group(1)
    return _get
