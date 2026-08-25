import hashlib
import os
import tempfile

import pytest


def _register_evidence(client, headers, file_content=b"contract evidence bytes",
                       evidence_no="EV-CONTRACT-001", title="Contract Evidence",
                       evidence_type="CONTRACT", source_desc="pytest source"):
    files = {"file": ("evidence.bin", file_content, "application/octet-stream")}
    data = {
        "evidence_no": evidence_no,
        "title": title,
        "evidence_type": evidence_type,
        "source_desc": source_desc,
    }
    return client.post("/api/evidence-item", headers=headers, files=files, data=data)


class TestEvidenceRegistrationContract:
    def test_register_returns_201(self, client, admin_headers, temp_storage_dir):
        resp = _register_evidence(client, admin_headers)
        assert resp.status_code == 201, (
            f"证据登记接口应返回 201 Created，实际返回 {resp.status_code}。"
            f"响应体: {resp.text[:300]}"
        )

    def test_register_response_contains_id(self, client, admin_headers):
        resp = _register_evidence(client, admin_headers)
        assert resp.status_code == 201
        body = resp.json()
        assert "id" in body, "登记响应必须包含服务端生成的 id"
        assert isinstance(body["id"], (int, float))

    def test_register_computes_sha256_hash(self, client, admin_headers):
        content = b"unique-content-for-sha256-" + os.urandom(8)
        expected_hash = hashlib.sha256(content).hexdigest()
        resp = _register_evidence(client, admin_headers, file_content=content)
        assert resp.status_code == 201
        body = resp.json()
        assert "sha256_hash" in body, "登记时必须由服务端计算 SHA-256 哈希"
        assert body["sha256_hash"] == expected_hash, (
            f"sha256_hash 应为上传内容的 SHA-256，期望 {expected_hash}，"
            f"实际 {body.get('sha256_hash')}"
        )

    def test_register_hash_is_64_hex_chars(self, client, admin_headers):
        resp = _register_evidence(client, admin_headers)
        assert resp.status_code == 201
        h = resp.json()["sha256_hash"]
        assert len(h) == 64, f"SHA-256 应为 64 位十六进制，实际长度 {len(h)}"
        int(h, 16)

    def test_register_default_status_is_draft(self, client, admin_headers):
        resp = _register_evidence(client, admin_headers)
        assert resp.status_code == 201
        assert resp.json()["status"] == "DRAFT", (
            "新登记证据初始状态必须为 DRAFT"
        )

    def test_register_records_owner_from_token(self, client, admin_headers, admin_token):
        from jose import jwt
        payload = jwt.decode(admin_token, "test-secret-key-for-evidence-chain",
                             algorithms=["HS256"])
        expected_owner = int(payload["sub"])
        resp = _register_evidence(client, admin_headers)
        assert resp.status_code == 201
        assert resp.json()["owner_id"] == expected_owner

    def test_register_persists_and_appears_in_list(self, client, admin_headers):
        before = len(client.get("/api/evidence-item", headers=admin_headers).json())
        resp = _register_evidence(client, admin_headers, evidence_no="EV-LIST-001")
        assert resp.status_code == 201
        new_id = resp.json()["id"]
        after_list = client.get("/api/evidence-item", headers=admin_headers).json()
        assert len(after_list) == before + 1, "登记后列表长度应增加 1"
        assert any(e["id"] == new_id for e in after_list), "新证据应出现在列表中"

    def test_register_duplicate_evidence_no_returns_409(self, client, admin_headers):
        r1 = _register_evidence(client, admin_headers, evidence_no="EV-DUP-001")
        assert r1.status_code == 201
        r2 = _register_evidence(client, admin_headers, evidence_no="EV-DUP-001")
        assert r2.status_code == 409, (
            f"重复 evidence_no 应返回 409 Conflict，实际 {r2.status_code}"
        )

    def test_register_missing_title_returns_422(self, client, admin_headers):
        files = {"file": ("e.bin", b"x", "application/octet-stream")}
        data = {"evidence_no": "EV-NO-TITLE", "evidence_type": "OTHER",
                "source_desc": ""}
        resp = client.post("/api/evidence-item", headers=admin_headers,
                           files=files, data=data)
        assert resp.status_code == 422

    def test_register_missing_file_returns_422(self, client, admin_headers):
        data = {"evidence_no": "EV-NO-FILE", "title": "no file",
                "evidence_type": "OTHER", "source_desc": ""}
        resp = client.post("/api/evidence-item", headers=admin_headers, data=data)
        assert resp.status_code == 422

    def test_register_invalid_evidence_type_returns_422(self, client, admin_headers):
        files = {"file": ("e.bin", b"x", "application/octet-stream")}
        data = {"evidence_no": "EV-BAD-TYPE", "title": "bad type",
                "evidence_type": "INVALID_TYPE", "source_desc": ""}
        resp = client.post("/api/evidence-item", headers=admin_headers,
                           files=files, data=data)
        assert resp.status_code == 422
