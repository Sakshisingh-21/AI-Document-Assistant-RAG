from .pdf import HTTPException, chunks, parse


def rebuild(db, doc_id, data, cfg, model, index, pdf_lock):
    with pdf_lock:
        count, pages = parse(data)
    parts = []
    for item in chunks(pages, cfg.size, cfg.overlap):
        parts.append(item)
        if len(parts) > 4000:
            raise HTTPException(413, "Too many chunks. Split PDF or reduce overlap.")
    rows = model.embed([text for _, text in parts])
    db.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
    ids = [db.execute("INSERT INTO chunks(document_id,page,text) VALUES (?,?,?)",
                      (doc_id, page, text)).lastrowid for page, text in parts]
    blob = index.build(ids, rows)
    db.execute("UPDATE documents SET pages=?, skipped=?, embedding=?, vectors=? WHERE id=?",
               (count, count-len(pages), cfg.embed, blob, doc_id))


def retrieve(db, doc, question, cfg, model, index, summary=False):
    if doc["embedding"] != cfg.embed:
        raise HTTPException(409, "Embedding model changed. Reindex this PDF.")
    rows = db.execute("SELECT * FROM chunks WHERE document_id=? ORDER BY id",
                      (doc["id"],)).fetchall()
    if summary:
        n = min(10, len(rows))
        return [rows[round(i*(len(rows)-1)/max(1,n-1))] for i in range(n)]
    query = model.embed([question], query=True)[0]
    ids = index.search(doc["vectors"], query, cfg.k)
    scoped = {r["id"]: r for r in rows}
    return [scoped[i] for i in ids if i in scoped]
