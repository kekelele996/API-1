"""证据登记与参数校验测试：直接使用真实文件与真实 SHA-256。"""
import hashlib

from tests.conftest import valid_evidence_payload


def test_register_evidence_success(client, evidence_file, admin_headers):
    file_path, _, digest = evidence_file
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest),
                       headers=admin_headers)
    assert resp.status_code in (200, 201)
    body = resp.json()
    assert isinstance(body["id"], int)
    assert body["evidence_no"] == "EV-2026-0001"
    assert body["title"] == "测试证据"
    assert body["evidence_type"] == "EMAIL"
    assert body["file_path"] == file_path
    assert body["sha256_hash"] == digest
    assert body["owner_id"] == 1
    assert body["status"] == "DRAFT"


def test_register_evidence_stores_real_sha256(client, evidence_file, admin_headers):
    """登记值必须与文件真实 SHA-256 一致（hexdigest，64 位小写十六进制）。"""
    file_path, content, _ = evidence_file
    real_digest = hashlib.sha256(content).hexdigest()
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, real_digest),
                       headers=admin_headers)
    assert resp.status_code in (200, 201)
    stored = resp.json()["sha256_hash"]
    assert stored == real_digest
    assert len(stored) == 64


def test_register_evidence_then_queryable(client, evidence_file, admin_headers):
    """登记成功后应能通过列表与单条查询获取同一证据。"""
    file_path, _, digest = evidence_file
    created = client.post("/api/evidence-item",
                          json=valid_evidence_payload(file_path, digest),
                          headers=admin_headers).json()
    items = client.get("/api/evidence-item").json()
    assert any(i["id"] == created["id"] for i in items)
    detail = client.get(f"/api/evidence-item/{created['id']}")
    assert detail.status_code == 200
    assert detail.json()["sha256_hash"] == digest


def test_register_evidence_missing_required_field(client, evidence_file, admin_headers):
    file_path, _, digest = evidence_file
    payload = valid_evidence_payload(file_path, digest)
    del payload["title"]
    resp = client.post("/api/evidence-item", json=payload, headers=admin_headers)
    assert resp.status_code in (400, 422)


def test_register_evidence_missing_hash(client, evidence_file, admin_headers):
    file_path, _, digest = evidence_file
    payload = valid_evidence_payload(file_path, digest)
    del payload["sha256_hash"]
    resp = client.post("/api/evidence-item", json=payload, headers=admin_headers)
    assert resp.status_code in (400, 422)


def test_register_evidence_invalid_sha256(client, evidence_file, admin_headers):
    file_path, _, _ = evidence_file
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, "not-a-sha256"),
                       headers=admin_headers)
    assert resp.status_code in (400, 422)


def test_register_evidence_invalid_type(client, evidence_file, admin_headers):
    file_path, _, digest = evidence_file
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest, evidence_type="NOT_A_TYPE"),
                       headers=admin_headers)
    assert resp.status_code in (400, 422)


def test_register_evidence_duplicate_evidence_no(client, evidence_file, admin_headers):
    """相同 evidence_no 重复登记应返回 409 冲突。"""
    file_path, _, digest = evidence_file
    first = client.post("/api/evidence-item",
                        json=valid_evidence_payload(file_path, digest),
                        headers=admin_headers)
    assert first.status_code in (200, 201)
    second = client.post("/api/evidence-item",
                         json=valid_evidence_payload(file_path, digest),
                         headers=admin_headers)
    assert second.status_code == 409
