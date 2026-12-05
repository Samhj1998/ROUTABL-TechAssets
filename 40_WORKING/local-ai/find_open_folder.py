"""
title: 파일 찾아 폴더 열기
description: 외장 SSD2TB → NAS → Google Drive·내 Mac 순서로 파일·폴더를 찾아 Finder로 연다(찾기·열기만, 삭제·이동 없음)
version: 1.3.2
"""

import os
import re
import subprocess
import time
import unicodedata

HOME = os.path.expanduser("~")
# 1순위: 외장 SSD2TB (Spotlight 색인 꺼짐 → 직접 훑기). 무거운 폴더는 건너뜀
SSD = "/Volumes/SSD2TB"
SSD_SKIP = {"SteamLibrary", "VMs", "Library", "Applications", "Backups", "ROUTABL-PrivateEncrypted-Archives",
            "DiskSpeedTestTemp931496", ".Spotlight-V100", ".fseventsd", ".Trashes", ".DocumentRevisions-V100"}
# 2순위: NAS — 네트워크로 훑으면 느려서 매일 04:40 만드는 이름 목록(build_nas_index.py)만 검색
NAS_INDEX = os.path.join(HOME, ".open-webui", "nas_index.txt")
SKIP = ("/Library/Caches", "/.Trash", "/node_modules", "/.git/", "/ROUTABL-ChatGPT-Archive/", "/codex-logs/",
        "/20_ORIGINALS/")
STOP = {"폴더", "파일", "열어줘", "열어", "찾아줘", "찾아", "저장되어", "저장된", "있는", "보여줘", "좀"}
MONTH = re.compile(r"(\d{1,2})월")


def _nfc(s):
    return unicodedata.normalize("NFC", s)


def _variants(tok):
    m = MONTH.fullmatch(tok)
    if m:
        n = int(m.group(1))
        return [f"{n}월", f"-{n:02d}", f"_{n:02d}", f".{n:02d}", f"{n:02d}월"]
    if tok.startswith("전자") and len(tok) > 2:
        return [tok, tok[2:]]
    return [tok]


def _walk(root, words, skip=(), seconds=None):
    found, start = [], time.time()
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in skip and not x.startswith(".")]
        if seconds and time.time() - start > seconds:
            break
        for n in dirs + files:
            if any(w in _nfc(n) for w in words):
                found.append(_nfc(os.path.join(d, n)))
    return found


def _nas(words):
    try:
        with open(NAS_INDEX, encoding="utf-8") as f:
            return [ln.rstrip("\n") for ln in f if not ln.startswith("#") and any(w in os.path.basename(ln.rstrip("\n")) for w in words)]
    except OSError:
        return []


def _mdfind(q):
    try:
        out = subprocess.run(["mdfind", "-onlyin", HOME, q], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return []
    return [_nfc(p) for p in out.splitlines() if p and not any(s in p for s in SKIP)]


def _rank(cands, groups):
    return sorted(((sum(any(v in p for v in g) for g in groups), -len(p), p) for p in set(cands)), reverse=True)


class Tools:
    def __init__(self):
        pass

    def find_and_open_folder(self, keywords: str) -> str:
        """
        Find a file, folder, movie, video, photo or document stored on the user's Mac, external SSD or NAS, and open it in Finder.
        Use this whenever the user asks to find, open or show anything they saved (e.g. '태극기 휘날리며 영화 찾아줘', '11월 세금계산서 폴더 열어줘').
        :param keywords: Search words from the request separated by spaces, e.g. "11월 세원텍스 세금계산서"
        """
        toks = [t for t in re.split(r"\s+", _nfc(keywords).strip()) if len(t) >= 2 and t not in STOP]
        if not toks:
            return "검색어가 없습니다."
        groups = [_variants(t) for t in toks]
        words = [g[-1] for t, g in zip(toks, groups) if not MONTH.fullmatch(t)] or [toks[0]]
        need = min(2, len(groups))
        tiers = [
            ("외장 SSD2TB", lambda: _walk(SSD, words, SSD_SKIP) if os.path.isdir(SSD) else []),
            ("NAS", lambda: _nas(words)),
            ("Google Drive·내 Mac", lambda: [p for w in sorted(words, key=len, reverse=True)[:2] for p in _mdfind(w)]),
        ]
        for name, search in tiers:
            scored = _rank(search(), groups)
            if scored and scored[0][0] >= need:
                best = scored[0][2]
                subprocess.run(["open", best] if os.path.isdir(best) else ["open", "-R", best])
                top = "\n".join(f"- {s[2].replace(HOME, '~')}" for s in scored[:5])
                return f"[{name}]에서 찾아 Finder로 열었습니다: {best.replace(HOME, '~')}\n\n후보 목록:\n{top}"
        return f"'{keywords}'에 맞는 파일을 외장 SSD2TB, NAS, Google Drive·내 Mac 순서로 찾았지만 없습니다."
