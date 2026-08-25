"""JWT / RBAC 与 写操作审计 契约测试。

目标行为契约（均经 API 入口）：
- 认证：写操作缺少 Authorization -> 结构化 401(AUTH_REQUIRED)；伪造 JWT -> 401(AUTH_REQUIRED)。
- 授权：角色越权（viewer 登记/封存）-> 结构化 403(RBAC_DENIED)。
- 审计：一次成功写操作应 **恰好** 产生 1 条审计事件，且携带操作者(actor_id)与
  目标实体(entity_type=EvidenceItem, entity_id=新建证据 id)，event_type 表示创建。

脚手架现状：auth 恒注入 admin、rbac 恒 True、audit 仅 print，故以下用例失败，
明确暴露鉴权与审计缺失。
"""

import pytest

from tests.support import (
    assert_created,
    assert_ok,
    assert_structured_error,
)

pytestmark = pytest.mark.contract

EVIDENCE = "/api/evidence-item"
AUDIT = "/api/audit-event"


def _payload(evidence_file):
    _path, _content, digest = evidence_file
    return {
        "evidence_no": "EV-RBAC-001",
        "title": "权限测试证据",
        "evidence_type": "OTHER",
        "source_desc": "test",
        "file_path": str(_path),
        "sha256_hash": digest,
        "owner_id": 1,
    }


# --------------------------------------------------------------------------- #
# 认证 (JWT)
# --------------------------------------------------------------------------- #
def test_write_without_token_returns_401(client, evidence_file):
    resp = client.post(EVIDENCE, json=_payload(evidence_file))  # 无 Authorization
    assert_structured_error(resp, 401, "AUTH_REQUIRED", "无 token 登记证据")


def test_write_with_forged_token_returns_401(client, evidence_file):
    headers = {"Authorization": "Bearer this.is.not.a.valid.jwt"}
    resp = client.post(EVIDENCE, json=_payload(evidence_file), headers=headers)
    assert_structured_error(resp, 401, "AUTH_REQUIRED", "伪造 token 登记证据")


# --------------------------------------------------------------------------- #
# 授权 (RBAC)
# --------------------------------------------------------------------------- #
def test_viewer_cannot_register_evidence(client, auth_headers, evidence_file):
    resp = client.post(EVIDENCE, json=_payload(evidence_file), headers=auth_headers("viewer"))
    assert_structured_error(resp, 403, "RBAC_DENIED", "viewer 越权登记证据")


def test_viewer_cannot_seal_evidence(client, auth_headers):
    resp = client.post(f"{EVIDENCE}/1/seal", headers=auth_headers("viewer"))
    assert_structured_error(resp, 403, "RBAC_DENIED", "viewer 越权封存证据")


def test_privileged_role_can_register(client, auth_headers, evidence_file):
    assert_created(
        client.post(EVIDENCE, json=_payload(evidence_file), headers=auth_headers("recorder")),
        "有权角色 recorder 登记证据",
    )


# --------------------------------------------------------------------------- #
# 审计：恰好一条，含操作者与目标实体
# --------------------------------------------------------------------------- #
def test_write_creates_exactly_one_audit_event_with_actor_and_target(
    client, auth_headers, evidence_file
):
    before = client.get(AUDIT, headers=auth_headers()).json()
    before_ids = {e["id"] for e in before}

    created = assert_created(
        client.post(EVIDENCE, json=_payload(evidence_file), headers=auth_headers("recorder", sub="7")),
        "登记证据",
    )
    new_evidence_id = created["id"]

    after = client.get(AUDIT, headers=auth_headers()).json()
    new_events = [e for e in after if e["id"] not in before_ids]

    assert len(new_events) == 1, f"一次写操作应恰好产生 1 条审计事件，实际={len(new_events)}"
    event = new_events[0]
    assert event["actor_id"] == 7, f"审计事件应记录操作者 id=7，实际={event.get('actor_id')}"
    assert event["entity_type"] == "EvidenceItem", (
        f"审计事件目标实体类型应为 EvidenceItem，实际={event.get('entity_type')!r}"
    )
    assert event["entity_id"] == new_evidence_id, (
        f"审计事件目标实体 id 应为新建证据 {new_evidence_id}，实际={event.get('entity_id')}"
    )
    assert event["event_type"] == "EvidenceItem.create", (
        f"审计事件类型应为 EvidenceItem.create，实际={event.get('event_type')!r}"
    )


def test_read_operation_creates_no_audit_event(client, auth_headers):
    """只读查询不应产生审计事件（审计仅覆盖写操作）。"""
    before = client.get(AUDIT, headers=auth_headers()).json()
    client.get(EVIDENCE, headers=auth_headers())
    after = client.get(AUDIT, headers=auth_headers()).json()
    assert len(after) == len(before), (
        f"只读操作不应新增审计事件，前={len(before)} 后={len(after)}"
    )
