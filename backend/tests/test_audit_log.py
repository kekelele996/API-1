"""写操作审计日志测试：审计事件应与写操作产生关联。"""
from tests.conftest import valid_evidence_payload


def test_write_creates_audit_event(client, evidence_file, admin_headers):
    """登记证据后应在 /api/audit-event 中产生关联审计记录。"""
    before = len(client.get("/api/audit-event").json())
    file_path, _, digest = evidence_file
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest),
                       headers=admin_headers)
    assert resp.status_code in (200, 201)
    evidence_id = resp.json()["id"]
    events = client.get("/api/audit-event").json()
    assert len(events) == before + 1
    latest = events[-1]
    assert latest["actor_id"] == 1
    assert latest["entity_id"] == evidence_id
    assert "evidence" in latest["entity_type"].lower()
    assert "create" in latest["event_type"].lower() or "register" in latest["event_type"].lower()


def test_seal_creates_audit_event(client, draft_evidence, admin_headers):
    """封存操作同样应产生审计记录（不依赖登记接口，独立报告）。"""
    before = len(client.get("/api/audit-event").json())
    resp = client.post(f"/api/evidence-item/{draft_evidence['id']}/seal",
                       headers=admin_headers)
    assert resp.status_code == 200
    events = client.get("/api/audit-event").json()
    assert len(events) == before + 1
    latest = events[-1]
    assert latest["actor_id"] == 1
    assert latest["entity_id"] == draft_evidence["id"]
    assert "seal" in latest["event_type"].lower()


def test_read_does_not_create_audit_event(client, admin_headers):
    """纯查询操作不应产生业务审计事件。"""
    before = len(client.get("/api/audit-event", headers=admin_headers).json())
    client.get("/api/evidence-item", headers=admin_headers)
    after = len(client.get("/api/audit-event", headers=admin_headers).json())
    assert after == before


def test_middleware_logs_request_to_console(client, capsys):
    """当前审计中间件行为：对每个请求打印 audit 日志。"""
    client.get("/api/evidence-item")
    out = capsys.readouterr().out
    assert "audit GET /api/evidence-item" in out
