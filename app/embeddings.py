import httpx


def embed(cfg, texts, query=False):
    prefix = "search_query: " if query else "search_document: "
    rows = []
    with httpx.Client(timeout=180, trust_env=False) as client:
        for start in range(0, len(texts), 16):
            batch = [prefix + t for t in texts[start:start+16]]
            payload = {"model": cfg.embed, "input": batch, "truncate": False}
            data = client.post(cfg.host + "/api/embed", json=payload).raise_for_status().json()
            vectors = data["embeddings"]
            if len(vectors) != len(batch):
                raise ValueError("Incomplete embedding batch")
            rows.extend(vectors)
    return rows
