"""证据登记：POST /api/evidence 登记并计算 sha256（契约见 ld-615.md）。"""

import hashlib


def _register(client, file_path, **overrides):
    payload = {
        "evidence_no": "EV-TEST-001",
        "title": "测试证据",
        "evidence_type": "CONTRACT",
        "source_desc": "pytest 登记",
        "file_path": file_path,
        "owner_id": 1,
    }
    payload.update(overrides)
    return client.post("/api/evidence", json=payload)


def test_register_evidence_success(client, evidence_file):
    file_path, _content, _digest = evidence_file
    resp = _register(client, file_path)
    assert resp.status_code in (200, 201), f"登记应成功，实际 {resp.status_code}"
    body = resp.json()
    assert body["id"], "响应应包含新证据 id"
    assert body["evidence_no"] == "EV-TEST-001"
    assert body["status"] == "DRAFT", "新登记证据应为 DRAFT"


def test_register_evidence_computes_sha256(client, evidence_file):
    file_path, _content, digest = evidence_file
    resp = _register(client, file_path)
    assert resp.status_code in (200, 201)
    body = resp.json()
    assert body["sha256_hash"] == digest, "登记时必须计算文件的真实 sha256"


def test_register_different_content_yields_different_hash(client, tmp_path):
    """不同文件内容必须得到不同哈希，防止哈希被硬编码或伪造。"""
    file_a = tmp_path / "a.bin"
    file_a.write_bytes(b"content A")
    file_b = tmp_path / "b.bin"
    file_b.write_bytes(b"content B")
    resp_a = _register(client, str(file_a), evidence_no="EV-HASH-A")
    resp_b = _register(client, str(file_b), evidence_no="EV-HASH-B")
    assert resp_a.status_code in (200, 201) and resp_b.status_code in (200, 201)
    hash_a, hash_b = resp_a.json()["sha256_hash"], resp_b.json()["sha256_hash"]
    assert hash_a == hashlib.sha256(b"content A").hexdigest()
    assert hash_b == hashlib.sha256(b"content B").hexdigest()
    assert hash_a != hash_b


def test_register_evidence_appears_in_list(client, evidence_file):
    file_path, _content, _ = evidence_file
    before = len(client.get("/api/evidence-item").json())
    resp = _register(client, file_path)
    assert resp.status_code in (200, 201)
    after = client.get("/api/evidence-item").json()
    assert len(after) == before + 1
    assert any(r["evidence_no"] == "EV-TEST-001" for r in after)


def test_register_evidence_missing_required_fields(client):
    resp = client.post("/api/evidence", json={"title": "只有标题"})
    assert resp.status_code in (400, 422), (
        f"缺少必填字段应返回 400/422，实际 {resp.status_code}"
    )
    body = resp.json()
    assert "code" in body or "message" in body or "detail" in body, (
        "参数校验失败应返回结构化错误信息"
    )


def test_register_evidence_invalid_type(client, evidence_file):
    file_path, _content, _ = evidence_file
    resp = _register(client, file_path, evidence_type="NOT_A_TYPE")
    assert resp.status_code in (400, 422), (
        f"非法 evidence_type 应返回 400/422，实际 {resp.status_code}"
    )
