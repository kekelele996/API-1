"""参数校验、无效 ID 处理与测试数据隔离。"""

import pytest
from pydantic import ValidationError


def test_seal_with_non_integer_id(client):
    resp = client.post("/api/evidence/abc/seal")
    assert resp.status_code == 422, (
        f"非数字路径参数应触发参数校验 422，实际 {resp.status_code}"
    )


def test_confirm_transfer_with_non_integer_id(client):
    resp = client.post("/api/custody-transfers/xyz/confirm")
    assert resp.status_code == 422, (
        f"非数字路径参数应触发参数校验 422，实际 {resp.status_code}"
    )


def test_register_with_wrong_field_types(client):
    resp = client.post("/api/evidence", json={
        "evidence_no": 123, "title": ["not", "a", "string"],
        "evidence_type": "EMAIL", "source_desc": "s", "file_path": "f", "owner_id": "one",
    })
    assert resp.status_code in (400, 422), (
        f"字段类型错误应 400/422，实际 {resp.status_code}"
    )


def test_register_with_empty_body(client):
    resp = client.post("/api/evidence", json={})
    assert resp.status_code in (400, 422)


def test_evidence_model_rejects_missing_fields():
    from src.models.evidence_item import EvidenceItem
    with pytest.raises(ValidationError):
        EvidenceItem(id=1, evidence_no="n")


def test_evidence_model_accepts_valid_payload():
    from src.models.evidence_item import EvidenceItem
    item = EvidenceItem(
        id=1, evidence_no="n", title="t", evidence_type="EMAIL",
        source_desc="s", file_path="f", sha256_hash="h", owner_id=1, status="DRAFT",
    )
    assert item.id == 1 and item.status == "DRAFT"


def test_data_isolation_mutation_then_restore(client, seed_isolation):
    """同一用例内对种子的修改可被观察到（验证 fixture 确实注入同一数据源）。"""
    from src.constructors.evidence_item_factory import create_evidence_item_dto
    before = len(client.get("/api/evidence-item").json())
    seed_isolation["evidenceItem"].append(create_evidence_item_dto(id=999, evidence_no="EV-TMP"))
    after = client.get("/api/evidence-item").json()
    assert len(after) == before + 1
    assert any(r["evidence_no"] == "EV-TMP" for r in after)


def test_data_isolation_next_test_sees_clean_seed(client):
    """上一用例的修改不应泄漏到本用例（依赖 autouse 种子还原 fixture）。"""
    rows = client.get("/api/evidence-item").json()
    assert len(rows) == 3, f"种子数据未被隔离还原，实际 {len(rows)} 条"
    assert all(r["evidence_no"] != "EV-TMP" for r in rows)
