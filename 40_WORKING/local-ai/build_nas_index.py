"""NAS 공유 폴더의 파일 이름 목록(색인)을 만든다. 매일 새벽 launchd로 실행.
NAS는 Spotlight가 안 되고 네트워크로 훑으면 느려서(초당 수백 개), 미리 목록을 만들어 두고 도구는 목록만 검색한다."""
import os, subprocess, time, unicodedata

SERVER = "smb://pyh1772@DiskStation._smb._tcp.local"
SHARES = ["SYNC", "Private", "Work", "Scan", "video"]
OUT = os.path.expanduser("~/.open-webui/nas_index.txt")

lines = []
for s in SHARES:
    root = f"/Volumes/{s}"
    if not os.path.isdir(root):  # 연결 안 돼 있으면 연결 시도(키체인 저장 암호 사용)
        subprocess.run(["osascript", "-e", f'try\nmount volume "{SERVER}/{s}"\nend try'], capture_output=True)
    if not os.path.isdir(root):
        continue
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(("#", ".", "@"))]
        for n in dirs + files:
            lines.append(unicodedata.normalize("NFC", os.path.join(d, n)))

tmp = OUT + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    f.write(f"# built {time.strftime('%Y-%m-%d %H:%M')} shares={','.join(SHARES)} count={len(lines)}\n")
    f.write("\n".join(lines))
os.replace(tmp, OUT)
print(len(lines))
