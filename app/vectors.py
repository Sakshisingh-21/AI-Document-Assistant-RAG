class Faiss:
    @staticmethod
    def matrix(rows):
        import numpy as np
        import faiss
        x = np.ascontiguousarray(rows, dtype="float32")
        if x.ndim != 2 or not np.isfinite(x).all() or (np.linalg.norm(x, axis=1) == 0).any():
            raise ValueError("Invalid embeddings")
        faiss.normalize_L2(x)
        return x

    def build(self, ids, rows):
        import faiss
        import numpy as np
        x = self.matrix(rows)
        index = faiss.IndexIDMap2(faiss.IndexFlatIP(x.shape[1]))
        index.add_with_ids(x, np.asarray(ids, dtype="int64"))
        return faiss.serialize_index(index).tobytes()

    def search(self, blob, query, k):
        import faiss
        import numpy as np
        index = faiss.deserialize_index(np.frombuffer(blob, dtype="uint8").copy())
        _, ids = index.search(self.matrix([query]), min(k, index.ntotal))
        return ids[0].tolist()
