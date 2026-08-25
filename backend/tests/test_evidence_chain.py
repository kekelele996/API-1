"""证据链时间线：GET /api/evidence/{id}/chain 契约测试（契约见 ld-615.md 核心 API）。

测试数据通过隔离 fixture 直接注入 seed：
- 目标证据：2 条保全记录 + 1 条流转交接，注入顺序与时间顺序刻意相反；
- 无关证据：1 条保全记录 + 1 条流转交接，用于验证链不串数据。
"""

import copy

import pytest

TARGET_PRESERVATION_LATE = 201  # 时间较晚但先注入
TARGET_PRESERVATION_EARLY = 202  # 时间较早但后注入
TARGET_TRANSFER = 203
UNRELATED_PRESERVATION = 301
UNRELATED_TRANSFER = 302

T_EARLY = "2026-08-01T09:00:00Z"
T_MID = "2026-08-02T09:00:00Z"
T_LATE = "2026-08-03T09:00:00Z"


def _inject_preservation(seed, rid, evidence_id, action_at):
    seed["preservationRecord"].append({
        "id": rid, "evidence_id": evidence_id, "action_type": "SEAL",
        "operator_id": 1, "action_at": action_at,
        "hash_before": f"hb-{rid}", "hash_after": f"ha-{rid}", "note": "n",
    })


def _inject_transfer(seed, tid, evidence_id, confirmed_at):
    seed["custodyTransfer"].append({
        "id": tid, "evidence_id": evidence_id, "from_user_id": 1, "to_user_id": 2,
        "transfer_reason": "r", "transfer_status": "ACCEPTED",
        "confirmed_at": confirmed_at,
    })


@pytest.fixture()
def chain_scenario(evidence_factory, seed_isolation):
    """构造目标证据 + 无关证据的完整链场景，返回 (目标证据id, 时间线url)。"""
    target = evidence_factory(status="SEALED")
    other = evidence_factory(status="SEALED")
    # 注入顺序与时间顺序相反：晚事件先注入，早事件后注入
    _inject_preservation(seed_isolation, TARGET_PRESERVATION_LATE, target.row["id"], T_LATE)
    _inject_preservation(seed_isolation, TARGET_PRESERVATION_EARLY, target.row["id"], T_EARLY)
    _inject_transfer(seed_isolation, TARGET_TRANSFER, target.row["id"], T_MID)
    # 无关记录（属于另一证据，不得出现在目标链中）
    _inject_preservation(seed_isolation, UNRELATED_PRESERVATION, other.row["id"], T_EARLY)
    _inject_transfer(seed_isolation, UNRELATED_TRANSFER, other.row["id"], T_MID)
    return target.row["id"], f"/api/evidence/{target.row['id']}/chain"


def _get_timeline(client, url):
    resp = client.get(url)
    assert resp.status_code == 200, f"查询证据链应成功，实际 {resp.status_code}"
    body = resp.json()
    timeline = body if isinstance(body, list) else (
        body.get("timeline") or body.get("chain") or body.get("events")
    )
    assert isinstance(timeline, list), f"证据链应返回时间线列表，实际 {body}"
    return timeline


def _event_type(event):
    return event.get("event_type") or event.get("type") or event.get("action_type")


def _event_entity_id(event):
    return event.get("entity_id", event.get("id"))


def _event_time(event):
    for key in ("timestamp", "time", "action_at", "confirmed_at", "created_at", "event_at"):
        if event.get(key):
            return event[key]
    return None


def test_chain_returns_only_target_evidence_events(client, chain_scenario):
    _eid, url = chain_scenario
    timeline = _get_timeline(client, url)
    entity_ids = {_event_entity_id(e) for e in timeline}
    assert entity_ids == {TARGET_PRESERVATION_LATE, TARGET_PRESERVATION_EARLY, TARGET_TRANSFER}, (
        f"链应只含目标证据的 3 条事件，实际 {entity_ids}"
    )
    assert UNRELATED_PRESERVATION not in entity_ids
    assert UNRELATED_TRANSFER not in entity_ids


def test_chain_events_have_type_and_entity_id(client, chain_scenario):
    _eid, url = chain_scenario
    timeline = _get_timeline(client, url)
    assert len(timeline) == 3
    for event in timeline:
        assert _event_type(event), f"事件缺少类型字段: {event}"
        assert _event_entity_id(event) is not None, f"事件缺少实体 ID: {event}"


def test_chain_distinguishes_preservation_and_transfer(client, chain_scenario):
    """事件类型必须能区分保全事件与交接事件。"""
    _eid, url = chain_scenario
    timeline = _get_timeline(client, url)
    preservation_types = {
        _event_type(e) for e in timeline
        if _event_entity_id(e) in (TARGET_PRESERVATION_LATE, TARGET_PRESERVATION_EARLY)
    }
    transfer_types = {
        _event_type(e) for e in timeline if _event_entity_id(e) == TARGET_TRANSFER
    }
    assert preservation_types and transfer_types, "保全/交接事件均应有类型"
    assert preservation_types.isdisjoint(transfer_types), (
        f"保全与交接事件类型不可区分: {preservation_types} vs {transfer_types}"
    )


def test_chain_sorted_by_time_ascending_and_stable(client, chain_scenario):
    _eid, url = chain_scenario
    timeline = _get_timeline(client, url)
    times = [_event_time(e) for e in timeline]
    assert all(times), f"每条事件必须带时间字段: {timeline}"
    assert times == sorted(times), f"时间线应按事件时间升序，实际 {times}"
    # 早注入的晚事件不得排在前面：首条必须是时间最早的保全记录
    assert _event_entity_id(timeline[0]) == TARGET_PRESERVATION_EARLY
    # 稳定性：重复查询结果一致
    timeline_repeat = _get_timeline(client, url)
    assert timeline_repeat == timeline, "重复查询证据链结果应稳定一致"


def test_chain_query_does_not_mutate_records(client, chain_scenario, seed_isolation):
    """查询是只读操作：不得修改任何原始记录。"""
    _eid, url = chain_scenario
    snapshot = copy.deepcopy(seed_isolation)
    _get_timeline(client, url)
    assert seed_isolation == snapshot, "查询证据链不得修改原始记录"


def test_chain_nonexistent_evidence(client):
    resp = client.get("/api/evidence/999999/chain")
    assert resp.status_code == 404, f"查询不存在证据的链应 404，实际 {resp.status_code}"
    body = resp.json()
    assert "code" in body or "message" in body, (
        f"404 应返回结构化错误信息（code/message），实际 {body}"
    )
