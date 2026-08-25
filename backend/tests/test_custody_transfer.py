"""流转交接：发起、确认、拒绝与非法状态转换（契约见 ld-615.md）。

已有状态的交接记录通过 transfer_factory 直接注入隔离 seed，
各状态转换场景不依赖发起接口，可独立运行。
"""


def _initiate(client, evidence_id=1, to_user_id=2):
    payload = {
        "evidence_id": evidence_id,
        "from_user_id": 1,
        "to_user_id": to_user_id,
        "transfer_reason": "pytest 交接",
    }
    return client.post("/api/custody-transfers", json=payload)


def _get_transfer_row(client, transfer_id):
    rows = client.get("/api/custody-transfer").json()
    return next((r for r in rows if r["id"] == transfer_id), None)


def test_initiate_transfer_success(client):
    resp = _initiate(client)
    assert resp.status_code in (200, 201), f"发起交接应成功，实际 {resp.status_code}"
    body = resp.json()
    assert body["transfer_status"] == "PENDING", "新交接应为 PENDING"
    assert body["evidence_id"] == 1
    assert body["id"], "响应应包含交接 id"


def test_initiate_transfer_nonexistent_evidence(client):
    resp = _initiate(client, evidence_id=999999)
    assert resp.status_code == 404, f"对不存在证据发起交接应 404，实际 {resp.status_code}"
    body = resp.json()
    assert "code" in body or "message" in body, (
        f"404 应返回结构化错误信息（code/message），实际 {body}"
    )


def test_confirm_pending_transfer(client, transfer_factory):
    transfer = transfer_factory(status="PENDING")
    resp = client.post(f"/api/custody-transfers/{transfer['id']}/confirm")
    assert resp.status_code == 200, f"确认交接应成功，实际 {resp.status_code}"
    body = resp.json()
    assert body["transfer_status"] == "ACCEPTED"
    assert body.get("confirmed_at"), "确认后必须记录 confirmed_at"
    assert _get_transfer_row(client, transfer["id"])["transfer_status"] == "ACCEPTED"


def test_reject_pending_transfer(client, transfer_factory):
    transfer = transfer_factory(status="PENDING")
    resp = client.post(f"/api/custody-transfers/{transfer['id']}/reject")
    assert resp.status_code == 200, f"拒绝交接应成功，实际 {resp.status_code}"
    assert resp.json()["transfer_status"] == "REJECTED"
    assert _get_transfer_row(client, transfer["id"])["transfer_status"] == "REJECTED"


def test_confirm_already_accepted_rejected(client, transfer_factory):
    """ACCEPTED -> confirm 属非法状态转换，必须拒绝且原状态不被改动。"""
    transfer = transfer_factory(status="ACCEPTED", confirmed_at="2026-08-01T09:00:00Z")
    resp = client.post(f"/api/custody-transfers/{transfer['id']}/confirm")
    assert resp.status_code in (400, 409), (
        f"已接受的交接再次确认应被拒绝，实际 {resp.status_code}"
    )
    row = _get_transfer_row(client, transfer["id"])
    assert row["transfer_status"] == "ACCEPTED", "非法转换不得改动原状态"
    assert row["confirmed_at"] == "2026-08-01T09:00:00Z", "非法转换不得改动确认时间"


def test_reject_already_accepted_rejected(client, transfer_factory):
    """ACCEPTED -> reject 属非法状态转换。"""
    transfer = transfer_factory(status="ACCEPTED", confirmed_at="2026-08-01T09:00:00Z")
    resp = client.post(f"/api/custody-transfers/{transfer['id']}/reject")
    assert resp.status_code in (400, 409), (
        f"已接受的交接再拒绝应被拒绝，实际 {resp.status_code}"
    )
    assert _get_transfer_row(client, transfer["id"])["transfer_status"] == "ACCEPTED"


def test_confirm_rejected_transfer_rejected(client, transfer_factory):
    """REJECTED -> confirm 属非法状态转换。"""
    transfer = transfer_factory(status="REJECTED")
    resp = client.post(f"/api/custody-transfers/{transfer['id']}/confirm")
    assert resp.status_code in (400, 409), (
        f"已拒绝的交接不能再确认，实际 {resp.status_code}"
    )
    assert _get_transfer_row(client, transfer["id"])["transfer_status"] == "REJECTED"


def test_confirm_nonexistent_transfer(client):
    resp = client.post("/api/custody-transfers/999999/confirm")
    assert resp.status_code == 404, f"确认不存在交接应 404，实际 {resp.status_code}"
    body = resp.json()
    assert "code" in body or "message" in body, (
        f"404 应返回结构化错误信息（code/message），实际 {body}"
    )
