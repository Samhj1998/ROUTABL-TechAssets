#!/usr/bin/env python3
"""기술자산 뜻 검색 (12-13): 작업 문장 → 관련 기술자산 조각 상위 k개(파일 중복 제거).
범위: TA::(기술자산)만. 잡음 제외: 영수증·시험 케이스·예전 판·JSON 증거.
사용: python3 semantic_find.py "작업 문장" [k]   환경변수 EMBED_URL(기본 llama.cpp 라우터 8090의 bge-m3-embed, 12-13: 장부 모델과 번갈아 올림)
"""
import sqlite3, array, json, math, os, re, sys, urllib.request
R = os.path.expanduser("~/ROUTABL-TechAssets/80_RUNTIME/")
URL = os.environ.get("EMBED_URL", "http://127.0.0.1:8090/v1/embeddings")
NOISE = re.compile(r"RECEIPT|/cases/|_superseded|_archive|_history_archive|_to_delete|\.json$|\.lock$", re.I)

def embed(t):
    req = urllib.request.Request(URL, json.dumps({"model": "bge-m3-embed", "input": [t]}).encode(), {"Content-Type": "application/json"})
    e = json.load(urllib.request.urlopen(req, timeout=60))["data"][0]["embedding"]
    n = math.sqrt(sum(x * x for x in e)) or 1
    return [x / n for x in e]

def load():
    src = sqlite3.connect(f"file:{R}ASSET_SEARCH_V1_8/index_v1_8.sqlite?mode=ro", uri=True)
    meta = {i: (p, h) for i, p, h in src.execute("select rowid, path, heading from fts")}
    vec = sqlite3.connect(f"file:{R}SEMANTIC_V1/vec_v1.sqlite?mode=ro", uri=True)
    rows = []
    for i, v in vec.execute("select id, v from vec"):
        m = meta.get(i)
        if m and m[0].startswith("TA::") and not NOISE.search(m[0]):
            rows.append((i, array.array("f", v)))
    return rows, meta

def find(q, k=3, rows=None, meta=None):
    if rows is None: rows, meta = load()
    e = embed(q)
    out, seen = [], set()
    for s, i in sorted(((sum(x * y for x, y in zip(e, v)), i) for i, v in rows), reverse=True):
        p, h = meta[i]
        if p in seen: continue
        seen.add(p); out.append({"id": i, "score": round(s, 2), "p": p, "h": (h or "")[:60]})
        if len(out) >= k: break
    return out

if __name__ == "__main__":
    print(json.dumps(find(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3), ensure_ascii=False, indent=1))
