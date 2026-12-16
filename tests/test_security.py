def send(client, address):
    return client.post("/chat", json={"message": "Hi"}, headers={"X-Forwarded-For": address}).status_code


def test_rate_limit_counts_each_visitor_separately(client):
    assert [send(client, "1.1.1.1") for _ in range(4)] == [200, 200, 200, 429]
    assert send(client, "2.2.2.2") == 200


def test_admin_needs_the_right_token(client):
    assert client.get("/admin/logs").status_code == 401
    assert client.get("/admin/logs", headers={"X-Admin-Token": "wrong"}).status_code == 401
    # The right token gets past security and reaches the (missing) database
    assert client.get("/admin/logs", headers={"X-Admin-Token": "test-token"}).status_code == 503
