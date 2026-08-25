"""健康检查接口测试。"""


def test_health_status_code(client):
    resp = client.get("/health")
    assert resp.status_code == 200


def test_health_response_structure(client):
    resp = client.get("/health")
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "evidence-chain"
    assert set(body.keys()) == {"status", "service"}
