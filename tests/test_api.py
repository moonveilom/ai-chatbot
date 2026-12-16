def test_server_is_up(client):
    assert client.get("/").json() == {"status": "ok"}


def test_health_reports_missing_database(client):
    assert client.get("/health").json()["database"] is False


def test_chat_answers(client):
    answer = client.post("/chat", json={"message": "Hi"}).json()
    assert answer["reply"] == "Salam!"
    assert answer["saved"] is False  # no database in tests, the reply still arrives


def test_empty_message_is_rejected(client):
    assert client.post("/chat", json={"message": ""}).status_code == 422
