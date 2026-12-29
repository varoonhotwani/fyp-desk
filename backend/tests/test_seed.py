from app.seed import seed


def test_sample_data_loads_once(capsys, http):
    seed("a-demo-password")
    seed("a-demo-password")
    assert "already has users" in capsys.readouterr().out
    login = {"email": "coordinator@example.com", "password": "a-demo-password"}
    assert http.post("/api/auth/login", json=login).status_code == 200
