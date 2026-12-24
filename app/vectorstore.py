# -*- coding: utf-8 -*-
"""本地向量检索：文档向量化（特征哈希 Embedding，256维）+ 余弦相似度，索引落盘 JSON。
接口设计与向量数据库对齐（upsert/search/delete），生产环境可将 LocalVectorStore
替换为 Milvus/Chroma/pgvector 实现，调用方无需改动；Embedding 可替换为
text-embedding 等模型 API 向量。"""
import hashlib, json, math, os
from .rag import tokenize

DIM = 256
INDEX_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "vector_index.json")

def embed(text, dim=DIM):
    vec = [0.0] * dim
    for tok in tokenize(text):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0 if (h >> 8) % 2 == 0 else -1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]

def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))

class LocalVectorStore:
    """向量库接口：upsert(id, text, metadata) / search(query, top_k) / delete(id)。"""
    def __init__(self, path=INDEX_PATH):
        self.path = path
        self.items = {}  # id -> {vector, metadata}
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    self.items = json.load(f)
            except Exception:
                self.items = {}

    def upsert(self, doc_id, text, metadata=None):
        self.items[doc_id] = dict(vector=embed(text), metadata=metadata or {})

    def delete(self, doc_id):
        self.items.pop(doc_id, None)

    def search(self, query, top_k=3):
        qv = embed(query)
        scored = sorted(((cosine(qv, it["vector"]), doc_id) for doc_id, it in self.items.items()),
                        reverse=True)
        return [dict(id=doc_id, score=round(s, 4), metadata=self.items[doc_id]["metadata"])
                for s, doc_id in scored[:top_k]]

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.items, f, ensure_ascii=False)

    def stats(self):
        return dict(vectors=len(self.items), dim=DIM, index_path="data/vector_index.json",
                    backend="local-json（可替换 Milvus/Chroma/pgvector）")
