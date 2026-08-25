import copy

import pytest

from src.seed import seed


CHAIN_ENDPOINT = "/api/evidence/{evidence_id}/chain"


@pytest.fixture
def enriched_chain_seed():
    """为证据 1 构造多条跨时间、跨类型的事件，并保留证据 2/3 的无关记录。

    证据 1 的事件（含时间戳）：
      - preservation id=10  2026-06-10T08:00:00Z
      - preservation id=1   2026-06-11T09:00:00Z  (seed 原始)
      - transfer id=1       2026-06-11T09:00:00Z  (seed 原始)
      - preservation id=11  2026-06-11T09:00:00Z  (同时间戳，验证稳定排序)
      - transfer id=10      2026-06-12T10:00:00Z

    证据 2、证据 3 各保留一条 preservation 和一条 transfer（无关记录）。
    """
    seed["preservationRecord"].extend([
        {
            "id": 10,
            "evidence_id": 1,
            "action_type": "SEAL",
            "operator_id": 1,
            "action_at": "2026-06-10T08:00:00Z",
            "hash_before": "",
            "hash_after": "hash-after-10",
            "note": "earlier preservation",
        },
        {
            "id": 11,
            "evidence_id": 1,
            "action_type": "VERIFY",
            "operator_id": 1,
            "action_at": "2026-06-11T09:00:00Z",
            "hash_before": "hash-after-1",
            "hash_after": "hash-after-1",
            "note": "same-timestamp preservation",
        },
    ])
    seed["custodyTransfer"].append({
        "id": 10,
        "evidence_id": 1,
        "from_user_id": 1,
        "to_user_id": 2,
        "transfer_reason": "later handover",
        "transfer_status": "ACCEPTED",
        "confirmed_at": "2026-06-12T10:00:00Z",
    })
    yield
    seed["preservationRecord"] = [
        r for r in seed["preservationRecord"] if r["id"] not in (10, 11)
    ]
    seed["custodyTransfer"] = [
        r for r in seed["custodyTransfer"] if r["id"] != 10
    ]


