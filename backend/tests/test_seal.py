"""证据封存测试：正常封存、重复封存、封存不存在证据、封存产生保全记录。

前置证据直接注入内存 seed，不依赖登记接口，失败可独立报告。
"""


def test_seal_evidence_success(client, draft_evidence, admin_headers):
    resp = client.post(f"/api/evidence-item/{draft_evidence['id']}/seal",
                       headers=admin_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == draft_evidence["id"]
    assert body["status"] == "SEALED"


def test_seal_creates_preservation_record(client, draft_evidence, admin_headers):
    """封存成功后应产生保全记录：evidence_id 对应、含 hash_after、动作类型为封存。"""
    before = client.get("/api/preservation-record").json()
    resp = client.post(f"/api/evidence-item/{draft_evidence['id']}/seal",
                       headers=admin_headers)
    assert resp.status_code == 200
    after = client.get("/api/preservation-record").json()
    assert len(after) == len(before) + 1
    record = after[-1]
    assert record["evidence_id"] == draft_evidence["id"]
    assert record["hash_after"] == draft_evidence["sha256_hash"]
    assert "seal" in record["action_type"].lower()


def test_seal_evidence_duplicate(client, sealed_evidence, admin_headers):
    """已封存证据再次封存应返回 409 冲突。"""
    resp = client.post(f"/api/evidence-item/{sealed_evidence['id']}/seal",
                       headers=admin_headers)
    assert resp.status_code == 409
    body = resp.json()
    assert "code" in body and "message" in body


def test_seal_evidence_not_found(client, admin_headers):
    resp = client.post("/api/evidence-item/99999/seal", headers=admin_headers)
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body and "message" in body
