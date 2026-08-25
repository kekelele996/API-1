"""测试数据隔离验证：内存 seed 在每个测试后自动还原。"""
import src.seed as seed_module


def test_seed_mutation_visible_within_test(client):
    seed_module.seed["evidenceItem"].append({
        "id": 99, "evidence_no": "temp", "title": "temp",
        "evidence_type": "EMAIL", "source_desc": "temp",
        "file_path": "temp", "sha256_hash": "temp",
        "owner_id": 1, "status": "DRAFT",
    })
    items = client.get("/api/evidence-item").json()
    assert len(items) == 4


def test_seed_restored_after_previous_test(client):
    items = client.get("/api/evidence-item").json()
    assert len(items) == 3
    assert all(i["id"] != 99 for i in items)
