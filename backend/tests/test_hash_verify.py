"""SHA-256 校验测试：哈希未变化 / 文件被篡改 / 文件缺失。

前置证据直接注入内存 seed（真实文件 + 真实哈希），不依赖登记接口，
使本场景失败可独立报告。
"""
import os


def test_verify_hash_unchanged(client, sealed_evidence, admin_headers):
    """文件未变化时校验应通过：match=True，且返回的哈希与登记值一致。"""
    resp = client.post(f"/api/evidence-item/{sealed_evidence['id']}/verify",
                       headers=admin_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["match"] is True
    assert body["sha256_hash"] == sealed_evidence["sha256_hash"]


def test_verify_hash_tampered(client, sealed_evidence, admin_headers):
    """文件被篡改后校验应明确失败：match=False 或返回 409，不得静默通过。"""
    with open(sealed_evidence["file_path"], "ab") as f:
        f.write(b"tampered-by-attacker")
    resp = client.post(f"/api/evidence-item/{sealed_evidence['id']}/verify",
                       headers=admin_headers)
    assert resp.status_code in (200, 409)
    if resp.status_code == 200:
        body = resp.json()
        assert body["match"] is False
        if "actual_hash" in body:
            assert body["actual_hash"] != sealed_evidence["sha256_hash"]


def test_verify_hash_file_missing(client, sealed_evidence, admin_headers):
    """证据文件缺失时必须返回结构化错误，不得判定为校验通过。"""
    os.remove(sealed_evidence["file_path"])
    resp = client.post(f"/api/evidence-item/{sealed_evidence['id']}/verify",
                       headers=admin_headers)
    assert resp.status_code in (400, 404, 409, 422, 500)
    body = resp.json()
    assert "code" in body and "message" in body
    assert resp.status_code != 200 or body.get("match") is not True


def test_verify_evidence_not_found(client, admin_headers):
    """校验不存在的证据应返回 404 及结构化错误体。"""
    resp = client.post("/api/evidence-item/99999/verify", headers=admin_headers)
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body and "message" in body
