"""证据登记 / 真实 SHA-256 / 封存（含前后哈希留痕） 契约测试。

目标行为契约（均从 API 入口驱动）：
- POST /api/evidence-item                登记：返回 201，status=DRAFT，服务端保存的 sha256_hash
                                          等于对 file_path 内容计算出的真实 SHA-256。
- GET  /api/evidence-item/{id}           单条查询：存在 200，不存在 404（结构化错误）。
- POST /api/evidence-item/{id}/seal      封存：DRAFT -> SEALED，返回 200；同时在
                                          /api/preservation-record 生成一条封存记录，
                                          其 hash_before/hash_after 记录封存前后的真实哈希。
- 重复封存已 SEALED 证据                 返回 409（结构化错误）。

当前脚手架未实现写接口，这些用例会失败；失败信息经 support.assert_* 明确指向缺失入口。
"""

import pytest

from tests.support import (
    assert_created,
    assert_error_shape,
    assert_ok,
    is_sha256_hex,
)

pytestmark = pytest.mark.contract

BASE = "/api/evidence-item"
PRESERVATION = "/api/preservation-record"


def _register_real_file(client, auth_headers, evidence_file, **over):
    """用磁盘真实文件登记证据，sha256_hash 传入该文件的真实摘要。返回创建后的记录。"""
    path, _content, digest = evidence_file
    payload = {
        "evidence_no": "EV-REG-001",
        "title": "合同扫描件",
        "evidence_type": "CONTRACT",
        "source_desc": "对方邮件附件",
        "file_path": str(path),
        "sha256_hash": digest,
        "owner_id": 1,
    }
    payload.update(over)
    resp = client.post(BASE, json=payload, headers=auth_headers("recorder"))
    return resp


# --------------------------------------------------------------------------- #
# 登记：状态 + 真实 SHA-256
# --------------------------------------------------------------------------- #
def test_register_returns_draft_status(client, auth_headers, evidence_file):
    body = assert_created(_register_real_file(client, auth_headers, evidence_file), "登记证据")
    assert body["status"] == "DRAFT", f"新登记证据初始状态应为 DRAFT，实际={body['status']}"


def test_register_persists_real_sha256_of_file(client, auth_headers, evidence_file):
    """登记后保存的 sha256_hash 必须是文件内容的真实 SHA-256（64 位十六进制且与本地计算一致）。"""
    _path, _content, digest = evidence_file
    body = assert_created(_register_real_file(client, auth_headers, evidence_file), "登记证据")
    saved = body["sha256_hash"]
    assert is_sha256_hex(saved), f"保存的哈希应为 64 位十六进制，实际={saved!r}"
    assert saved == digest, f"保存的哈希应等于文件真实 SHA-256={digest}，实际={saved}"


def test_get_existing_evidence_returns_record(client, auth_headers):
    body = assert_ok(client.get(f"{BASE}/1", headers=auth_headers()), "查询已存在证据 id=1")
    assert body["id"] == 1


def test_get_nonexistent_evidence_returns_structured_404(client, auth_headers):
    resp = client.get(f"{BASE}/999999", headers=auth_headers())
    assert_error_shape(resp, 404, "查询不存在证据")


# --------------------------------------------------------------------------- #
# 封存：状态迁移 + 前后哈希留痕
# --------------------------------------------------------------------------- #
def test_seal_transitions_draft_to_sealed(client, auth_headers, evidence_file):
    eid = assert_created(_register_real_file(client, auth_headers, evidence_file), "登记证据")["id"]
    body = assert_ok(
        client.post(f"{BASE}/{eid}/seal", headers=auth_headers("custodian")), "封存证据"
    )
    assert body["status"] == "SEALED", f"封存后状态应为 SEALED，实际={body['status']}"


def test_seal_creates_preservation_record_with_before_after_hash(
    client, auth_headers, evidence_file
):
    """封存应在 preservation-record 中留痕，且 hash_after 等于文件真实 SHA-256。"""
    _path, _content, digest = evidence_file
    created = assert_created(_register_real_file(client, auth_headers, evidence_file), "登记证据")
    eid = created["id"]

    before = client.get(PRESERVATION, headers=auth_headers()).json()
    assert_ok(client.post(f"{BASE}/{eid}/seal", headers=auth_headers("custodian")), "封存证据")
    after = client.get(PRESERVATION, headers=auth_headers()).json()

    added = [r for r in after if r not in before and r.get("evidence_id") == eid]
    assert len(added) == 1, f"封存应恰好新增 1 条保全记录，实际新增={len(added)}"
    record = added[0]
    assert is_sha256_hex(record["hash_after"]), (
        f"保全记录 hash_after 应为真实 SHA-256，实际={record['hash_after']!r}"
    )
    assert record["hash_after"] == digest, (
        f"保全记录 hash_after 应等于文件真实哈希={digest}，实际={record['hash_after']}"
    )


def test_double_seal_returns_structured_409(client, auth_headers, evidence_file):
    eid = assert_created(_register_real_file(client, auth_headers, evidence_file), "登记证据")["id"]
    assert_ok(client.post(f"{BASE}/{eid}/seal", headers=auth_headers("custodian")), "首次封存")
    resp = client.post(f"{BASE}/{eid}/seal", headers=auth_headers("custodian"))
    assert_error_shape(resp, 409, "重复封存已 SEALED 证据")


def test_seal_nonexistent_evidence_returns_structured_404(client, auth_headers):
    resp = client.post(f"{BASE}/999999/seal", headers=auth_headers("custodian"))
    assert_error_shape(resp, 404, "封存不存在证据")
