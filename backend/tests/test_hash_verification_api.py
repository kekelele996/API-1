import os


class TestHashVerificationContract:
    ENDPOINT = "/api/evidence-item"

    def _register(self, client, headers, evidence_no, content=b"verify-me-content"):
        return client.post(
            self.ENDPOINT,
            headers=headers,
            files={"file": (f"{evidence_no}.bin", content, "application/octet-stream")},
            data={"evidence_no": evidence_no, "title": f"Verify {evidence_no}",
                  "evidence_type": "CONTRACT", "source_desc": "hash verification test"},
        )

    def test_verify_unchanged_file_returns_verified_true(self, client, admin_headers):
        reg = self._register(client, admin_headers, "EV-VERIFY-OK")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = client.get(f"{self.ENDPOINT}/{evidence_id}/verify",
                          headers=admin_headers)
        assert resp.status_code == 200, (
            f"哈希校验接口应返回 200，实际 {resp.status_code}；{resp.text[:300]}"
        )
        body = resp.json()
        assert body.get("verified") is True, (
            f"文件未被篡改时 verified 应为 true，实际: {body}"
        )

    def test_verify_unchanged_returns_stored_hash(self, client, admin_headers):
        reg = self._register(client, admin_headers, "EV-VERIFY-HASH")
        assert reg.status_code == 201
        stored_hash = reg.json()["sha256_hash"]
        evidence_id = reg.json()["id"]

        resp = client.get(f"{self.ENDPOINT}/{evidence_id}/verify",
                          headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("current_hash") == stored_hash, (
            "未篡改时 current_hash 应与登记时存储的 sha256_hash 一致"
        )

    def test_verify_tampered_file_returns_verified_false(self, client, admin_headers):
        reg = self._register(client, admin_headers, "EV-VERIFY-TAMPER")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]
        file_path = reg.json().get("file_path", "")

        assert file_path, "登记响应必须返回 file_path 才能进行篡改测试"
        assert os.path.exists(file_path), (
            f"登记后文件应存在于服务端，路径 {file_path} 不存在"
        )
        with open(file_path, "ab") as f:
            f.write(b"TAMPERED")

        resp = client.get(f"{self.ENDPOINT}/{evidence_id}/verify",
                          headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("verified") is False, (
            f"文件被篡改后 verified 应为 false，实际: {body}"
        )
        assert body.get("reason") == "TAMPERED", (
            f"篡改原因应为 TAMPERED，实际: {body.get('reason')}"
        )
        assert body.get("current_hash") != reg.json()["sha256_hash"], (
            "篡改后 current_hash 必须不同于存储的哈希"
        )

    def test_verify_single_byte_flip_detected(self, client, admin_headers):
        reg = self._register(client, admin_headers, "EV-VERIFY-BYTE",
                             content=b"A" * 100)
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]
        file_path = reg.json()["file_path"]

        with open(file_path, "r+b") as f:
            f.seek(0)
            first_byte = f.read(1)
            f.seek(0)
            f.write(bytes([first_byte[0] ^ 0xFF]))

        resp = client.get(f"{self.ENDPOINT}/{evidence_id}/verify",
                          headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json().get("verified") is False
        assert resp.json().get("reason") == "TAMPERED"

    def test_verify_missing_file_returns_file_missing(self, client, admin_headers):
        reg = self._register(client, admin_headers, "EV-VERIFY-MISSING")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]
        file_path = reg.json()["file_path"]

        assert os.path.exists(file_path)
        os.unlink(file_path)

        resp = client.get(f"{self.ENDPOINT}/{evidence_id}/verify",
                          headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("verified") is False, (
            f"文件缺失时 verified 应为 false，实际: {body}"
        )
        assert body.get("reason") == "FILE_MISSING", (
            f"文件缺失原因应为 FILE_MISSING，实际: {body.get('reason')}"
        )
        assert body.get("current_hash") is None

    def test_verify_nonexistent_evidence_returns_404(self, client, admin_headers):
        resp = client.get(f"{self.ENDPOINT}/999999/verify",
                          headers=admin_headers)
        assert resp.status_code == 404, (
            f"校验不存在的证据应返回 404，实际 {resp.status_code}"
        )

    def test_verify_requires_auth(self, client, no_auth_headers):
        resp = client.get(f"{self.ENDPOINT}/1/verify", headers=no_auth_headers)
        assert resp.status_code == 401, (
            f"哈希校验必须要求认证，实际 {resp.status_code}"
        )