class TestEvidenceChainEndpoint:
    """证据链聚合接口 GET /api/evidence/{id}/chain 契约测试。"""

    def test_chain_returns_200_for_existing_evidence(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200, (
            f"证据链接口对存在的证据应返回 200，实际 {resp.status_code}；{resp.text[:300]}"
        )

    def test_chain_returns_json_array(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list), (
            f"证据链响应应为 JSON 数组，实际类型: {type(data).__name__}"
        )

    def test_chain_contains_all_target_evidence_events(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        events = resp.json()
        assert len(events) == 5, (
            f"证据 1 应有 5 条链上事件（3 保全 + 2 交接），实际 {len(events)}"
        )

    def test_chain_excludes_unrelated_evidence_events(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        events = resp.json()
        entity_ids = {e.get("entity_id") for e in events}
        assert 2 not in entity_ids, "证据 1 的链中不得包含证据 2 的事件"
        assert 3 not in entity_ids, "证据 1 的链中不得包含证据 3 的事件"
        for e in events:
            assert e.get("evidence_id") == 1, (
                f"链中所有事件的 evidence_id 必须为 1，发现: {e.get('evidence_id')}"
            )

    def test_chain_events_contain_event_type(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        for event in resp.json():
            assert "event_type" in event, f"事件必须包含 event_type 字段: {event}"
            assert event["event_type"], "event_type 不得为空"

    def test_chain_events_contain_entity_id(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        for event in resp.json():
            assert "entity_id" in event, f"事件必须包含 entity_id 字段: {event}"
            assert isinstance(event["entity_id"], (int, float)), (
                f"entity_id 应为数字，实际: {event.get('entity_id')!r}"
            )

    def test_chain_events_contain_timestamp(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        for event in resp.json():
            assert "event_time" in event, (
                f"事件必须包含 event_time 时间字段，实际字段: {list(event.keys())}"
            )
            assert event["event_time"], "event_time 不得为空"
            assert "T" in event["event_time"], (
                f"event_time 应为 ISO 8601 格式，实际: {event['event_time']!r}"
            )

    def test_chain_distinguishes_preservation_and_transfer(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        events = resp.json()
        event_types = {e.get("event_type") for e in events}
        assert "PRESERVATION" in event_types, (
            f"链中应包含 PRESERVATION 类型事件，实际类型: {event_types}"
        )
        assert "CUSTODY_TRANSFER" in event_types, (
            f"链中应包含 CUSTODY_TRANSFER 类型事件，实际类型: {event_types}"
        )

    def test_chain_preservation_events_reference_correct_entities(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        preservation_ids = {
            e["entity_id"] for e in resp.json()
            if e.get("event_type") == "PRESERVATION"
        }
        assert preservation_ids == {1, 10, 11}, (
            f"PRESERVATION 事件应对应保全记录 id 1,10,11，实际: {preservation_ids}"
        )

    def test_chain_transfer_events_reference_correct_entities(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        transfer_ids = {
            e["entity_id"] for e in resp.json()
            if e.get("event_type") == "CUSTODY_TRANSFER"
        }
        assert transfer_ids == {1, 10}, (
            f"CUSTODY_TRANSFER 事件应对接交接记录 id 1,10，实际: {transfer_ids}"
        )

    def test_chain_events_sorted_ascending_by_time(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        timestamps = [e["event_time"] for e in resp.json()]
        assert timestamps == sorted(timestamps), (
            f"事件必须按 event_time 升序排列，实际顺序: {timestamps}"
        )

    def test_chain_sorting_is_stable_across_calls(self, client, admin_headers, enriched_chain_seed):
        resp1 = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        resp2 = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp1.status_code == 200
        assert resp2.status_code == 200
        order1 = [(e["event_type"], e["entity_id"], e["event_time"]) for e in resp1.json()]
        order2 = [(e["event_type"], e["entity_id"], e["event_time"]) for e in resp2.json()]
        assert order1 == order2, (
            "同一证据链多次查询的事件顺序必须稳定一致（相同时间戳不得随机重排）"
        )

    def test_chain_first_event_is_earliest(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        events = resp.json()
        assert events[0]["event_time"] == "2026-06-10T08:00:00Z", (
            f"最早事件应排在首位，实际: {events[0]['event_time']}"
        )

    def test_chain_last_event_is_latest(self, client, admin_headers, enriched_chain_seed):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        events = resp.json()
        assert events[-1]["event_time"] == "2026-06-12T10:00:00Z", (
            f"最晚事件应排在末位，实际: {events[-1]['event_time']}"
        )

    def test_chain_for_evidence_with_only_preservation(self, client, admin_headers):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=3), headers=admin_headers)
        assert resp.status_code == 200
        events = resp.json()
        assert len(events) >= 1
        event_types = {e.get("event_type") for e in events}
        assert "PRESERVATION" in event_types

    def test_chain_nonexistent_evidence_returns_structured_404(self, client, admin_headers):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=999999), headers=admin_headers)
        assert resp.status_code == 404, (
            f"不存在证据的链应返回 404，实际 {resp.status_code}"
        )
        body = resp.json()
        assert isinstance(body, dict), "404 响应必须是结构化 JSON 对象"
        assert "detail" in body, (
            f"404 响应必须包含 detail 字段说明错误原因，实际: {body}"
        )
        assert body["detail"], "detail 不得为空"

    def test_chain_nonexistent_evidence_body_references_id(self, client, admin_headers):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=999999), headers=admin_headers)
        assert resp.status_code == 404
        body = resp.json()
        detail_text = str(body.get("detail", "")).lower()
        assert "999999" in str(body) or "evidence" in detail_text or "not found" in detail_text, (
            f"404 响应应能体现所查询的证据不存在，实际: {body}"
        )

    def test_chain_query_does_not_mutate_evidence_records(self, client, admin_headers, enriched_chain_seed):
        evidence_before = copy.deepcopy(seed["evidenceItem"])
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        assert seed["evidenceItem"] == evidence_before, (
            "GET 查询证据链不得改变 evidenceItem 记录"
        )

    def test_chain_query_does_not_mutate_preservation_records(self, client, admin_headers, enriched_chain_seed):
        before = copy.deepcopy(seed["preservationRecord"])
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        assert seed["preservationRecord"] == before, (
            "GET 查询证据链不得改变 preservationRecord 记录"
        )

    def test_chain_query_does_not_mutate_transfer_records(self, client, admin_headers, enriched_chain_seed):
        before = copy.deepcopy(seed["custodyTransfer"])
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=admin_headers)
        assert resp.status_code == 200
        assert seed["custodyTransfer"] == before, (
            "GET 查询证据链不得改变 custodyTransfer 记录"
        )

    def test_chain_requires_auth(self, client, no_auth_headers):
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=no_auth_headers)
        assert resp.status_code == 401, (
            f"证据链查询必须要求认证，未携带 token 应返回 401，实际 {resp.status_code}"
        )

    def test_chain_rejects_expired_token(self, client, expired_token):
        headers = {"Authorization": f"Bearer {expired_token}"}
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=headers)
        assert resp.status_code == 401, (
            f"过期 JWT 查询证据链应返回 401，实际 {resp.status_code}"
        )

    def test_chain_rejects_tampered_token(self, client, tampered_token):
        headers = {"Authorization": f"Bearer {tampered_token}"}
        resp = client.get(CHAIN_ENDPOINT.format(evidence_id=1), headers=headers)
        assert resp.status_code == 401, (
            f"篡改 JWT 查询证据链应返回 401，实际 {resp.status_code}"
        )
