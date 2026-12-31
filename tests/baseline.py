"""Offline comparison only. Never imported by the application."""
import json
import math
import re
from collections import Counter


def words(s):
    return Counter(w for w in re.findall(r"\w+", s.lower())
                   if w not in "the a is was what for in of which does how many at to on".split())


def cosine(a, b):
    dot = sum(v*b.get(k, 0) for k,v in a.items())
    return dot / max(1, math.hypot(*a.values()) * math.hypot(*b.values()))


class Exact:
    def build(self, ids, rows):
        return json.dumps(list(zip(ids, rows))).encode()

    def search(self, blob, query, k):
        return [i for i, _ in sorted(json.loads(blob),
                key=lambda pair: cosine(query, pair[1]), reverse=True)[:k]]


class Lexical:
    def embed(self, texts, query=False):
        return list(map(words, texts))

    def generate(self, question, history, rows, summary):
        if summary:
            for r in rows:
                yield {"id": r["id"], "quote": r["text"]}
            return
        scores = [(cosine(words(question), words(sentence)), r["id"], sentence)
                  for r in rows for sentence in re.split(r"(?<=\.) ", r["text"])]
        if scores:
            score, i, s = max(scores)
            if score >= .45:
                yield {"id": i, "quote": s}
