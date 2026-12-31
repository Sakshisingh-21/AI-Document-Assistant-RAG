from starlette.testclient import TestClient


def test_accounts(tmp_path, monkeypatch):
    import run_offline as server
    from app.auth import Workspaces, COOKIE
    import sqlite3

    store = Workspaces(tmp_path, sqlite3.connect)
    monkeypatch.setattr(server, "store", store)
    monkeypatch.setattr(server.app, "middleware_stack", None)
    monkeypatch.setitem(server.app.user_middleware[1].kwargs, "store", store)
    c = TestClient(server.app, base_url="http://127.0.0.1", headers={"x-documind": "1"})
    docs = "/api/documents"
    credentials = {"email": "reader@example.com", "password": "sample password 123"}
    assert c.get(docs).status_code == 401
    assert c.post("/api/auth/signup", json=dict(credentials, password="short")).status_code == 400
    r = c.post("/api/auth/signup", json=credentials)
    assert r.status_code == 200 and "HttpOnly" in r.headers["set-cookie"]
    assert c.post("/api/auth/signup", json=credentials).status_code == 409
    pdf = (server.root / "examples/Kestrel.pdf").read_bytes()
    assert c.post(docs+"?filename=Kestrel.pdf", content=pdf).json()["id"] == 1
    assert "CL-52" in c.post(docs+"/1/ask", json={"question":"What is the Cedar library archive code?"}).text
    token = c.cookies[COOKIE]
    assert c.post("/api/auth/logout").status_code == 200
    assert c.get(docs, headers={"cookie": COOKIE+"="+token}).status_code == 401
    assert c.post("/api/auth/login", json=dict(credentials, password="incorrect password")).status_code == 401
    assert c.post("/api/auth/signup", json=dict(credentials, email="second@example.com")).status_code == 200
    assert c.get(docs).json() == []
    assert c.get(docs+"/1/pages/5").status_code == 404
    assert c.get(docs+"/1/chats/1").status_code == 404
    assert c.delete(docs+"/1").status_code == 404
    assert c.post("/api/auth/login", json=credentials).status_code == 200
    assert c.get(docs+"/1/pages/5").content.startswith(b"\x89PNG")
    assert "CL-52" in c.get(docs+"/1/chats/1").text

