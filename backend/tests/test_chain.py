"""证据链查询契约测试：GET /api/evidence/{id}/chain。

前置数据：目标证据与一条无关证据，各自关联保全记录和流转交接记录，
时间戳故意交错乱序注入，以验证过滤、字段完整性与稳定升序。
"""
import copy

import pytest

import src.seed as seed_module


@pytest.fixture()
def chain_data(sealed_evidence, seed_transfer):
    """构造证据链数据，返回 (目标证据, 目标事件时间列表, 无关证据 id)。"""
    target = sealed_evidence  # SEALED 状态证据作为链主

    # 无关证据及其事件（不得出现在目标证据的链中）
    other = {
        "id": 900, "evidence_no": "EV-OTHER", "title": "无关证据",
        "evidence_type": "CONTRACT", "source_desc": "无关",
        "file_path": target["file_path"], "sha256_hash": target["sha256_hash"],
        "owner_id": 2, "status": "SEALED",
    }
    seed_module.seed["evidenceItem"].append(other)

    # 目标证据的保全记录：时间故意乱序（后写入的时间更早）
    records = [
        {"id": 901, "evidence_id": target["id"], "action_type": "REGISTER",
         "operator_id": 1, "action_at": "2026-06-10T09:00:00Z",
         "hash_before": None, "hash_after": target["sha256_hash"], "note": "登记"},
        {"id": 902, "evidence_id": target["id"], "action_type": "SEAL",
         "operator_id": 1, "action_at": "2026-06-12T09:00:00Z",
         "hash_before": target["sha256_hash"], "hash_after": target["sha256_hash"], "note": "封存"},
        {"id": 903, "evidence_id": target["id"], "action_type": "VERIFY",
         "operator_id": 1, "action_at": "2026-06-11T09:00:00Z",
         "hash_before": target["sha256_hash"], "hash_after": target["sha256_hash"], "note": "校验"},
        # 无关证据的保全记录
        {"id": 904, "evidence_id": other["id"], "action_type": "SEAL",
         "operator_id": 2, "action_at": "2026-06-10T12:00:00Z",
         "hash_before": "x", "hash_after": "x", "note": "无关封存"},
    ]
    seed_module.seed["preservationRecord"].extend(records)

    # 目标证据的交接单 + 无关证据的交接单
    seed_transfer(target["id"], "ACCEPTED", id=905,
                  confirmed_at="2026-06-13T09:00:00Z")
    seed_transfer(other["id"], "ACCEPTED", id=906,
                  confirmed_at="2026-06-11T12:00:00Z")

    target_times = sorted([
        "2026-06-10T09:00:00Z",  # REGISTER
        "2026-06-11T09:00:00Z",  # VERIFY
        "2026-06-12T09:00:00Z",  # SEAL
        "2026-06-13T09:00:00Z",  # TRANSFER
    ])
    return target, target_times, other["id"]


def test_chain_status_and_event_fields(client, chain_data, admin_headers):
    """链中每个事件必须包含事件类型、实体 ID 和时间字段。"""
    target, _, _ = chain_data
    resp = client.get(f"/api/evidence/{target['id']}/chain", headers=admin_headers)
    assert resp.status_code == 200
    events = resp.json()
    assert isinstance(events, list)
    assert len(events) == 4
    for event in events:
        assert "event_type" in event or "action_type" in event or "type" in event
        assert "entity_id" in event or "id" in event
        time_field = event.get("event_at") or event.get("action_at") or event.get("confirmed_at") or event.get("created_at")
        assert time_field is not None


def test_chain_only_contains_target_evidence(client, chain_data, admin_headers):
    """链中不得包含无关证据（id=900）的任何事件。"""
    target, _, other_id = chain_data
    resp = client.get(f"/api/evidence/{target['id']}/chain", headers=admin_headers)
    assert resp.status_code == 200
    for event in resp.json():
        evidence_ref = event.get("evidence_id", target["id"])
        assert evidence_ref == target["id"]
        assert evidence_ref != other_id
        entity_id = event.get("entity_id") or event.get("id")
        assert entity_id != 904  # 无关保全记录
        assert entity_id != 906  # 无关交接单


def test_chain_events_sorted_ascending(client, chain_data, admin_headers):
    """事件必须按时间稳定升序排列。"""
    target, expected_times, _ = chain_data
    resp = client.get(f"/api/evidence/{target['id']}/chain", headers=admin_headers)
    assert resp.status_code == 200
    times = []
    for event in resp.json():
        t = event.get("event_at") or event.get("action_at") or event.get("confirmed_at") or event.get("created_at")
        times.append(t)
    assert times == sorted(times)
    assert times == expected_times


def test_chain_distinguishes_preservation_and_transfer(client, chain_data, admin_headers):
    """必须能区分保全事件与交接事件：4 个事件中 3 个保全、1 个交接。"""
    target, _, _ = chain_data
    resp = client.get(f"/api/evidence/{target['id']}/chain", headers=admin_headers)
    assert resp.status_code == 200
    kinds = []
    for event in resp.json():
        kind = event.get("event_type") or event.get("type") or event.get("action_type")
        kinds.append(str(kind).lower())
    transfer_like = [k for k in kinds if "transfer" in k or "custody" in k]
    preservation_like = [k for k in kinds if k not in transfer_like]
    assert len(transfer_like) == 1
    assert len(preservation_like) == 3


def test_chain_evidence_not_found(client, admin_headers):
    """不存在证据应返回结构化 404。"""
    resp = client.get("/api/evidence/99999/chain", headers=admin_headers)
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body and "message" in body


def test_chain_query_does_not_mutate_records(client, chain_data, admin_headers):
    """查询证据链不得改变任何原始记录。"""
    target, _, _ = chain_data
    before = copy.deepcopy(seed_module.seed)
    resp = client.get(f"/api/evidence/{target['id']}/chain", headers=admin_headers)
    assert resp.status_code == 200
    assert seed_module.seed == before
