"""JWT/RBAC 权限校验与写操作审计日志（契约见 ld-615.md 第 4 节）。

横切关注点契约：
1. JWT + RBAC（法务/保管员/审计员/只读访客），无凭证写操作 401，越权 403；
2. 审计日志强制写入：所有写操作必须产生可关联的 AuditEvent。
"""

WRITE_REQUESTS = [
    ("post", "/api/evidence", {"title": "x", "evidence_no": "n", "evidence_type": "EMAIL",
                               "source_desc": "s", "file_path": "f", "owner_id": 1}),
    ("post", "/api/evidence/1/seal", None),
    ("post", "/api/evidence/1/verify", None),
    ("post", "/api/custody-transfers", {"evidence_id": 1, "from_user_id": 1,
                                        "to_user_id": 2, "transfer_reason": "r"}),
]


def _do_write(client, method, url, payload, headers=None):
    return client.request(method, url, json=payload, headers=headers)


def test_write_without_token_rejected(client):
    """未携带任何凭证的写操作必须 401（错误码 AUTH_REQUIRED）。"""
    for method, url, payload in WRITE_REQUESTS:
        resp = _do_write(client, method, url, payload)
        assert resp.status_code == 401, (
            f"{method.upper()} {url} 无凭证应 401，实际 {resp.status_code}"
        )


def test_write_with_readonly_role_denied(client):
    """只读访客角色不得执行写操作，应 403（错误码 RBAC_DENIED）。"""
    for method, url, payload in WRITE_REQUESTS:
        resp = _do_write(client, method, url, payload, headers={"x-role": "viewer"})
        assert resp.status_code == 403, (
            f"{method.upper()} {url} 只读角色应 403，实际 {resp.status_code}"
        )


def test_rbac_allow_roles_denies_unknown_role():
    """rbac 中间件对不在允许列表中的角色应拒绝。"""
    from src.middlewares.rbac_middleware import allow_roles
    # 当前实现恒为 True，无法区分允许/拒绝角色，属权限校验缺失
    allowed = allow_roles("admin")
    denied = allow_roles("anonymous_hacker")
    assert allowed is not denied or denied in (False, None), (
        "allow_roles 对非法角色未做区分，RBAC 未生效"
    )


def test_audit_middleware_prints_log(client, capsys):
    client.get("/health")
    out = capsys.readouterr().out
    assert "audit" in out and "/health" in out


def test_register_creates_single_correlated_audit_event(client, evidence_file):
    """一次登记写操作必须且仅产生一条可关联到新证据的审计事件。"""
    before = client.get("/api/audit-event").json()
    resp = client.post("/api/evidence", json={
        "evidence_no": "EV-AUDIT-001", "title": "审计测试", "evidence_type": "EMAIL",
        "source_desc": "s", "file_path": evidence_file[0], "owner_id": 1,
    })
    assert resp.status_code in (200, 201), "前置写操作失败"
    new_id = resp.json()["id"]
    after = client.get("/api/audit-event").json()
    new_events = [e for e in after if e not in before]
    assert len(new_events) == 1, (
        f"一次写操作必须且仅产生一条审计事件，实际新增 {len(new_events)} 条"
    )
    event = new_events[0]
    assert event["entity_id"] == new_id, "审计事件必须可关联到新建证据"
    assert event["entity_type"] and event["event_type"], (
        "审计事件必须包含 entity_type 与 event_type"
    )


def test_seal_creates_single_correlated_audit_event(client, evidence_factory):
    """封存写操作必须且仅产生一条可关联审计事件。"""
    ev = evidence_factory(status="DRAFT")
    before = client.get("/api/audit-event").json()
    resp = client.post(f"/api/evidence/{ev.row['id']}/seal")
    assert resp.status_code == 200, "前置封存失败"
    after = client.get("/api/audit-event").json()
    new_events = [e for e in after if e not in before]
    assert len(new_events) == 1, (
        f"封存必须且仅产生一条审计事件，实际新增 {len(new_events)} 条"
    )
    assert new_events[0]["entity_id"] == ev.row["id"], "审计事件必须可关联到被封存证据"


def test_read_operations_do_not_create_audit_events(client):
    """读操作不得产生审计事件记录。"""
    before = client.get("/api/audit-event").json()
    client.get("/api/evidence-item")
    client.get("/api/custody-transfer")
    client.get("/health")
    after = client.get("/api/audit-event").json()
    assert len(after) == len(before), "读操作不得产生审计事件"
