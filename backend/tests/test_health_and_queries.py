"""健康检查与主要查询接口的状态码和响应结构。"""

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


def test_health_status_code_and_body(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "evidence-chain"


def test_health_only_accepts_get(client):
    resp = client.post("/health")
    assert resp.status_code == 405


def test_list_endpoints_return_200_and_list(client):
    for url in LIST_ENDPOINTS:
        resp = client.get(url)
        assert resp.status_code == 200, f"{url} 应返回 200，实际 {resp.status_code}"
        assert isinstance(resp.json(), list), f"{url} 响应应为数组"


def test_list_endpoints_response_structure(client):
    for url, required_fields in LIST_ENDPOINTS.items():
        rows = client.get(url).json()
        assert len(rows) >= 1, f"{url} 应返回种子数据"
        for row in rows:
            missing = required_fields - set(row.keys())
            assert not missing, f"{url} 记录缺少字段: {missing}"


def test_list_endpoints_match_seed_counts(client, seed_isolation):
    expected = {
        "/api/evidence-item": "evidenceItem",
        "/api/preservation-record": "preservationRecord",
        "/api/custody-transfer": "custodyTransfer",
        "/api/access-grant": "accessGrant",
        "/api/audit-event": "auditEvent",
    }
    for url, seed_key in expected.items():
        rows = client.get(url).json()
        assert len(rows) == len(seed_isolation[seed_key]), (
            f"{url} 数量应与种子数据一致"
        )


def test_evidence_item_status_values_valid(client):
    from src.constants.evidence_status import EvidenceStatus
    rows = client.get("/api/evidence-item").json()
    for row in rows:
        assert row["status"] in EvidenceStatus


def test_evidence_item_type_values_valid(client):
    from src.constants.evidence_type import EvidenceType
    rows = client.get("/api/evidence-item").json()
    for row in rows:
        assert row["evidence_type"] in EvidenceType
