import copy

from src.seed import seed


class TestSeedIsolation:
    def test_seed_unchanged_after_get_requests(self, client, admin_headers):
        snapshot = copy.deepcopy(seed)
        client.get("/api/evidence-item", headers=admin_headers)
        client.get("/api/preservation-record", headers=admin_headers)
        client.get("/api/custody-transfer", headers=admin_headers)
        client.get("/api/access-grant", headers=admin_headers)
        client.get("/api/audit-event", headers=admin_headers)
        assert seed == snapshot

    def test_seed_unchanged_after_health_check(self, client):
        snapshot = copy.deepcopy(seed)
        client.get("/health")
        assert seed == snapshot

    def test_seed_reset_between_tests_a(self, client, admin_headers):
        original_len = len(seed["evidenceItem"])
        seed["evidenceItem"].append({
            "id": 99999, "evidence_no": "TMP", "title": "tmp",
            "evidence_type": "OTHER", "source_desc": "", "file_path": "",
            "sha256_hash": "", "owner_id": 1, "status": "DRAFT"
        })
        assert len(seed["evidenceItem"]) == original_len + 1

    def test_seed_reset_between_tests_b(self, client, admin_headers):
        assert len(seed["evidenceItem"]) == 3

    def test_seed_ids_unique_per_entity(self):
        for key in seed:
            ids = [row["id"] for row in seed[key]]
            assert len(ids) == len(set(ids)), f"duplicate ids in {key}"
