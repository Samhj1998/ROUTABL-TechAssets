"""
title: 파일 찾아 폴더 열기
description: 외장 SSD2TB → Google Drive·내 Mac → NAS 순서로 파일·폴더를 찾아 Finder로 연다(찾기·열기만, 삭제·이동 없음)
version: 1.1.0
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
# 3순위: NAS 공유 폴더(연결돼 있을 때만, 시간 제한). 쓰는 공유 폴더 경로를 넣는다
NAS_ROOTS = []
NAS_SECONDS = 20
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
        Find a file or folder on the user's Mac by keywords and open its folder in Finder.
        Use this whenever the user asks to open, find or show a folder or file.
        :param keywords: Search words from the request separated by spaces, e.g. "11월 세원텍스 세금계산서"
        """
        toks = [t for t in re.split(r"\s+", _nfc(keywords).strip()) if t and t not in STOP]
        if not toks:
            return "검색어가 없습니다."
        groups = [_variants(t) for t in toks]
        words = [g[-1] for t, g in zip(toks, groups) if not MONTH.fullmatch(t)] or [toks[0]]
        need = min(2, len(groups))
        tiers = [
            ("외장 SSD2TB", lambda: _walk(SSD, words, SSD_SKIP) if os.path.isdir(SSD) else []),
            ("Google Drive·내 Mac", lambda: [p for w in sorted(words, key=len, reverse=True)[:2] for p in _mdfind(w)]),
            ("NAS", lambda: [p for r in NAS_ROOTS if os.path.isdir(r) for p in _walk(r, words, seconds=NAS_SECONDS)]),
        ]
        for name, search in tiers:
            scored = _rank(search(), groups)
            if scored and scored[0][0] >= need:
                best = scored[0][2]
                subprocess.run(["open", best] if os.path.isdir(best) else ["open", "-R", best])
                top = "\n".join(f"- {s[2].replace(HOME, '~')}" for s in scored[:5])
                return f"[{name}]에서 찾아 Finder로 열었습니다: {best.replace(HOME, '~')}\n\n후보 목록:\n{top}"
        return f"'{keywords}'에 맞는 파일을 외장 SSD2TB, Google Drive·내 Mac, NAS 순서로 찾았지만 없습니다."
