import copy
import hashlib
import itertools
import os
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.main import app  # noqa: E402
from src.seed import seed  # noqa: E402

DEFAULT_CONTENT = b"electronic evidence sample content for sha256"


@pytest.fixture()
def client():
    """基于内存种子数据的 TestClient，无需 MySQL/Docker。"""
    return TestClient(app)


@pytest.fixture(autouse=True)
def seed_isolation():
    """每个用例前后深拷贝并还原种子数据，保证测试数据隔离。"""
    snapshot = copy.deepcopy(seed)
    yield seed
    seed.clear()
    seed.update(snapshot)


@pytest.fixture()
def evidence_file(tmp_path):
    """生成内容已知的临时证据文件，返回 (路径, 内容字节, sha256)。"""
    content = DEFAULT_CONTENT
    path = tmp_path / "evidence_sample.txt"
    path.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    return str(path), content, digest


@pytest.fixture()
def evidence_factory(seed_isolation, tmp_path):
    """直接向隔离 seed 注入证据记录（测试数据准备，不经过被测接口），

    使封存/校验等场景不依赖登记接口，可独立运行。
    返回 SimpleNamespace(row=种子记录, path=文件路径, content=字节, digest=sha256)。
    """
    counter = itertools.count(100)

    def create(*, content=DEFAULT_CONTENT, status="DRAFT", missing_file=False, **overrides):
        eid = next(counter)
        digest = hashlib.sha256(content).hexdigest()
        if missing_file:
            path = str(tmp_path / f"missing_{eid}.bin")  # 文件刻意不创建
        else:
            file = tmp_path / f"evidence_{eid}.bin"
            file.write_bytes(content)
            path = str(file)
        row = {
            "id": eid,
            "evidence_no": f"EV-{eid}",
            "title": f"pytest 证据 {eid}",
            "evidence_type": "CONTRACT",
            "source_desc": "pytest 注入",
            "file_path": path,
            "sha256_hash": digest,
            "owner_id": 1,
            "status": status,
        }
        row.update(overrides)
        seed_isolation["evidenceItem"].append(row)
        return SimpleNamespace(row=row, path=path, content=content, digest=digest)

    return create


@pytest.fixture()
def transfer_factory(seed_isolation):
    """直接向隔离 seed 注入指定状态的交接记录，用于独立测试状态转换。"""
    counter = itertools.count(100)

    def create(status="PENDING", **overrides):
        tid = next(counter)
        row = {
            "id": tid,
            "evidence_id": 1,
            "from_user_id": 1,
            "to_user_id": 2,
            "transfer_reason": f"pytest 交接 {tid}",
            "transfer_status": status,
            "confirmed_at": None,
        }
        row.update(overrides)
        seed_isolation["custodyTransfer"].append(row)
        return row

    return create
