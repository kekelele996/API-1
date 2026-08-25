"""pytest 公共 fixtures：内存级测试，无需 MySQL / Docker / 外部服务。"""
import copy
import hashlib
import os
import sys
import time

import pytest
from fastapi.testclient import TestClient
from jose import jwt

# 将 backend/ 加入 import 路径，使 `import src...` 生效
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import src.seed as seed_module
from src.main import app

JWT_SECRET = "test-secret"
JWT_ALG = "HS256"


@pytest.fixture(autouse=True)
def isolate_seed_data():
    """每个测试前后深拷贝并还原内存 seed，保证测试数据隔离。"""
    snapshot = copy.deepcopy(seed_module.seed)
    yield
    seed_module.seed.clear()
    seed_module.seed.update(snapshot)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def evidence_file(tmp_path):
    """生成一个真实文件并返回 (路径, 内容字节, sha256)。"""
    content = b"electronic evidence file content for sha256 verification"
    path = tmp_path / "evidence.bin"
    path.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    return str(path), content, digest


@pytest.fixture()
def seed_evidence(evidence_file):
    """前置数据工厂：直接向内存 seed 注入带真实文件/真实哈希的证据行，
    使各写接口测试不互相级联（不依赖被测的登记接口）。返回证据行 dict。"""
    file_path, content, digest = evidence_file
    counter = {"next": 100}

    def _create(status="DRAFT", **overrides):
        counter["next"] += 1
        row = {
            "id": counter["next"],
            "evidence_no": f"EV-SEED-{counter['next']}",
            "title": "种子证据",
            "evidence_type": "EMAIL",
            "source_desc": "测试前置数据",
            "file_path": file_path,
            "sha256_hash": digest,
            "owner_id": 1,
            "status": status,
        }
        row.update(overrides)
        seed_module.seed["evidenceItem"].append(row)
        return row

    return _create


@pytest.fixture()
def draft_evidence(seed_evidence):
    return seed_evidence(status="DRAFT")


@pytest.fixture()
def sealed_evidence(seed_evidence):
    return seed_evidence(status="SEALED")


@pytest.fixture()
def seed_transfer():
    """前置数据工厂：直接注入指定状态的流转交接行。"""
    counter = {"next": 100}

    def _create(evidence_id, transfer_status="PENDING", **overrides):
        counter["next"] += 1
        row = {
            "id": counter["next"],
            "evidence_id": evidence_id,
            "from_user_id": 1,
            "to_user_id": 2,
            "transfer_reason": "案件移交",
            "transfer_status": transfer_status,
            "confirmed_at": None,
        }
        row.update(overrides)
        seed_module.seed["custodyTransfer"].append(row)
        return row

    return _create


def make_token(role="admin", user_id=1, expired=False):
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": int(time.time()) + (-3600 if expired else 3600),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


@pytest.fixture()
def admin_headers():
    return {"Authorization": f"Bearer {make_token('admin')}", "x-role": "admin"}


@pytest.fixture()
def viewer_headers():
    return {"Authorization": f"Bearer {make_token('viewer', 2)}", "x-role": "viewer"}


def valid_evidence_payload(file_path, sha256_hex, **overrides):
    payload = {
        "evidence_no": "EV-2026-0001",
        "title": "测试证据",
        "evidence_type": "EMAIL",
        "source_desc": "测试来源",
        "file_path": file_path,
        "sha256_hash": sha256_hex,
        "owner_id": 1,
    }
    payload.update(overrides)
    return payload
