import importlib.util
import json
import os
import sqlite3

import pymupdf
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import Settings, create_app, MISSING
from app.generation import objects, validate_citation
from app.pdf import parse, chunks, validate
from app.models import Database
from examples.fixture import PDF
from tests.baseline import Lexical, Exact

HEAD = {"x-documind":"1"}
CONNECT = None if importlib.util.find_spec("sqlalchemy") else sqlite3.connect


def pdf(text):
    with pymupdf.open() as doc:
        doc.new_page()
        doc.new_page().insert_text((60,80), text)
        return doc.tobytes()


def signup(c):
    c.post("/api/auth/signup", json={"email":"tester@example.com","password":"local-test-pass"}).raise_for_status()
    return c


def client(path, model=None, index=None):
    return signup(TestClient(create_app(Settings(root=path), model or Lexical(), index or Exact(), CONNECT),
                             headers=HEAD))


def upload(c, data=None):
    return c.post("/api/documents?filename=test.pdf", content=data or PDF.read_bytes())


def ask(c, q, did=1, **kw):
    r = c.post(f"/api/documents/{did}/ask", json={"question":q, **kw})
    r.raise_for_status()
    return list(map(json.loads, r.iter_lines()))


def test_pages():
    assert parse(pdf("The lake.")) == (2, {2:"The lake."})
    with pytest.raises(HTTPException, match="OCR"):
        parse(pdf(""))


@pytest.mark.parametrize("name", ["../a.pdf", "x.exe", "C:\\path.pdf", ".pdf"])
def test_filename(name):
    with pytest.raises(HTTPException):
        validate(name, b"%PDF-1")


def test_parts():
    assert list(chunks({2:"abcdefgh",4:"xy"}, 5, 2)) == [(2,"abcde"),(2,"defgh"),(4,"xy")]


def test_citations():
    rows = [dict(id=4, document_id=1, page=3, text="Blue sky")]
    doc = dict(id=1, filename="x.pdf")
    assert validate_citation(dict(id=4, quote="sky"), doc, rows)["page"] == 3
    for item in [dict(id=3, quote="sky"), dict(id=4, quote="red"), {}, None]:
        assert not validate_citation(item, doc, rows)
    assert not validate_citation(dict(id=4, quote="sky"), dict(id=2), rows)
    assert list(objects(['[{"i','d":4},', '{"id":2}]'])) == [{"id":4},{"id":2}]


def test_duplicate_metadata(tmp_path):
    c = client(tmp_path)
    assert upload(c, b"not PDF").status_code == 400
    assert not upload(c).json()["duplicate"]
    assert upload(c).json()["duplicate"]
    assert len(c.get("/api/documents").json()) == 1
    with Database(tmp_path / "users" / "1", CONNECT).transaction() as db:
        assert db.execute("SELECT count(*) FROM chunks").fetchone()[0] == 10
        assert db.execute("SELECT length(checksum) FROM documents").fetchone()[0] == 64


def test_lifecycle(tmp_path):
    c = client(tmp_path)
    upload(c).raise_for_status()
    assert upload(c, pdf("Only violet flowers.")).json()["skipped"] == 1
    q = "What is the Cedar library archive code?"
    result = ask(c, q)
    assert result[0]["citation"]["page"] == 5
    assert "CL-52" in result[-1]["answer"]
    assert ask(c, q, 2)[-1]["answer"] == MISSING
    assert c.post("/api/documents/2/ask", json={"question":q,"chat_id":1}).status_code == 404
    assert c.get("/api/documents/1/pages/5").content.startswith(b"\x89PNG")
    c = client(tmp_path)
    assert c.get("/api/documents/1/chats").json()[0]["title"] == q
    assert ask(c, q, chat_id=1)[-1]["chat_id"] == 1
    assert len(c.get("/api/documents/1/chats/1").json()) == 2
    assert c.post("/api/documents/1/reindex").is_success
    assert ask(c,q)[0]["citation"]["chunk_id"] != result[0]["citation"]["chunk_id"]
    assert len(ask(c, "summary", summary=True)) == 11
    assert c.delete("/api/documents/1").status_code == 204
    assert c.get("/api/documents/1/chats/1").status_code == 404
    assert c.get("/api/documents/1/pages/1").status_code == 404
    assert ask(c, "violet flowers", 2)[0]["citation"]["page"] == 2
    with Database(tmp_path / "users" / "1", CONNECT).transaction() as db:
        assert not db.execute("SELECT * FROM chunks WHERE document_id=1").fetchall()


def test_rollback(tmp_path):
    index = Exact()
    c = client(tmp_path, index=index)
    upload(c)
    index.build = lambda *a: 1/0
    assert c.post("/api/documents/1/reindex").status_code == 503
    assert ask(c,"Finch trail marker color")[0]["citation"]["page"] == 8


def test_faiss():
    pytest.importorskip("faiss")
    from app.vectors import Faiss
    f = Faiss()
    blob = f.build([17,33], [[1,0],[0,2]])
    assert f.search(blob,[0,1],2) == [33,17]


@pytest.mark.skipif(not os.getenv("REAL_OLLAMA"), reason="opt in with REAL_OLLAMA=1")
def test_real(tmp_path):
    c = signup(TestClient(create_app(Settings(root=tmp_path)), headers=HEAD))
    upload(c).raise_for_status()
    results = ask(c, "What is the Cedar library archive code?")
    assert "CL-52" in results[-1]["answer"]
    assert results[0]["citation"]["page"] == 5
