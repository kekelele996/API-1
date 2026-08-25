"""健康检查与主要查询接口：状态码与响应结构。

这些用例针对 **当前已实现** 的行为，预期全部通过。
覆盖：/health、五个 GET 列表接口的状态码、响应体类型与字段结构。
"""

import pytest

pytestmark = pytest.mark.existing


# 每个列表接口 -> 期望每条记录必须包含的字段集合（来自 src/models/*.py）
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


def test_health_status_and_body(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"status": "ok", "service": "evidence-chain"}


@pytest.mark.parametrize("path", sorted(LIST_ENDPOINTS))
def test_list_endpoint_status_code(client, path):
    resp = client.get(path)
    assert resp.status_code == 200


@pytest.mark.parametrize("path", sorted(LIST_ENDPOINTS))
def test_list_endpoint_returns_json_array(client, path):
    resp = client.get(path)
    body = resp.json()
    assert isinstance(body, list), f"{path} 应返回 JSON 数组"
    assert len(body) >= 1, f"{path} 应至少返回一条种子数据"


@pytest.mark.parametrize("path,required_fields", sorted(LIST_ENDPOINTS.items()))
def test_list_item_structure(client, path, required_fields):
    resp = client.get(path)
    for item in resp.json():
        assert isinstance(item, dict)
        missing = required_fields - set(item.keys())
        assert not missing, f"{path} 记录缺少字段: {missing}"


def test_list_ids_are_unique(client):
    """每个集合内的 id 应唯一。"""
    for path in LIST_ENDPOINTS:
        ids = [row["id"] for row in client.get(path).json()]
        assert len(ids) == len(set(ids)), f"{path} 存在重复 id"


def test_unknown_route_returns_404(client):
    assert client.get("/api/does-not-exist").status_code == 404
