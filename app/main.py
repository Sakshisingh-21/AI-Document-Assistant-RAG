import hashlib
import json
import logging
from contextlib import contextmanager
from threading import Lock

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import Settings
from .generation import MISSING, Ollama, validate_citation
from .auth import Accounts, Workspaces
from .pdf import preview, validate
from .retrieval import rebuild, retrieve
from .schemas import Ask
from .vectors import Faiss

INFO = "SELECT id,filename,pages,skipped,embedding FROM documents"
ERROR = "Processing failed. Check Ollama, installed models and index settings."
log = logging.getLogger("documind")


def one(db, sql, *args):
    row = db.execute(sql, args).fetchone()
    if row is None:
        raise HTTPException(404, "Document or conversation not found.")
    return row


def line(**data):
    return json.dumps(data, ensure_ascii=False) + "\n"


def create_app(cfg=None, model=None, index=None, connect=None):
    cfg = cfg or Settings()
    model = model or Ollama(cfg)
    index = index or Faiss()
    store = Workspaces(cfg.root, connect)
    lock = Lock()
    pdf_lock = Lock()

    @contextmanager
    def exclusive():
        # A streaming response releases its worker thread between chunks.
        # Never fill the thread pool waiting for that same stream to finish.
        if not lock.acquire(blocking=False):
            raise HTTPException(409, "Another operation is in progress. Try again shortly.")
        try:
            yield
        finally:
            lock.release()

    app = FastAPI(title="DocuMind AI")
    app.add_middleware(Accounts, store=store)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver", "api"])

    @app.middleware("http")
    async def local(request, call_next):
        if request.method != "GET" and request.headers.get("x-documind") != "1":
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/documents")
    def documents():
        with store.transaction() as db:
            return [dict(r) for r in db.execute(INFO + " ORDER BY id DESC")]

    def save(name, data):
        validate(name, data)
        checksum = hashlib.sha256(data).hexdigest()
        try:
            with exclusive(), store.transaction() as db:
                existing = db.execute(INFO + " WHERE checksum=?", (checksum,)).fetchone()
                if existing:
                    return dict(existing, duplicate=True)
                doc_id = db.execute("""INSERT INTO documents(filename,checksum,pages,skipped,pdf,embedding)
                                    VALUES (?,?,0,0,?,?)""", (name, checksum, data, cfg.embed)).lastrowid
                rebuild(db, doc_id, data, cfg, model, index, pdf_lock)
                return dict(one(db, INFO + " WHERE id=?", doc_id), duplicate=False)
        except HTTPException:
            raise
        except Exception as exc:
            log.warning("Indexing failed: %s", type(exc).__name__)
            raise HTTPException(503, ERROR) from None

    @app.post("/api/documents")
    async def upload(request: Request, filename: str):
        data = bytearray()
        async for part in request.stream():
            if len(data) + len(part) > cfg.limit:
                raise HTTPException(413, f"PDF exceeds {cfg.limit // 1048576} MB.")
            data.extend(part)
        return await run_in_threadpool(save, filename, bytes(data))

    @app.delete("/api/documents/{did}", status_code=204)
    def delete(did: int):
        with exclusive(), store.transaction() as db:
            if not db.execute("DELETE FROM documents WHERE id=?", (did,)).rowcount:
                raise HTTPException(404, "PDF already removed.")
        return Response(status_code=204)

    @app.post("/api/documents/{did}/reindex")
    def reindex(did: int):
        with exclusive(), store.transaction() as db:
            pdf = one(db, "SELECT pdf FROM documents WHERE id=?", did)["pdf"]
            try:
                rebuild(db, did, pdf, cfg, model, index, pdf_lock)
            except HTTPException:
                raise
            except Exception:
                raise HTTPException(503, ERROR) from None
        return {"ok": True}

    @app.get("/api/documents/{did}/pages/{page}")
    def page_image(did: int, page: int):
        with store.transaction() as db:
            row = one(db, "SELECT pdf FROM documents WHERE id=? AND ? BETWEEN 1 AND pages", did, page)
            with pdf_lock:
                return Response(preview(row["pdf"], page), media_type="image/png")

    @app.get("/api/documents/{did}/chats")
    def chats(did: int):
        with store.transaction() as db:
            return [dict(r) for r in db.execute(
                """SELECT c.id,c.title FROM chats c JOIN turns t ON t.chat_id=c.id
                WHERE c.document_id=? GROUP BY c.id ORDER BY max(t.id) DESC""", (did,))]

    def history(db, did, cid):
        one(db, "SELECT id FROM chats WHERE document_id=? AND id=?", did, cid)
        return [dict(r, citations=json.loads(r["citations"])) for r in db.execute(
            "SELECT question,answer,citations FROM turns WHERE chat_id=? ORDER BY id", (cid,))]

    @app.get("/api/documents/{did}/chats/{cid}")
    def turns(did: int, cid: int):
        with store.transaction() as db:
            return history(db, did, cid)

    @app.post("/api/documents/{did}/ask")
    def ask(did: int, body: Ask):
        with store.transaction() as db:
            one(db, "SELECT id FROM documents WHERE id=?", did)
            if body.chat_id:
                one(db, "SELECT id FROM chats WHERE document_id=? AND id=?", did, body.chat_id)

        def stream():
            q = "Summarize this document" if body.summary else body.question
            cid = body.chat_id
            try:
                with exclusive(), store.transaction() as db:
                    doc = one(db, "SELECT id,filename,embedding,vectors FROM documents WHERE id=?", did)
                    past = history(db, did, cid) if cid else []
                    context = [[t["question"][:300], t["answer"][:450]] for t in past[-3:]]
                    search = q
                    if context and len(q.split()) < 10:
                        search += " " + context[-1][0][:180]
                    rows = retrieve(db, doc, search, cfg, model, index, body.summary)
                    refs = []
                    for item in model.generate(q, context, rows, body.summary):
                        ref = validate_citation(item, doc, rows)
                        if ref and not any(r["text"] == ref["text"] for r in refs):
                            refs.append(ref)
                            yield line(citation=ref)
                    answer = "\n\n".join(r["text"] for r in refs) or MISSING
                    if not cid:
                        cid = db.execute("INSERT INTO chats(document_id,title) VALUES (?,?)",
                                         (did, q[:80])).lastrowid
                    db.execute("INSERT INTO turns(chat_id,question,answer,citations) VALUES (?,?,?,?)",
                               (cid, q, answer, json.dumps(refs)))
                yield line(done=True, chat_id=cid, answer=answer)
            except HTTPException as e:
                yield line(error=e.detail)
            except Exception as exc:
                log.warning("Chat failed: %s", type(exc).__name__)
                yield line(error=ERROR)

        return StreamingResponse(stream(), media_type="application/x-ndjson")

    return app
