"""Local offline workspace using the project's lexical evaluation baseline."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / ".deps"))
import uvicorn
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from app.auth import Accounts, Workspaces
from app.pdf import preview, validate
from app.retrieval import rebuild, retrieve
from tests.baseline import Exact, Lexical

store = Workspaces(root / ".offline-workspace", sqlite3.connect)
cfg = SimpleNamespace(size=700, overlap=100, embed="offline-lexical", k=5)
model, index, lock = Lexical(), Exact(), Lock()
info = "SELECT id,filename,pages,skipped,embedding FROM documents"


def upload(db, name, data):
    validate(name, data)
    digest = hashlib.sha256(data).hexdigest()
    row = db.execute(info + " WHERE checksum=?", (digest,)).fetchone()
    if row:
        return dict(row, duplicate=True)
    did = db.execute("INSERT INTO documents(filename,checksum,pages,skipped,pdf,embedding) VALUES (?,?,0,0,?,?)",
                     (name, digest, data, cfg.embed)).lastrowid
    rebuild(db, did, data, cfg, model, index, lock)
    return dict(db.execute(info + " WHERE id=?", (did,)).fetchone(), duplicate=False)


def ask(db, doc, body):
    summary = body.get("summary") is True
    q = "Summarize this document" if summary else body.get("question")
    if not isinstance(q, str) or not 1 <= len(q.strip()) <= 1500:
        raise HTTPException(422, "Enter a question of up to 1500 characters.")
    did, cid = doc["id"], body.get("chat_id")
    if cid is not None and (type(cid) is not int or not db.execute(
            "SELECT id FROM chats WHERE document_id=? AND id=?", (did, cid)).fetchone()):
        raise HTTPException(404, "Chat not found.")
    rows = retrieve(db, doc, q, cfg, model, index, summary)
    refs = []
    for item in model.generate(q, [], rows, summary):
        for row in rows:
            if row["id"] == item["id"] and item["quote"] in row["text"]:
                refs.append(dict(document_id=did, filename=doc["filename"], page=row["page"],
                                 chunk_id=row["id"], text=item["quote"]))
    answer = "\n\n".join(r["text"] for r in refs) or "No matching passage found. Try words from the PDF."
    if cid is None:
        cid = db.execute("INSERT INTO chats(document_id,title) VALUES (?,?)", (did, q[:80])).lastrowid
    db.execute("INSERT INTO turns(chat_id,question,answer,citations) VALUES (?,?,?,?)",
               (cid, q, answer, json.dumps(refs)))
    events = [dict(citation=r) for r in refs] + [dict(done=True, chat_id=cid, answer=answer)]
    return Response("".join(json.dumps(e) + "\n" for e in events), media_type="application/x-ndjson")


async def api(request):
    data = bytearray()
    if request.method not in ("GET", "HEAD"):
        if request.headers.get("x-documind") != "1":
            raise HTTPException(403)
        async for chunk in request.stream():
            if len(data) + len(chunk) > 20 * 1024**2:
                raise HTTPException(413, "Maximum upload size is 20 MB.")
            data.extend(chunk)
    p = request.path_params
    did = p.get("did")
    action = request.url.path.split("/")[-1]
    with store.transaction() as db:
        if did is None:
            if request.method == "POST":
                return JSONResponse(upload(db, request.query_params.get("filename", ""), bytes(data)))
            return JSONResponse([dict(r) for r in db.execute(info + " ORDER BY id DESC")])
        doc = db.execute("SELECT * FROM documents WHERE id=?", (did,)).fetchone()
        if not doc:
            raise HTTPException(404, "PDF not found.")
        if request.method == "DELETE":
            db.execute("DELETE FROM documents WHERE id=?", (did,))
            return Response(status_code=204)
        if action == "reindex":
            rebuild(db, did, doc["pdf"], cfg, model, index, lock)
            return JSONResponse({"ok": True})
        if "page" in p:
            if not 1 <= p["page"] <= doc["pages"]:
                raise HTTPException(404)
            return Response(preview(doc["pdf"], p["page"]), media_type="image/png")
        if action == "ask":
            try:
                body = json.loads(data)
            except ValueError:
                raise HTTPException(400)
            if not isinstance(body, dict):
                raise HTTPException(422)
            return ask(db, doc, body)
        if "cid" in p:
            turns = db.execute("SELECT question,answer,citations FROM turns JOIN chats ON chats.id=turns.chat_id "
                               "WHERE document_id=? AND chat_id=? ORDER BY turns.id", (did, p["cid"]))
            return JSONResponse([dict(r, citations=json.loads(r["citations"])) for r in turns])
        return JSONResponse([dict(r) for r in db.execute(
            "SELECT id,title FROM chats WHERE document_id=? ORDER BY id DESC", (did,))])


async def error(request, exc):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


base = "/api/documents"
docpath = base + "/{did:int}"
app = Starlette(routes=[
    Route(base, api, methods=["GET", "POST"]),
    Route(docpath, api, methods=["DELETE"]),
    Route(docpath + "/ask", api, methods=["POST"]),
    Route(docpath + "/reindex", api, methods=["POST"]),
    Route(docpath + "/pages/{page:int}", api),
    Route(docpath + "/chats", api),
    Route(docpath + "/chats/{cid:int}", api),
    Mount("/", StaticFiles(directory=root / "frontend/dist", html=True))
], middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"]),
               Middleware(Accounts, store=store)],
   exception_handlers={HTTPException: error})

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8080, ws="none")

