"""证据链 (evidence chain) 契约测试。

目标行为契约（经 API 入口 GET /api/evidence/{id}/chain 驱动）：
- 聚合同一证据关联的**保全记录**与**流转交接**为统一的事件时间线。
- 只返回目标证据的事件；不得混入其它证据的关联记录。
- 每个事件应包含：事件类型(可区分保全/交接)、来源实体 ID、目标证据 ID、事件时间。
- 事件按事件时间 **稳定升序** 排列。
- 目标证据不存在时返回 **结构化 404**。
- 查询为只读操作：不得改变任何原始记录（seed 内容前后一致）。

约定的事件结构（供实现方参考）：
    {"kind": "PRESERVATION"|"TRANSFER", "entity_id": <int>,
     "evidence_id": <int>, "event_at": <ISO8601 字符串>}

当前脚手架未实现该端点，用例将失败并明确指向缺失入口；不使用 skip/xfail/mock。
"""

import copy

import pytest

from tests.support import assert_error_shape, assert_ok

pytestmark = pytest.mark.contract

TARGET_ID = 1
OTHER_ID = 2
CHAIN = f"/api/evidence/{TARGET_ID}/chain"


@pytest.fixture()
def chain_seed(seed):
    """为证据链测试准备受控、可验证排序的关联数据（在隔离后的 seed 上）。

    目标证据 id=1：
      - 3 条保全记录，action_at 故意乱序，用于验证服务端稳定升序排序。
      - 2 条流转交接，confirmed_at 穿插在保全时间之间，用于验证跨类型合并排序
        以及保全/交接事件可区分。
    另有 id=2 的无关保全记录与交接各 1 条，用于验证只返回目标证据事件。
    """
    seed["preservationRecord"] = [
        {"id": 11, "evidence_id": TARGET_ID, "action_type": "SEAL", "operator_id": 1,
         "action_at": "2026-06-11T12:00:00Z", "hash_before": "h0", "hash_after": "h1", "note": "seal"},
        {"id": 12, "evidence_id": TARGET_ID, "action_type": "VERIFY", "operator_id": 1,
         "action_at": "2026-06-11T09:00:00Z", "hash_before": "h1", "hash_after": "h1", "note": "verify"},
        {"id": 13, "evidence_id": TARGET_ID, "action_type": "ARCHIVE", "operator_id": 1,
         "action_at": "2026-06-11T15:00:00Z", "hash_before": "h1", "hash_after": "h1", "note": "archive"},
        # 无关证据的保全记录
        {"id": 14, "evidence_id": OTHER_ID, "action_type": "SEAL", "operator_id": 2,
         "action_at": "2026-06-11T10:00:00Z", "hash_before": "x0", "hash_after": "x1", "note": "other"},
    ]
    seed["custodyTransfer"] = [
        {"id": 21, "evidence_id": TARGET_ID, "from_user_id": 1, "to_user_id": 2,
         "transfer_reason": "handover-1", "transfer_status": "ACCEPTED",
         "confirmed_at": "2026-06-11T10:00:00Z"},
        {"id": 22, "evidence_id": TARGET_ID, "from_user_id": 2, "to_user_id": 3,
         "transfer_reason": "handover-2", "transfer_status": "ACCEPTED",
         "confirmed_at": "2026-06-11T13:00:00Z"},
        # 无关证据的交接
        {"id": 23, "evidence_id": OTHER_ID, "from_user_id": 5, "to_user_id": 6,
         "transfer_reason": "other-handover", "transfer_status": "ACCEPTED",
         "confirmed_at": "2026-06-11T11:00:00Z"},
    ]
    return seed


# 目标证据事件按 event_at 升序应为的顺序：(kind, entity_id, event_at)
EXPECTED_ORDER = [
    ("PRESERVATION", 12, "2026-06-11T09:00:00Z"),
    ("TRANSFER", 21, "2026-06-11T10:00:00Z"),
    ("PRESERVATION", 11, "2026-06-11T12:00:00Z"),
    ("TRANSFER", 22, "2026-06-11T13:00:00Z"),
    ("PRESERVATION", 13, "2026-06-11T15:00:00Z"),
]


def _get_chain(client, auth_headers):
    return client.get(CHAIN, headers=auth_headers())


def test_chain_returns_only_target_evidence_events(client, auth_headers, chain_seed):
    events = assert_ok(_get_chain(client, auth_headers), "查询证据链")
    assert isinstance(events, list), f"证据链应返回数组，实际={type(events).__name__}"
    # 只应包含目标证据 id=1 的 3 条保全 + 2 条交接 = 5 条
    assert len(events) == 5, f"目标证据应有 5 条事件，实际={len(events)}"
    assert all(e.get("evidence_id") == TARGET_ID for e in events), (
        f"证据链不得混入其它证据事件，实际 evidence_id 集合="
        f"{sorted({e.get('evidence_id') for e in events})}"
    )
    # 不应出现无关证据的来源实体 id（14/23）
    ids = {e.get("entity_id") for e in events}
    assert 14 not in ids and 23 not in ids, f"混入了无关记录，entity_id 集合={sorted(ids)}"


def test_chain_events_have_type_entity_and_time_fields(client, auth_headers, chain_seed):
    events = assert_ok(_get_chain(client, auth_headers), "查询证据链")
    for e in events:
        assert e.get("kind") in ("PRESERVATION", "TRANSFER"), (
            f"事件应含可区分类型 kind，实际={e.get('kind')!r}；事件={e}"
        )
        assert isinstance(e.get("entity_id"), int), (
            f"事件应含整型来源实体 entity_id，实际={e.get('entity_id')!r}；事件={e}"
        )
        assert isinstance(e.get("event_at"), str) and e["event_at"].strip(), (
            f"事件应含非空时间字段 event_at，实际={e.get('event_at')!r}；事件={e}"
        )


def test_chain_distinguishes_preservation_and_transfer(client, auth_headers, chain_seed):
    events = assert_ok(_get_chain(client, auth_headers), "查询证据链")
    kinds = [e.get("kind") for e in events]
    assert kinds.count("PRESERVATION") == 3, f"应有 3 条保全事件，实际={kinds.count('PRESERVATION')}"
    assert kinds.count("TRANSFER") == 2, f"应有 2 条交接事件，实际={kinds.count('TRANSFER')}"


def test_chain_is_sorted_ascending_by_event_time(client, auth_headers, chain_seed):
    events = assert_ok(_get_chain(client, auth_headers), "查询证据链")
    times = [e.get("event_at") for e in events]
    assert times == sorted(times), f"事件应按 event_at 升序排列，实际顺序={times}"
    actual = [(e.get("kind"), e.get("entity_id"), e.get("event_at")) for e in events]
    assert actual == EXPECTED_ORDER, (
        f"合并后事件顺序应为{EXPECTED_ORDER}，实际={actual}"
    )


def test_chain_nonexistent_evidence_returns_structured_404(client, auth_headers, chain_seed):
    resp = client.get("/api/evidence/999999/chain", headers=auth_headers())
    assert_error_shape(resp, 404, "查询不存在证据的证据链")


def test_chain_query_does_not_mutate_records(client, auth_headers, chain_seed):
    """查询证据链不得改变任何原始保全/交接记录。"""
    before = copy.deepcopy(
        {"pr": chain_seed["preservationRecord"], "ct": chain_seed["custodyTransfer"]}
    )
    _get_chain(client, auth_headers)
    after = {"pr": chain_seed["preservationRecord"], "ct": chain_seed["custodyTransfer"]}
    assert after == before, "查询证据链后原始记录被改动了"
