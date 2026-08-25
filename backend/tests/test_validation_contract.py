"""参数校验 与 无效 ID 契约测试（要求结构化错误响应）。

目标行为契约：
- 登记缺少必填字段          -> 422，结构化错误(code=VALIDATION_FAILED)
- evidence_type 越界枚举    -> 422，结构化错误(code=VALIDATION_FAILED)
  EvidenceType 见 src/constants/evidence_type.py
- 非法 sha256_hash          -> 422，结构化错误(code=VALIDATION_FAILED)
- 路径 ID 非整数 (/abc)     -> 422（FastAPI 路径类型校验）
- 查询不存在资源 ID         -> 结构化 404

当前脚手架无写接口/单资源查询/校验，用例失败并明确指向缺失。
"""

import pytest

from tests.support import assert_error_shape, assert_structured_error

pytestmark = pytest.mark.contract

EVIDENCE = "/api/evidence-item"


def _full_payload(evidence_file, **over):
    _path, _content, digest = evidence_file
    payload = {
        "evidence_no": "EV-VAL-001",
        "title": "校验测试",
        "evidence_type": "CONTRACT",
        "source_desc": "test",
        "file_path": str(_path),
        "sha256_hash": digest,
        "owner_id": 1,
    }
    payload.update(over)
    return payload


def test_register_missing_required_fields_returns_structured_422(client, auth_headers):
    resp = client.post(EVIDENCE, json={"title": "只有标题"}, headers=auth_headers("recorder"))
    assert_structured_error(resp, 422, "VALIDATION_FAILED", "缺必填字段登记")


def test_register_invalid_evidence_type_returns_structured_422(
    client, auth_headers, evidence_file
):
    payload = _full_payload(evidence_file, evidence_type="NOT_A_VALID_TYPE")
    resp = client.post(EVIDENCE, json=payload, headers=auth_headers("recorder"))
    assert_structured_error(resp, 422, "VALIDATION_FAILED", "非法 evidence_type 登记")


def test_register_malformed_sha256_returns_structured_422(client, auth_headers, evidence_file):
    payload = _full_payload(evidence_file, sha256_hash="not-a-real-hash")
    resp = client.post(EVIDENCE, json=payload, headers=auth_headers("recorder"))
    assert_structured_error(resp, 422, "VALIDATION_FAILED", "非法 sha256_hash 登记")


def test_non_integer_path_id_returns_422(client, auth_headers):
    resp = client.get(f"{EVIDENCE}/not-an-int", headers=auth_headers())
    assert resp.status_code == 422, (
        f"非整数路径 ID 应返回 422，实际 {resp.status_code}；体={resp.text}"
    )


def test_get_nonexistent_id_returns_structured_404(client, auth_headers):
    resp = client.get(f"{EVIDENCE}/999999", headers=auth_headers())
    assert_error_shape(resp, 404, "查询不存在 ID")
