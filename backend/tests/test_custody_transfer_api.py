class TestCustodyTransferInitiate:
    ENDPOINT = "/api/custody-transfer"

    def _register_evidence(self, client, headers, evidence_no):
        return client.post(
            "/api/evidence-item",
            headers=headers,
            files={"file": ("e.bin", b"transfer evidence", "application/octet-stream")},
            data={"evidence_no": evidence_no, "title": "Transfer Evidence",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )

    def test_initiate_transfer_returns_201(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-TR-INIT")
        assert reg.status_code == 201, f"前置：登记证据应返回 201，实际 {reg.status_code}"
        evidence_id = reg.json()["id"]

        resp = client.post(
            self.ENDPOINT,
            headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5,
                  "transfer_reason": "case handover"},
        )
        assert resp.status_code == 201, (
            f"发起流转应返回 201，实际 {resp.status_code}；{resp.text[:300]}"
        )

    def test_initiate_transfer_status_pending(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-TR-PENDING")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5, "transfer_reason": "handover"},
        )
        assert resp.status_code == 201
        assert resp.json()["transfer_status"] == "PENDING"

    def test_initiate_transfer_records_from_user(self, client, admin_headers, admin_token):
        from jose import jwt
        payload = jwt.decode(admin_token, "test-secret-key-for-evidence-chain",
                             algorithms=["HS256"])
        from_user = int(payload["sub"])

        reg = self._register_evidence(client, admin_headers, "EV-TR-FROM")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 9, "transfer_reason": "handover"},
        )
        assert resp.status_code == 201
        assert resp.json()["from_user_id"] == from_user

    def test_initiate_transfer_has_id(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-TR-ID")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5, "transfer_reason": "handover"},
        )
        assert resp.status_code == 201
        assert "id" in resp.json()

    def test_initiate_transfer_confirmed_at_empty(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-TR-CONFAT")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5, "transfer_reason": "handover"},
        )
        assert resp.status_code == 201
        assert resp.json().get("confirmed_at") in (None, "")

    def test_initiate_transfer_missing_to_user_returns_422(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-TR-NOTO")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        resp = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "transfer_reason": "handover"},
        )
        assert resp.status_code == 422

    def test_initiate_transfer_nonexistent_evidence_returns_404(self, client, admin_headers):
        resp = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": 999999, "to_user_id": 5, "transfer_reason": "handover"},
        )
        assert resp.status_code == 404, (
            f"对不存在的证据发起流转应返回 404，实际 {resp.status_code}"
        )


class TestCustodyTransferConfirm:
    ENDPOINT = "/api/custody-transfer"

    def _setup_transfer(self, client, admin_headers, evidence_no):
        reg = client.post(
            "/api/evidence-item", headers=admin_headers,
            files={"file": ("e.bin", b"transfer", "application/octet-stream")},
            data={"evidence_no": evidence_no, "title": "T",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )
        assert reg.status_code == 201, f"前置：登记证据应返回 201，实际 {reg.status_code}"
        evidence_id = reg.json()["id"]
        tr = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5, "transfer_reason": "handover"},
        )
        assert tr.status_code == 201, f"前置：发起流转应返回 201，实际 {tr.status_code}"
        return tr.json()["id"]

    def test_confirm_pending_returns_200(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-CONF")
        resp = client.post(f"{self.ENDPOINT}/{transfer_id}/confirm", headers=admin_headers)
        assert resp.status_code == 200, (
            f"确认 PENDING 流转应返回 200，实际 {resp.status_code}；{resp.text[:300]}"
        )

    def test_confirm_sets_status_accepted(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-CONF2")
        resp = client.post(f"{self.ENDPOINT}/{transfer_id}/confirm", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["transfer_status"] == "ACCEPTED"

    def test_confirm_sets_confirmed_at(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-CONF3")
        resp = client.post(f"{self.ENDPOINT}/{transfer_id}/confirm", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json().get("confirmed_at")

    def test_confirm_nonexistent_returns_404(self, client, admin_headers):
        resp = client.post(f"{self.ENDPOINT}/999999/confirm", headers=admin_headers)
        assert resp.status_code == 404

    def test_confirm_already_accepted_returns_409(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-DUPCONF")
        first = client.post(f"{self.ENDPOINT}/{transfer_id}/confirm", headers=admin_headers)
        assert first.status_code == 200
        second = client.post(f"{self.ENDPOINT}/{transfer_id}/confirm", headers=admin_headers)
        assert second.status_code == 409


class TestCustodyTransferReject:
    ENDPOINT = "/api/custody-transfer"

    def _setup_transfer(self, client, admin_headers, evidence_no):
        reg = client.post(
            "/api/evidence-item", headers=admin_headers,
            files={"file": ("e.bin", b"transfer", "application/octet-stream")},
            data={"evidence_no": evidence_no, "title": "T",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]
        tr = client.post(
            self.ENDPOINT, headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5, "transfer_reason": "handover"},
        )
        assert tr.status_code == 201
        return tr.json()["id"]

    def test_reject_pending_returns_200(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-REJ")
        resp = client.post(f"{self.ENDPOINT}/{transfer_id}/reject", headers=admin_headers)
        assert resp.status_code == 200, (
            f"拒绝 PENDING 流转应返回 200，实际 {resp.status_code}；{resp.text[:300]}"
        )

    def test_reject_sets_status_rejected(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-REJ2")
        resp = client.post(f"{self.ENDPOINT}/{transfer_id}/reject", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["transfer_status"] == "REJECTED"

    def test_reject_nonexistent_returns_404(self, client, admin_headers):
        resp = client.post(f"{self.ENDPOINT}/999999/reject", headers=admin_headers)
        assert resp.status_code == 404

    def test_confirm_after_reject_returns_409(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-REJCONF")
        reject = client.post(f"{self.ENDPOINT}/{transfer_id}/reject", headers=admin_headers)
        assert reject.status_code == 200
        confirm = client.post(f"{self.ENDPOINT}/{transfer_id}/confirm", headers=admin_headers)
        assert confirm.status_code == 409, (
            f"已 REJECTED 的流转不能再确认，应返回 409，实际 {confirm.status_code}"
        )

    def test_reject_already_rejected_returns_409(self, client, admin_headers):
        transfer_id = self._setup_transfer(client, admin_headers, "EV-TR-DUPREJ")
        first = client.post(f"{self.ENDPOINT}/{transfer_id}/reject", headers=admin_headers)
        assert first.status_code == 200
        second = client.post(f"{self.ENDPOINT}/{transfer_id}/reject", headers=admin_headers)
        assert second.status_code == 409
