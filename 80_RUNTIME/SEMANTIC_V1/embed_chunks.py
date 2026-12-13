#!/usr/bin/env python3
"""기술자산 뜻 검색 v1 — 검색 v1.8 조각을 bge-m3(Ollama)로 벡터화.
원본 DB는 읽기 전용. 결과: vec_v1.sqlite (id=조각ID, h=본문 해시, v=float32 1024개).
이어하기 지원: 해시가 같은 조각은 건너뜀. 진행 기록: embed.log
"""
import sqlite3, json, hashlib, time, urllib.request, array, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/ROUTABL-TechAssets/80_RUNTIME/ASSET_SEARCH_V1_8/index_v1_8.sqlite")
DST = os.path.join(HERE, "vec_v1.sqlite")
LOG = os.path.join(HERE, "embed.log")
MODEL, BATCH, URL = "bge-m3", 32, "http://127.0.0.1:11434/api/embed"

def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a") as f: f.write(line + "\n")

ALT = os.environ.get("EMBED_URL")  # 예: http://127.0.0.1:8090/v1/embeddings (라우터 bge-m3-embed, 12-13) (llama-server, Ollama 고장 시 우회, 12-13)

def embed(texts):
    if ALT:
        req = urllib.request.Request(ALT, json.dumps({"model": "bge-m3-embed", "input": texts}).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            out = [d["embedding"] for d in sorted(json.load(r)["data"], key=lambda d: d["index"])]
        return [[x / (sum(y * y for y in e) ** 0.5 or 1) for x in e] for e in out]
    req = urllib.request.Request(URL, json.dumps({"model": MODEL, "input": texts, "keep_alive": "10m"}).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["embeddings"]

src = sqlite3.connect(f"file:{SRC}?mode=ro", uri=True)
dst = sqlite3.connect(DST)
dst.execute("CREATE TABLE IF NOT EXISTS vec(id INTEGER PRIMARY KEY, h TEXT NOT NULL, v BLOB NOT NULL)")
dst.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT)")
have = dict(dst.execute("SELECT id, h FROM vec"))

rows = src.execute("SELECT rowid, heading, body FROM fts ORDER BY rowid").fetchall()
todo = []
for rid, head, body in rows:
    text = (head + "\n" + body)[:2000]
    h = hashlib.md5(text.encode()).hexdigest()[:16]
    if have.get(rid) != h: todo.append((rid, h, text))
live = {r[0] for r in rows}
gone = [i for i in have if i not in live]
if gone:
    dst.executemany("DELETE FROM vec WHERE id=?", [(i,) for i in gone]); dst.commit()
log(f"시작: 전체 {len(rows)} · 새로/변경 {len(todo)} · 삭제 {len(gone)}")

t0, done = time.time(), 0
for i in range(0, len(todo), BATCH):
    part = todo[i:i+BATCH]
    try:
        vecs = embed([t for _, _, t in part])
    except Exception as e:
        log(f"오류(재시도): {e}"); time.sleep(5)
        vecs = embed([t for _, _, t in part])
    dst.executemany("INSERT OR REPLACE INTO vec VALUES(?,?,?)",
                    [(rid, h, array.array("f", v).tobytes()) for (rid, h, _), v in zip(part, vecs)])
    dst.commit()
    done += len(part)
    if (i // BATCH) % 20 == 0 or done == len(todo):
        el = time.time() - t0; rate = done / el if el else 0
        left = (len(todo) - done) / rate / 60 if rate else 0
        log(f"진행 {done}/{len(todo)} ({done*100//max(len(todo),1)}%) · 초당 {rate:.0f}개 · 남은 약 {left:.0f}분")

dst.execute("INSERT OR REPLACE INTO meta VALUES('last', ?)", (time.strftime("%Y-%m-%d %H:%M:%S"),))
dst.execute("INSERT OR REPLACE INTO meta VALUES('model', ?)", (MODEL,))
dst.commit()
log(f"완료: {done}개 · {(time.time()-t0)/60:.1f}분")
