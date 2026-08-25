"""主要查询接口的状态码与响应结构测试。"""
import pytest

LIST_ENDPOINTS = {
    "/api/evidence-item": {
        "id", "evidence_no", "title", "evidence_type", "source_desc",
        "file_path", "sha256_hash", "owner_id", "status",
    },
    "/api/preservation-record": {
        "id", "evidence_id", "action_type", "operator_id", "action_at",
        "hash_before", "hash_after", "note",
    },
    "/api/custody-transfer": {
        "id", "evidence_id", "from_user_id", "to_user_id",
        "transfer_reason", "transfer_status", "confirmed_at",
    },
    "/api/access-grant": {
        "id", "evidence_id", "grantee_id", "permission_scope",
        "expires_at", "grant_status", "granted_by",
    },
    "/api/audit-event": {
        "id", "actor_id", "entity_type", "entity_id", "event_type",
        "ip_address", "user_agent", "created_at",
    },
}


@pytest.mark.parametrize("endpoint", sorted(LIST_ENDPOINTS))
def test_list_endpoint_status_code(client, endpoint):
    resp = client.get(endpoint)
    assert resp.status_code == 200


@pytest.mark.parametrize("endpoint", sorted(LIST_ENDPOINTS))
def test_list_endpoint_response_structure(client, endpoint):
    resp = client.get(endpoint)
    body = resp.json()
    assert isinstance(body, list)
    assert len(body) == 3
    required = LIST_ENDPOINTS[endpoint]
    for item in body:
        assert required.issubset(set(item.keys())), f"{endpoint} 缺少字段: {required - set(item.keys())}"
        assert isinstance(item["id"], int)


def test_evidence_item_field_types(client):
    for item in client.get("/api/evidence-item").json():
        assert isinstance(item["evidence_no"], str)
        assert isinstance(item["title"], str)
        assert isinstance(item["sha256_hash"], str)
        assert isinstance(item["status"], str)


def test_unknown_route_returns_404(client):
    resp = client.get("/api/no-such-resource")
    assert resp.status_code == 404


# ---- 按 ID 查询（REST 规格要求，当前 API 未实现，以下测试会如实失败） ----

def test_get_evidence_item_by_id(client):
    resp = client.get("/api/evidence-item/1")
    assert resp.status_code == 200
    assert resp.json()["id"] == 1


def test_get_evidence_item_not_found(client):
    """不存在证据应返回 404 及 code/message 结构的错误体。"""
    resp = client.get("/api/evidence-item/99999")
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body and "message" in body


def test_get_evidence_item_invalid_id(client):
    """非数字 ID 应返回 400/422 参数校验错误。"""
    resp = client.get("/api/evidence-item/abc")
    assert resp.status_code in (400, 422)
