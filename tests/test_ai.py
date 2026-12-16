import ai


def test_backup_model_answers_when_main_is_busy(client, gemini):
    gemini["busy"] = ["main-model"]
    assert client.post("/chat", json={"message": "Hi"}).json()["model"] == ai.MODELS[1]


def test_clear_message_when_every_model_is_busy(client, gemini):
    gemini["busy"] = ai.MODELS
    response = client.post("/chat", json={"message": "Hi"})
    assert response.status_code == 503
    assert "limit" in response.json()["detail"]
