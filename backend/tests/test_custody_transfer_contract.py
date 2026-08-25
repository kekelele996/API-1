"""流转交接状态机契约测试：发起 / 确认 / 拒绝 / 仅允许合法转换。

TransferStatus = ["PENDING","ACCEPTED","REJECTED","CANCELLED"]（src/constants/transfer_status.py）

合法转换： PENDING -> ACCEPTED(confirm) | REJECTED(reject) | CANCELLED(cancel)
终态(ACCEPTED/REJECTED/CANCELLED) 不可再迁移 -> 结构化 409。

目标行为契约（全部经 API 入口驱动）：
- POST /api/custody-transfer                 发起，201，transfer_status=PENDING
- POST /api/custody-transfer/{id}/confirm    PENDING->ACCEPTED，200
- POST /api/custody-transfer/{id}/reject     PENDING->REJECTED，200
- 终态再 confirm/reject                       409（结构化错误）
- 对不存在交接操作                            404（结构化错误）
"""

import pytest

from tests.support import assert_created, assert_error_shape, assert_ok

pytestmark = pytest.mark.contract

BASE = "/api/custody-transfer"


def _initiate(client, auth_headers, **over):
    payload = {
        "evidence_id": 1,
        "from_user_id": 1,
        "to_user_id": 2,
        "transfer_reason": "移交至复核人",
    }
    payload.update(over)
    return assert_created(
        client.post(BASE, json=payload, headers=auth_headers("custodian")), "发起交接"
    )


def test_initiate_returns_pending(client, auth_headers):
    body = _initiate(client, auth_headers)
    assert body["transfer_status"] == "PENDING", (
        f"新发起交接应为 PENDING，实际={body['transfer_status']}"
    )


def test_confirm_pending_transitions_to_accepted(client, auth_headers):
    tid = _initiate(client, auth_headers)["id"]
    body = assert_ok(
        client.post(f"{BASE}/{tid}/confirm", headers=auth_headers("custodian")), "确认交接"
    )
    assert body["transfer_status"] == "ACCEPTED", (
        f"确认后应为 ACCEPTED，实际={body['transfer_status']}"
    )


def test_reject_pending_transitions_to_rejected(client, auth_headers):
    tid = _initiate(client, auth_headers)["id"]
    body = assert_ok(
        client.post(f"{BASE}/{tid}/reject", headers=auth_headers("custodian")), "拒绝交接"
    )
    assert body["transfer_status"] == "REJECTED", (
        f"拒绝后应为 REJECTED，实际={body['transfer_status']}"
    )


def test_confirm_after_accepted_is_illegal(client, auth_headers):
    tid = _initiate(client, auth_headers)["id"]
    assert_ok(client.post(f"{BASE}/{tid}/confirm", headers=auth_headers("custodian")), "首次确认")
    resp = client.post(f"{BASE}/{tid}/confirm", headers=auth_headers("custodian"))
    assert_error_shape(resp, 409, "对已 ACCEPTED 交接再次确认（非法转换）")


def test_reject_after_accepted_is_illegal(client, auth_headers):
    tid = _initiate(client, auth_headers)["id"]
    assert_ok(client.post(f"{BASE}/{tid}/confirm", headers=auth_headers("custodian")), "首次确认")
    resp = client.post(f"{BASE}/{tid}/reject", headers=auth_headers("custodian"))
    assert_error_shape(resp, 409, "对已 ACCEPTED 交接再拒绝（非法转换）")


def test_confirm_after_rejected_is_illegal(client, auth_headers):
    tid = _initiate(client, auth_headers)["id"]
    assert_ok(client.post(f"{BASE}/{tid}/reject", headers=auth_headers("custodian")), "首次拒绝")
    resp = client.post(f"{BASE}/{tid}/confirm", headers=auth_headers("custodian"))
    assert_error_shape(resp, 409, "对已 REJECTED 交接再确认（非法转换）")


def test_confirm_nonexistent_transfer_returns_structured_404(client, auth_headers):
    resp = client.post(f"{BASE}/999999/confirm", headers=auth_headers("custodian"))
    assert_error_shape(resp, 404, "确认不存在的交接")
