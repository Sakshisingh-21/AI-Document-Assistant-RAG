import json
import httpx

from .embeddings import embed
from .prompts import prompt
from .schemas import Citation

MISSING = "I couldn’t find enough evidence in this PDF to answer."
FORMAT = {"type": "array", "maxItems": 10, "items": {
    "type": "object", "properties": {"id": {"type": "integer"}, "quote": {"type": "string"}},
    "required": ["id", "quote"], "additionalProperties": False}}


def objects(tokens):
    decoder = json.JSONDecoder()
    buf = ""
    opened = False
    for token in tokens:
        buf = (buf + token).lstrip()
        if not opened and buf.startswith("["):
            opened = True
            buf = buf[1:].lstrip()
        while opened and buf:
            if buf.startswith(","):
                buf = buf[1:].lstrip()
            if buf.startswith("]"):
                return
            try:
                obj, offset = decoder.raw_decode(buf)
            except json.JSONDecodeError:
                break
            yield obj
            buf = buf[offset:].lstrip()


class Ollama:
    def __init__(self, cfg):
        self.cfg = cfg

    def embed(self, texts, query=False):
        return embed(self.cfg, texts, query)

    def generate(self, question, history, rows, summary):
        payload = {"model": self.cfg.model, "stream": True, "format": FORMAT,
                   "messages": prompt(question, history, rows, summary),
                   "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 1200}}
        with httpx.stream("POST", self.cfg.host + "/api/chat", json=payload,
                          trust_env=False, timeout=240) as response:
            response.raise_for_status()
            yield from objects(json.loads(line)["message"]["content"]
                               for line in response.iter_lines() if line)


def validate_citation(item, doc, rows):
    if not isinstance(item, dict) or type(item.get("id")) is not int:
        return None
    quote = item.get("quote")
    if not isinstance(quote, str) or not quote.strip():
        return None
    for row in rows:
        if (row["document_id"] == doc["id"] and row["id"] == item["id"]
                and quote in row["text"]):
            return Citation(document_id=doc["id"], filename=doc["filename"],
                            page=row["page"], chunk_id=row["id"], text=quote).model_dump()
