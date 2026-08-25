"""流转交接测试：发起、确认、拒绝、非法状态转换。

前置交接单直接注入内存 seed（PENDING/ACCEPTED/REJECTED），
不依赖发起接口，非法状态转换场景可独立报告。
"""


def initiate_transfer(client, evidence_id, headers, to_user_id=2):
    return client.post("/api/custody-transfer",
                       json={"evidence_id": evidence_id,
                             "to_user_id": to_user_id,
                             "transfer_reason": "案件移交"},
                       headers=headers)


# ---- 发起 ----

def test_initiate_transfer(client, sealed_evidence, admin_headers):
    resp = initiate_transfer(client, sealed_evidence["id"], admin_headers)
    assert resp.status_code in (200, 201)
    body = resp.json()
    assert body["evidence_id"] == sealed_evidence["id"]
    assert body["from_user_id"] == 1
    assert body["to_user_id"] == 2
    assert body["transfer_status"] == "PENDING"
    assert isinstance(body["id"], int)


def test_initiate_transfer_evidence_not_found(client, admin_headers):
    resp = initiate_transfer(client, 99999, admin_headers)
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body and "message" in body


# ---- 确认 ----

def test_confirm_transfer(client, sealed_evidence, seed_transfer, admin_headers):
    transfer = seed_transfer(sealed_evidence["id"], "PENDING")
    resp = client.post(f"/api/custody-transfer/{transfer['id']}/confirm",
                       headers=admin_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["transfer_status"] == "ACCEPTED"
    assert body["confirmed_at"] is not None


def test_confirm_already_accepted_is_illegal(client, sealed_evidence, seed_transfer, admin_headers):
    """ACCEPTED 后再次确认属于非法状态转换，应返回 409。"""
    transfer = seed_transfer(sealed_evidence["id"], "ACCEPTED")
    resp = client.post(f"/api/custody-transfer/{transfer['id']}/confirm",
                       headers=admin_headers)
    assert resp.status_code == 409
    body = resp.json()
    assert "code" in body and "message" in body


# ---- 拒绝 ----

def test_reject_transfer(client, sealed_evidence, seed_transfer, admin_headers):
    transfer = seed_transfer(sealed_evidence["id"], "PENDING")
    resp = client.post(f"/api/custody-transfer/{transfer['id']}/reject",
                       headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["transfer_status"] == "REJECTED"


def test_confirm_rejected_is_illegal(client, sealed_evidence, seed_transfer, admin_headers):
    """REJECTED 后再确认属于非法状态转换，应返回 409。"""
    transfer = seed_transfer(sealed_evidence["id"], "REJECTED")
    resp = client.post(f"/api/custody-transfer/{transfer['id']}/confirm",
                       headers=admin_headers)
    assert resp.status_code == 409
    body = resp.json()
    assert "code" in body and "message" in body


def test_reject_already_accepted_is_illegal(client, sealed_evidence, seed_transfer, admin_headers):
    """ACCEPTED 后再拒绝属于非法状态转换，应返回 409。"""
    transfer = seed_transfer(sealed_evidence["id"], "ACCEPTED")
    resp = client.post(f"/api/custody-transfer/{transfer['id']}/reject",
                       headers=admin_headers)
    assert resp.status_code == 409


def test_transfer_not_found(client, admin_headers):
    resp = client.post("/api/custody-transfer/99999/confirm", headers=admin_headers)
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body and "message" in body
