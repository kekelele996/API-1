class TestEvidenceSealingContract:
    ENDPOINT = "/api/evidence-item"

    def _register_draft(self, client, headers, evidence_no):
        return client.post(
            self.ENDPOINT,
            headers=headers,
            files={"file": ("e.bin", b"seal-me", "application/octet-stream")},
            data={"evidence_no": evidence_no, "title": "Seal Test",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )

    def _seal(self, client, headers, evidence_id):
        return client.post(f"{self.ENDPOINT}/{evidence_id}/seal", headers=headers)

    def test_seal_draft_evidence_returns_200(self, client, admin_headers):
        reg = self._register_draft(client, admin_headers, "EV-SEAL-001")
        assert reg.status_code == 201, (
            f"前置条件：登记证据应返回 201，实际 {reg.status_code}"
        )
        evidence_id = reg.json()["id"]

        resp = self._seal(client, admin_headers, evidence_id)
        assert resp.status_code == 200, (
            f"封存 DRAFT 证据应返回 200，实际 {resp.status_code}；{resp.text[:300]}"
        )

    def test_seal_changes_status_to_sealed(self, client, admin_headers):
        reg = self._register_draft(client, admin_headers, "EV-SEAL-002")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = self._seal(client, admin_headers, evidence_id)
        assert resp.status_code == 200
        assert resp.json()["status"] == "SEALED"

    def test_seal_persists_status_in_list(self, client, admin_headers):
        reg = self._register_draft(client, admin_headers, "EV-SEAL-003")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        seal_resp = self._seal(client, admin_headers, evidence_id)
        assert seal_resp.status_code == 200

        lst = client.get(self.ENDPOINT, headers=admin_headers).json()
        sealed = next(e for e in lst if e["id"] == evidence_id)
        assert sealed["status"] == "SEALED"

    def test_duplicate_seal_returns_409(self, client, admin_headers):
        reg = self._register_draft(client, admin_headers, "EV-SEAL-DUP")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        first = self._seal(client, admin_headers, evidence_id)
        assert first.status_code == 200

        second = self._seal(client, admin_headers, evidence_id)
        assert second.status_code == 409, (
            f"重复封存已 SEALED 的证据应返回 409 Conflict，实际 {second.status_code}"
        )

    def test_seal_nonexistent_evidence_returns_404(self, client, admin_headers):
        resp = self._seal(client, admin_headers, 999999)
        assert resp.status_code == 404, (
            f"封存不存在的证据应返回 404，实际 {resp.status_code}"
        )

    def test_seal_requires_auth(self, client, no_auth_headers):
        resp = self._seal(client, no_auth_headers, 1)
        assert resp.status_code == 401, (
            f"封存操作必须要求认证，未携带 token 应返回 401，实际 {resp.status_code}"
        )
