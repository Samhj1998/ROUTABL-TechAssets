#!/usr/bin/env python3
"""사진 태그 장부 — 원본은 건드리지 않고, 사진 지문(SHA-256)으로 알아보는 장부에 AI 설명·태그를 기록.
사용:
  python3 tagger.py 태그 <폴더> [--최대 N]   # 새 사진만 AI 태그(이미 지문이 있으면 경로만 갱신)
  python3 tagger.py 찾기 <단어> [단어...]    # 설명·태그로 검색
  python3 tagger.py 중복                      # 같은 지문 = 중복 파일 목록
장부: /Volumes/SSD2TB/태그장부/photo_tags.db (Git 밖, 개인 사진 설명 포함)
결정: 저장공간 카드 2026-12-07 '지문 태그 장부'
"""
import sys, os, json, base64, hashlib, sqlite3, subprocess, tempfile, time, urllib.request

DB = "/Volumes/SSD2TB/태그장부/photo_tags.db"
MODEL = "qwen3-vl:30b-a3b-instruct"
EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
VER = 2
OCR_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr")
PROMPT = ("이 사진을 보고 한국어로 JSON만 답하세요. 형식: "
          '{"설명": "보이는 것을 사실대로 한두 문장", "태그": ["사물","장소","상황","화면 제목" ...최대 10개]}. '
          "규칙: 보이지 않는 것은 추측하지 마세요(서비스 종류·직업·나이·관계를 지어내지 말 것). "
          "숫자는 화면에 적힌 이름과 함께 그대로 쓰세요(예: '시간당 23,541원'). "
          "아래 '사진 속 글자'는 정확히 인식된 글자이니 해석은 이것을 근거로만 하세요.")

def db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS photos(fp TEXT, path TEXT PRIMARY KEY, size INT, mtime REAL,
                 desc TEXT, tags TEXT, model TEXT, tagged_at TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS i_fp ON photos(fp)")
    cols = [r[1] for r in c.execute("PRAGMA table_info(photos)")]
    if "ocr" not in cols: c.execute("ALTER TABLE photos ADD COLUMN ocr TEXT")
    if "ver" not in cols: c.execute("ALTER TABLE photos ADD COLUMN ver INT DEFAULT 1")
    return c

def ocr(p):
    try:
        return subprocess.run([OCR_BIN, p], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:
        return ""

def fingerprint(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def small_jpeg(p):
    t = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False).name
    subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1024", p, "--out", t],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return t

def ask_ai(p, text):
    t = small_jpeg(p)
    try:
        img = base64.b64encode(open(t, "rb").read()).decode()
    finally:
        os.remove(t)
    prompt = PROMPT + ("\n사진 속 글자:\n" + text[:1500] if text else "\n사진 속 글자: 없음")
    body = json.dumps({"model": MODEL, "prompt": prompt, "images": [img], "stream": False,
                       "format": "json", "options": {"temperature": 0.2}}).encode()
    r = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", body,
                               {"Content-Type": "application/json"}), timeout=300)
    out = json.loads(json.loads(r.read())["response"])
    return out.get("설명", ""), out.get("태그", [])

def cmd_tag(folder, limit):
    c = db(); done = new = moved = 0
    files = []
    for root, _, names in os.walk(folder):
        if "@eaDir" in root or "#recycle" in root: continue
        for n in names:
            if os.path.splitext(n)[1].lower() in EXT: files.append(os.path.join(root, n))
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)   # 새 사진부터
    for p in files:
        if limit and new >= limit: break
        st = os.stat(p)
        row = c.execute("SELECT size, mtime, ver, ocr FROM photos WHERE path=?", (p,)).fetchone()
        if row and row[0] == st.st_size and abs(row[1] - st.st_mtime) < 1:
            is_shot = "screenshot" in os.path.basename(p).lower()
            if (row[2] or 1) >= VER or (not is_shot and row[3] is not None):
                done += 1; continue
            if not is_shot:   # 사진: 태그 유지, 글자만 보강
                c.execute("UPDATE photos SET ocr=? WHERE path=?", (ocr(p), p)); c.commit(); done += 1; continue
        fp = fingerprint(p)
        same = c.execute("SELECT desc, tags, model, tagged_at, ocr, ver FROM photos WHERE fp=? AND desc IS NOT NULL AND ver>=? AND path<>?", (fp, VER, p)).fetchone()
        if same:   # 옮겨졌거나 중복 — 태그 재사용, 경로만 기록
            c.execute("INSERT OR REPLACE INTO photos VALUES(?,?,?,?,?,?,?,?,?,?)", (fp, p, st.st_size, st.st_mtime, *same))
            moved += 1; c.commit(); continue
        t0 = time.time()
        text = ocr(p)
        try:
            desc, tags = ask_ai(p, text)
        except Exception as e:
            print(f"  실패 {p}: {e}"); continue
        c.execute("INSERT OR REPLACE INTO photos VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (fp, p, st.st_size, st.st_mtime, desc, json.dumps(tags, ensure_ascii=False), MODEL, time.strftime("%F %T"), text, VER))
        c.commit(); new += 1
        print(f"[{new}] {os.path.basename(p)} ({time.time()-t0:.1f}s) {desc} | {', '.join(tags)}")
    # 사라진 경로 정리(파일이 옮겨져 이제 없는 주소)
    gone = [r[0] for r in c.execute("SELECT path FROM photos WHERE path LIKE ?", (folder.rstrip('/') + '/%',)) if not os.path.exists(r[0])]
    for g in gone: c.execute("DELETE FROM photos WHERE path=?", (g,))
    c.commit()
    print(f"새로 태그 {new} · 이미 있음 {done} · 지문으로 재연결 {moved} · 사라진 주소 정리 {len(gone)}")

def cmd_find(words):
    c = db(); q = " AND ".join(["(desc LIKE ? OR tags LIKE ? OR ocr LIKE ?)"] * len(words))
    args = [x for w in words for x in (f"%{w}%",) * 3]
    for path, desc, tags in c.execute(f"SELECT path, desc, tags FROM photos WHERE {q} ORDER BY mtime DESC LIMIT 50", args):
        print(f"{path}\n   {desc} | {', '.join(json.loads(tags or '[]'))}")

def cmd_dup():
    c = db()
    for fp, n in c.execute("SELECT fp, COUNT(*) FROM photos GROUP BY fp HAVING COUNT(*)>1"):
        print(f"중복 {n}개:"); [print("   " + r[0]) for r in c.execute("SELECT path FROM photos WHERE fp=?", (fp,))]

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    if a[0] == "태그": cmd_tag(a[1], int(a[a.index("--최대") + 1]) if "--최대" in a else 0)
    elif a[0] == "찾기": cmd_find(a[1:])
    elif a[0] == "중복": cmd_dup()
