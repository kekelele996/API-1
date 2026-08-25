"""完整性校验契约测试：哈希未变化 / 文件被篡改 / 文件缺失，且校验不改变原始数据。

目标行为契约：
- POST /api/evidence-item/{id}/verify  重算文件 SHA-256 并与登记值比对，返回 200：
    - 一致           -> {"integrity": "INTACT",   "computed_sha256": <真实哈希>}
    - 不一致(被篡改) -> {"integrity": "TAMPERED", "computed_sha256": <当前文件哈希>}
    - 文件缺失       -> 结构化 404 错误
- 校验为只读操作：不得修改证据登记时的 sha256_hash（原始留证不可被覆盖）。

当前脚手架未实现 verify，用例失败并明确指向缺失入口。
"""

import hashlib

import pytest

from tests.support import assert_created, assert_error_shape, assert_ok, is_sha256_hex

pytestmark = pytest.mark.contract

BASE = "/api/evidence-item"


def _register_with_file(client, auth_headers, path, digest):
    payload = {
        "evidence_no": "EV-INTEGRITY",
        "title": "完整性测试证据",
        "evidence_type": "OTHER",
        "source_desc": "本地文件",
        "file_path": str(path),
        "sha256_hash": digest,
        "owner_id": 1,
    }
    return assert_created(
        client.post(BASE, json=payload, headers=auth_headers("recorder")), "登记证据"
    )["id"]


def test_verify_hash_unchanged_reports_intact(client, auth_headers, evidence_file):
    path, _content, digest = evidence_file
    eid = _register_with_file(client, auth_headers, path, digest)

    body = assert_ok(
        client.post(f"{BASE}/{eid}/verify", headers=auth_headers("custodian")), "校验完整性"
    )
    assert body["integrity"] == "INTACT", f"未篡改文件应报 INTACT，实际={body.get('integrity')!r}"
    assert body.get("computed_sha256") == digest, (
        f"校验应回报真实计算哈希={digest}，实际={body.get('computed_sha256')!r}"
    )


def test_verify_detects_tampered_file(client, auth_headers, evidence_file):
    path, _content, digest = evidence_file
    eid = _register_with_file(client, auth_headers, path, digest)

    tampered = b"tampered content -- integrity broken"
    path.write_bytes(tampered)
    tampered_digest = hashlib.sha256(tampered).hexdigest()

    body = assert_ok(
        client.post(f"{BASE}/{eid}/verify", headers=auth_headers("custodian")), "校验被篡改文件"
    )
    assert body["integrity"] == "TAMPERED", f"被篡改文件应报 TAMPERED，实际={body.get('integrity')!r}"
    assert body.get("computed_sha256") == tampered_digest, (
        f"校验应回报当前文件哈希={tampered_digest}，实际={body.get('computed_sha256')!r}"
    )


def test_verify_does_not_mutate_original_hash(client, auth_headers, evidence_file):
    """校验是只读操作：即使文件被篡改，登记时的原始 sha256_hash 不应被覆盖。"""
    path, _content, digest = evidence_file
    eid = _register_with_file(client, auth_headers, path, digest)

    path.write_bytes(b"tampered")
    client.post(f"{BASE}/{eid}/verify", headers=auth_headers("custodian"))

    body = assert_ok(client.get(f"{BASE}/{eid}", headers=auth_headers()), "校验后重新查询证据")
    assert body["sha256_hash"] == digest, (
        f"校验不得修改原始登记哈希；期望仍为={digest}，实际={body['sha256_hash']}"
    )
    assert is_sha256_hex(body["sha256_hash"])


def test_verify_missing_file_returns_structured_404(client, auth_headers, evidence_file):
    path, _content, digest = evidence_file
    eid = _register_with_file(client, auth_headers, path, digest)

    path.unlink()  # 文件缺失

    resp = client.post(f"{BASE}/{eid}/verify", headers=auth_headers("custodian"))
    assert_error_shape(resp, 404, "校验文件缺失的证据")
