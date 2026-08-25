class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_response_body(self, client):
        data = client.get("/health").json()
        assert data == {"status": "ok", "service": "evidence-chain"}

    def test_health_content_type(self, client):
        resp = client.get("/health")
        assert "application/json" in resp.headers.get("content-type", "")

    def test_health_no_auth_required(self, client):
        assert client.get("/health").status_code == 200
