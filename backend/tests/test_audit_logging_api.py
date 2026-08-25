class TestWriteOperationAuditLog:
    AUDIT_ENDPOINT = "/api/audit-event"

    def _register_evidence(self, client, headers, evidence_no="EV-AUDIT"):
        return client.post(
            "/api/evidence-item",
            headers=headers,
            files={"file": ("e.bin", b"audit content", "application/octet-stream")},
            data={"evidence_no": evidence_no, "title": "Audit Test",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )

    def test_evidence_registration_creates_audit_event(self, client, admin_headers):
        before = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        reg = self._register_evidence(client, admin_headers, "EV-AUDIT-REG")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        after = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        new_events = [e for e in after if e not in before]
        assert len(new_events) >= 1, (
            "登记证据后必须产生至少一条审计事件"
        )
        event = new_events[-1]
        assert event["entity_type"] == "EvidenceItem", (
            f"审计事件 entity_type 应为 EvidenceItem，实际 {event.get('entity_type')}"
        )
        assert event["entity_id"] == evidence_id, (
            f"审计事件 entity_id 应为 {evidence_id}，实际 {event.get('entity_id')}"
        )
        assert event["event_type"] == "EvidenceItem.create", (
            f"审计事件 event_type 应为 EvidenceItem.create，实际 {event.get('event_type')}"
        )

    def test_audit_event_records_actor_from_token(self, client, admin_headers, admin_token):
        from jose import jwt
        payload = jwt.decode(admin_token, "test-secret-key-for-evidence-chain",
                             algorithms=["HS256"])
        actor_id = int(payload["sub"])

        reg = self._register_evidence(client, admin_headers, "EV-AUDIT-ACTOR")
        assert reg.status_code == 201, (
            f"前置：登记证据应返回 201，实际 {reg.status_code}；{reg.text[:300]}"
        )

        events = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        create_events = [e for e in events if e.get("event_type") == "EvidenceItem.create"]
        assert create_events, "未找到 EvidenceItem.create 审计事件"
        assert create_events[-1]["actor_id"] == actor_id, (
            f"审计事件 actor_id 应为 token 中的 {actor_id}，"
            f"实际 {create_events[-1].get('actor_id')}"
        )

    def test_audit_event_records_ip_address(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-AUDIT-IP")
        assert reg.status_code == 201, (
            f"前置：登记证据应返回 201，实际 {reg.status_code}；{reg.text[:300]}"
        )
        events = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        create_events = [e for e in events if e.get("event_type") == "EvidenceItem.create"]
        assert create_events
        assert create_events[-1].get("ip_address"), "审计事件必须记录 ip_address"

    def test_audit_event_records_user_agent(self, client, admin_headers):
        custom_ua = {"User-Agent": "pytest-audit-agent/1.0"}
        headers = {**admin_headers, **custom_ua}
        reg = self._register_evidence(client, headers, "EV-AUDIT-UA")
        assert reg.status_code == 201, (
            f"前置：登记证据应返回 201，实际 {reg.status_code}；{reg.text[:300]}"
        )
        events = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        create_events = [e for e in events if e.get("event_type") == "EvidenceItem.create"]
        assert create_events
        assert create_events[-1].get("user_agent") == "pytest-audit-agent/1.0", (
            "审计事件应记录请求的 User-Agent"
        )

    def test_audit_event_has_timestamp(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-AUDIT-TS")
        assert reg.status_code == 201, (
            f"前置：登记证据应返回 201，实际 {reg.status_code}；{reg.text[:300]}"
        )
        events = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        create_events = [e for e in events if e.get("event_type") == "EvidenceItem.create"]
        assert create_events
        assert create_events[-1].get("created_at"), "审计事件必须包含 created_at"

    def test_sealing_creates_audit_event(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-AUDIT-SEAL")
        assert reg.status_code == 201
        evidence_id = reg.json()["id"]

        before = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        seal_resp = client.post(
            f"/api/evidence-item/{evidence_id}/seal", headers=admin_headers
        )
        assert seal_resp.status_code == 200

        after = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        new_events = [e for e in after if e not in before]
        assert len(new_events) >= 1, "封存操作必须产生审计事件"
        event = new_events[-1]
        assert event["event_type"] == "EvidenceItem.status", (
            f"封存审计 event_type 应为 EvidenceItem.status，实际 {event.get('event_type')}"
        )
        assert event["entity_id"] == evidence_id

    def test_transfer_initiation_creates_audit_event(self, client, admin_headers):
        reg = self._register_evidence(client, admin_headers, "EV-AUDIT-TRANSFER")
        assert reg.status_code == 201, (
            f"前置：登记证据应返回 201，实际 {reg.status_code}；{reg.text[:300]}"
        )
        evidence_id = reg.json()["id"]

        before = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        tr = client.post(
            "/api/custody-transfer",
            headers=admin_headers,
            json={"evidence_id": evidence_id, "to_user_id": 5,
                  "transfer_reason": "audit test"},
        )
        assert tr.status_code == 201

        after = client.get(self.AUDIT_ENDPOINT, headers=admin_headers).json()
        new_events = [e for e in after if e not in before]
        assert len(new_events) >= 1, "发起流转必须产生审计事件"
        event = new_events[-1]
        assert event["entity_type"] == "CustodyTransfer", (
            f"流转审计 entity_type 应为 CustodyTransfer，实际 {event.get('entity_type')}"
        )
        assert event["event_type"] == "CustodyTransfer.create"

    def test_unauthorized_write_does_not_create_audit(self, client):
        before = client.get("/api/audit-event").json()
        client.post(
            "/api/evidence-item",
            files={"file": ("e.bin", b"x", "application/octet-stream")},
            data={"evidence_no": "EV-NOAUTH-AUDIT", "title": "T",
                  "evidence_type": "OTHER", "source_desc": ""},
        )
        after = client.get("/api/audit-event").json()
        assert len(after) == len(before), (
            "未认证的写请求不应产生审计事件"
        )
