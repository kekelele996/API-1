class TestJWTAuthOnWriteEndpoints:
    def test_register_without_token_returns_401(self, client):
        resp = client.post(
            "/api/evidence-item",
            files={"file": ("e.bin", b"x", "application/octet-stream")},
            data={"evidence_no": "EV-NOAUTH", "title": "T",
                  "evidence_type": "OTHER", "source_desc": ""},
        )
        assert resp.status_code == 401, (
            f"写操作未携带 JWT 应返回 401 Unauthorized，实际 {resp.status_code}"
        )

    def test_seal_without_token_returns_401(self, client):
        resp = client.post("/api/evidence-item/1/seal")
        assert resp.status_code == 401, (
            f"封存未携带 token 应返回 401，实际 {resp.status_code}"
        )

    def test_transfer_without_token_returns_401(self, client):
        resp = client.post(
            "/api/custody-transfer",
            json={"evidence_id": 1, "to_user_id": 2, "transfer_reason": "x"},
        )
        assert resp.status_code == 401

    def test_register_with_expired_token_returns_401(self, client, expired_token):
        headers = {"Authorization": f"Bearer {expired_token}"}
        resp = client.post(
            "/api/evidence-item",
            headers=headers,
            files={"file": ("e.bin", b"x", "application/octet-stream")},
            data={"evidence_no": "EV-EXPIRED", "title": "T",
                  "evidence_type": "OTHER", "source_desc": ""},
        )
        assert resp.status_code == 401, (
            f"过期 JWT 应返回 401，实际 {resp.status_code}"
        )

    def test_register_with_tampered_token_returns_401(self, client, tampered_token):
        headers = {"Authorization": f"Bearer {tampered_token}"}
        resp = client.post(
            "/api/evidence-item",
            headers=headers,
            files={"file": ("e.bin", b"x", "application/octet-stream")},
            data={"evidence_no": "EV-TAMPERED", "title": "T",
                  "evidence_type": "OTHER", "source_desc": ""},
        )
        assert resp.status_code == 401, (
            f"篡改的 JWT 应返回 401，实际 {resp.status_code}"
        )

    def test_register_with_malformed_auth_header_returns_401(self, client):
        headers = {"Authorization": "NotBearer abc123"}
        resp = client.post(
            "/api/evidence-item",
            headers=headers,
            files={"file": ("e.bin", b"x", "application/octet-stream")},
            data={"evidence_no": "EV-MALFORMED", "title": "T",
                  "evidence_type": "OTHER", "source_desc": ""},
        )
        assert resp.status_code == 401

    def test_verify_without_token_returns_401(self, client):
        resp = client.get("/api/evidence-item/1/verify")
        assert resp.status_code == 401


class TestRBACOnWriteEndpoints:
    def test_admin_can_register_evidence(self, client, admin_headers):
        resp = client.post(
            "/api/evidence-item",
            headers=admin_headers,
            files={"file": ("e.bin", b"admin content", "application/octet-stream")},
            data={"evidence_no": "EV-RBAC-ADMIN", "title": "Admin",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )
        assert resp.status_code == 201, (
            f"admin 角色应能登记证据（期望 201），实际 {resp.status_code}；{resp.text[:200]}"
        )

    def test_viewer_cannot_register_evidence(self, client, viewer_headers):
        resp = client.post(
            "/api/evidence-item",
            headers=viewer_headers,
            files={"file": ("e.bin", b"viewer content", "application/octet-stream")},
            data={"evidence_no": "EV-RBAC-VIEWER", "title": "Viewer",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )
        assert resp.status_code == 403, (
            f"viewer 角色不应能登记证据，应返回 403 Forbidden，实际 {resp.status_code}"
        )

    def test_viewer_cannot_seal_evidence(self, client, viewer_headers):
        resp = client.post("/api/evidence-item/1/seal", headers=viewer_headers)
        assert resp.status_code == 403, (
            f"viewer 不应能封存证据，应返回 403，实际 {resp.status_code}"
        )

    def test_viewer_cannot_initiate_transfer(self, client, viewer_headers):
        resp = client.post(
            "/api/custody-transfer",
            headers=viewer_headers,
            json={"evidence_id": 1, "to_user_id": 2, "transfer_reason": "x"},
        )
        assert resp.status_code == 403

    def test_viewer_can_query_evidence(self, client, viewer_headers):
        resp = client.get("/api/evidence-item", headers=viewer_headers)
        assert resp.status_code == 200, (
            "viewer 应有查询权限，GET 列表应返回 200"
        )

    def test_user_role_permissions_boundary(self, client, user_headers):
        resp = client.post(
            "/api/evidence-item",
            headers=user_headers,
            files={"file": ("e.bin", b"user content", "application/octet-stream")},
            data={"evidence_no": "EV-RBAC-USER", "title": "User",
                  "evidence_type": "CONTRACT", "source_desc": ""},
        )
        assert resp.status_code == 201, (
            f"user 角色应能登记自己的证据（期望 201），实际 {resp.status_code}；{resp.text[:200]}"
        )
