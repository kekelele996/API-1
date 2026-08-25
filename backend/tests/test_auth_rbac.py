"""JWT 认证与 RBAC 权限校验测试。"""
from tests.conftest import make_token, valid_evidence_payload


def test_query_with_valid_token(client, admin_headers):
    resp = client.get("/api/evidence-item", headers=admin_headers)
    assert resp.status_code == 200


def test_write_without_token_rejected(client, evidence_file):
    file_path, _, digest = evidence_file
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest))
    assert resp.status_code == 401


def test_write_with_expired_token_rejected(client, evidence_file):
    file_path, _, digest = evidence_file
    headers = {"Authorization": f"Bearer {make_token(expired=True)}"}
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest),
                       headers=headers)
    assert resp.status_code == 401


def test_write_with_forged_token_rejected(client, evidence_file):
    file_path, _, digest = evidence_file
    headers = {"Authorization": "Bearer forged.token.value"}
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest),
                       headers=headers)
    assert resp.status_code == 401


def test_write_with_viewer_role_forbidden(client, evidence_file, viewer_headers):
    """RBAC：viewer 角色不应有写权限。"""
    file_path, _, digest = evidence_file
    resp = client.post("/api/evidence-item",
                       json=valid_evidence_payload(file_path, digest),
                       headers=viewer_headers)
    assert resp.status_code == 403
