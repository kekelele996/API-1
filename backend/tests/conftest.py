import copy
import hashlib
import os
import tempfile
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from src.seed import seed
from src.main import app


JWT_SECRET = "test-secret-key-for-evidence-chain"
JWT_ALGORITHM = "HS256"

ORIGINAL_SEED = copy.deepcopy(seed)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def reset_seed():
    for key in list(seed.keys()):
        seed[key] = copy.deepcopy(ORIGINAL_SEED[key])
    yield
    for key in list(seed.keys()):
        seed[key] = copy.deepcopy(ORIGINAL_SEED[key])


def _create_token(user_id: int, role: str, expires_in: int = 3600) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=expires_in),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


@pytest.fixture
def admin_token():
    return _create_token(user_id=1, role="admin")


@pytest.fixture
def user_token():
    return _create_token(user_id=2, role="user")


@pytest.fixture
def viewer_token():
    return _create_token(user_id=3, role="viewer")


@pytest.fixture
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def user_headers(user_token):
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def viewer_headers(viewer_token):
    return {"Authorization": f"Bearer {viewer_token}"}


@pytest.fixture
def no_auth_headers():
    return {}


@pytest.fixture
def expired_token():
    return _create_token(user_id=1, role="admin", expires_in=-3600)


@pytest.fixture
def tampered_token(admin_token):
    return admin_token[:-4] + "XXXX"


@pytest.fixture
def temp_evidence_file():
    fd, path = tempfile.mkstemp(suffix=".bin")
    content = b"evidence-content-for-sha256-verification-test"
    os.write(fd, content)
    os.close(fd)
    yield path, content
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture
def temp_storage_dir():
    d = tempfile.mkdtemp(prefix="evidence-test-")
    yield d
    for fname in os.listdir(d):
        fpath = os.path.join(d, fname)
        if os.path.isfile(fpath):
            os.unlink(fpath)
    os.rmdir(d)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()
