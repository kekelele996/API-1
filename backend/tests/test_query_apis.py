from src.seed import seed


class TestEvidenceItemQuery:
    ENDPOINT = "/api/evidence-item"

    def test_list_returns_200(self, client, admin_headers):
        resp = client.get(self.ENDPOINT, headers=admin_headers)
        assert resp.status_code == 200

    def test_list_returns_json_array(self, client, admin_headers):
        data = client.get(self.ENDPOINT, headers=admin_headers).json()
        assert isinstance(data, list)
        assert len(data) == len(seed["evidenceItem"])

    def test_list_item_schema(self, client, admin_headers):
        item = client.get(self.ENDPOINT, headers=admin_headers).json()[0]
        assert set(item.keys()) == {
            "id", "evidence_no", "title", "evidence_type",
            "source_desc", "file_path", "sha256_hash", "owner_id", "status"
        }

    def test_list_item_field_types(self, client, admin_headers):
        item = client.get(self.ENDPOINT, headers=admin_headers).json()[0]
        assert isinstance(item["id"], (int, float))
        assert isinstance(item["evidence_no"], str) and item["evidence_no"]
        assert isinstance(item["title"], str) and item["title"]
        assert isinstance(item["evidence_type"], str)
        assert isinstance(item["source_desc"], str)
        assert isinstance(item["file_path"], str)
        assert isinstance(item["sha256_hash"], str)
        assert isinstance(item["owner_id"], (int, float))
        assert isinstance(item["status"], str)


class TestPreservationRecordQuery:
    ENDPOINT = "/api/preservation-record"

    def test_list_returns_200(self, client, admin_headers):
        assert client.get(self.ENDPOINT, headers=admin_headers).status_code == 200

    def test_list_item_schema(self, client, admin_headers):
        item = client.get(self.ENDPOINT, headers=admin_headers).json()[0]
        assert set(item.keys()) == {
            "id", "evidence_id", "action_type", "operator_id",
            "action_at", "hash_before", "hash_after", "note"
        }


class TestCustodyTransferQuery:
    ENDPOINT = "/api/custody-transfer"

    def test_list_returns_200(self, client, admin_headers):
        assert client.get(self.ENDPOINT, headers=admin_headers).status_code == 200

    def test_list_item_schema(self, client, admin_headers):
        item = client.get(self.ENDPOINT, headers=admin_headers).json()[0]
        assert set(item.keys()) == {
            "id", "evidence_id", "from_user_id", "to_user_id",
            "transfer_reason", "transfer_status", "confirmed_at"
        }


class TestAccessGrantQuery:
    ENDPOINT = "/api/access-grant"

    def test_list_returns_200(self, client, admin_headers):
        assert client.get(self.ENDPOINT, headers=admin_headers).status_code == 200

    def test_list_item_schema(self, client, admin_headers):
        item = client.get(self.ENDPOINT, headers=admin_headers).json()[0]
        assert set(item.keys()) == {
            "id", "evidence_id", "grantee_id", "permission_scope",
            "expires_at", "grant_status", "granted_by"
        }


class TestAuditEventQuery:
    ENDPOINT = "/api/audit-event"

    def test_list_returns_200(self, client, admin_headers):
        assert client.get(self.ENDPOINT, headers=admin_headers).status_code == 200

    def test_list_item_schema(self, client, admin_headers):
        item = client.get(self.ENDPOINT, headers=admin_headers).json()[0]
        assert set(item.keys()) == {
            "id", "actor_id", "entity_type", "entity_id",
            "event_type", "ip_address", "user_agent", "created_at"
        }

    def test_list_item_timestamps_are_iso8601(self, client, admin_headers):
        for item in client.get(self.ENDPOINT, headers=admin_headers).json():
            assert "T" in item["created_at"]
