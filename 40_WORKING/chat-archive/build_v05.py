#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the reusable ROUTABL ChatGPT + Claude archive (V05).

Usage: build_v05.py CHATGPT_EXPORT_DIRECTORY CLAUDE_EXPORT_DIRECTORY OUTPUT_DIRECTORY
Both source exports and the V04 reference edition are read-only.
"""
from __future__ import annotations

import argparse, sys
import datetime as dt
import html
import json
import re
import shutil
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "2026-11-05" / "13_GUI_MARKDOWN_V04"
V02 = ROOT / "2026-12-06" / "11_GUI_PROJECTS_V02" / "classification.json"
LEDGER = REFERENCE / "restoration-ledger.json"
PROJECT_DATA = REFERENCE / "project-id-data.js"
ROUTABL_ID = "g-p-6a92532988c881918be08fc0ad4dbaed"
UNLINKED = "NO_PROJECT_ID_IN_EXPORT"


def kst(value: float | None) -> str:
    if not value:
        return "날짜 없음"
    zone = dt.timezone(dt.timedelta(hours=9))
    return dt.datetime.fromtimestamp(value, tz=zone).strftime("%Y-%m-%d %H:%M")


def text_parts(message: dict) -> str:
    return "\n".join(part for part in ((message.get("content") or {}).get("parts") or []) if isinstance(part, str)).strip()


def main_path(conversation: dict) -> list[dict]:
    mapping, current, result, seen = conversation.get("mapping") or {}, conversation.get("current_node"), [], set()
    while current and current in mapping and current not in seen:
        seen.add(current)
        node = mapping[current]
        if node.get("message"):
            result.append(node)
        current = node.get("parent")
    return list(reversed(result))


def all_messages(conversation: dict) -> list[dict]:
    return [node for node in (conversation.get("mapping") or {}).values() if node.get("message")]


def asset_name(asset_id: str, names: dict[str, str]) -> tuple[str, str] | None:
    source = asset_id + ".dat" if asset_id.startswith("file") else "file_" + asset_id + ".dat"
    if source not in names:
        return None
    return source, Path(source).stem + (Path(names[source]).suffix.lower() or ".bin")


def attachments(message: dict, names: dict[str, str]) -> list[tuple[str, str, str]]:
    result = []
    for item in (message.get("metadata") or {}).get("attachments") or []:
        resolved = asset_name(str(item.get("id") or ""), names)
        if resolved:
            source, output = resolved
            result.append((source, output, str(item.get("name") or names[source])))
    return result


def is_image(filename: str) -> bool:
    return Path(filename).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif"}


def inline_markdown(value: str) -> str:
    value = html.escape(value, quote=False)
    value = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r'<span class="md-image-ref">이미지: \1</span>', value)
    value = re.sub(r"\[([^\]]+)\]\((https?://[^ )]+)(?: [^)]+)?\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', value)
    value = re.sub(r"`([^`]+)`", r"<code>\1</code>", value)
    value = re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: "<strong>" + (m.group(1) or m.group(2)) + "</strong>", value)
    value = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])|(?<![\w_])_([^_\n]+)_(?![\w_])", lambda m: "<em>" + (m.group(1) or m.group(2)) + "</em>", value)
    return value


# 2026-12-08: ChatGPT 화면 부품 표시(<box> <badge> <button> <icon>)를 카드·배지·복사 버튼으로 바꾼다.
GX_RE = re.compile(r"<(/?)(box|badge|button|icon|br)\b((?:[^<>]|=>)*?)(/?)>", re.S)


def genui_prepare(value: str) -> tuple[str, list[str]]:
    if not re.search(r"</?(box|badge|button|icon)\b", value):
        return value, []
    tokens: list[str] = []
    def tok(markup: str) -> str:
        tokens.append(markup); return f"GXTOK{len(tokens)-1:04d}Z"
    value = re.sub(r"<badge\b[^>]*>(.*?)</badge>", lambda m: tok('<span class="gx-badge">' + html.escape(m.group(1).strip()) + "</span>"), value, flags=re.S)
    def button(m: re.Match) -> str:
        attrs, label = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip() or "복사"
        c = re.search(r'GenUI\.copy\(\s*["\'](.*?)["\']\s*\)', attrs, re.S)
        if not c: return tok('<span class="gx-badge">' + html.escape(label) + "</span>")
        return "\n\n" + tok('<button type="button" class="gx-copy" data-copy="' + html.escape(c.group(1), quote=True) + '">' + html.escape(label) + "</button>") + "\n\n"
    value = re.sub(r"<button\b((?:=>|[^<>])*)>(.*?)</button>", button, value, flags=re.S)
    value = re.sub(r"<box\b[^>]*>", lambda m: "\n\n" + tok('<div class="gx-box">') + "\n\n", value)
    value = re.sub(r"</box>", lambda m: "\n\n" + tok("</div>") + "\n\n", value)
    value = re.sub(r"<icon\b[^>]*/?>", "", value)
    value = re.sub(r"<br\s*/?>", "\n", value)
    return value, tokens


def genui_finish(rendered: str, tokens: list[str]) -> str:
    if not tokens: return rendered
    rendered = re.sub(r"<p>\s*(GXTOK\d{4}Z)\s*</p>", r"\1", rendered)
    return re.sub(r"GXTOK(\d{4})Z", lambda m: tokens[int(m.group(1))], rendered)


FIX_CSS = """.open-original{position:fixed;right:24px;bottom:24px;z-index:50;background:#191919;color:#fff;border-radius:999px;padding:12px 20px;font-size:15px;font-weight:600;text-decoration:none;box-shadow:0 4px 14px rgba(0,0,0,.18)}
.open-original:hover{background:#3c3c3c}
.thought-note{font-size:12px;color:#888;margin:4px 0 4px 4px}
.gx-box{border:1px solid #e3e3e3;border-radius:12px;padding:12px 16px;margin:10px 0;background:#fafafa}
.gx-badge{display:inline-block;background:#EAF3DE;color:#27500A;font-size:12px;padding:2px 10px;border-radius:8px;margin:2px 0}
.gx-copy{display:block;width:100%;margin:8px 0;padding:10px;border-radius:10px;border:0;background:#191919;color:#fff;font-size:14px;cursor:pointer}
.gx-copy.done{background:#3B6D11}
.source-badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:700}.source-chatgpt{background:#dff4e6;color:#176b3a}.source-claude{background:#fff0dc;color:#9a4c08}.claude-artifacts{margin:18px 0;padding:15px 18px;border:1px solid #f0c58a;border-radius:12px;background:#fffaf3}.claude-artifacts h2{margin:0 0 8px;font-size:17px}.claude-artifacts ul{margin:0;padding-left:20px}.claude-artifacts li{margin:5px 0}.claude-detail{margin:10px 0}.claude-detail summary{cursor:pointer;color:#666;font-size:13px}.claude-detail pre{white-space:pre-wrap;word-break:break-word;font-size:12px;background:#fafafa;padding:10px;border-radius:8px}
"""

FIX_JS = """document.addEventListener('click',function(e){var b=e.target.closest('.gx-copy');if(!b)return;var t=b.getAttribute('data-copy')||'';var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand('copy')}catch(x){}a.remove();if(!ok&&navigator.clipboard){navigator.clipboard.writeText(t)}var o=b.textContent;b.textContent='복사됨';b.classList.add('done');setTimeout(function(){b.textContent=o;b.classList.remove('done')},1500)});
"""


def markdown_html(value: str) -> str:
    """Offline, safe renderer for the V04 elements: headings, lists, code and tables."""
    lines, out, i = value.replace("\r\n", "\n").replace("\r", "\n").split("\n"), [], 0
    def table_row(line: str, tag: str) -> str:
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        return "<tr>" + "".join(f"<{tag}>{inline_markdown(cell)}</{tag}>" for cell in cells) + "</tr>"
    while i < len(lines):
        line = lines[i]
        if not line.strip(): i += 1; continue
        if line.startswith("```"):
            lang, block = line[3:].strip(), []; i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i]); i += 1
            if i < len(lines): i += 1
            cls = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            out.append("<pre><code" + cls + ">" + html.escape("\n".join(block)) + "</code></pre>"); continue
        m = re.match(r"^(#{1,6})\s+(.+)$", line)
        if m:
            level = len(m.group(1)); out.append(f"<h{level}>{inline_markdown(m.group(2))}</h{level}>"); i += 1; continue
        if i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]) and line.strip().strip("|").count("|") >= 1:
            rows = ["<div class=\"md-table-scroll\"><table><thead>" + table_row(line, "th") + "</thead><tbody>"]; i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip(): rows.append(table_row(lines[i], "td")); i += 1
            out.append("".join(rows) + "</tbody></table></div>"); continue
        if re.match(r"^\s*([-*+])\s+", line) or re.match(r"^\s*\d+[.)]\s+", line):
            ordered = bool(re.match(r"^\s*\d+[.)]\s+", line)); tag = "ol" if ordered else "ul"; items = []
            pattern = r"^\s*\d+[.)]\s+(.*)$" if ordered else r"^\s*[-*+]\s+(.*)$"
            while i < len(lines):
                match = re.match(pattern, lines[i])
                if not match: break
                items.append("<li>" + inline_markdown(match.group(1)) + "</li>"); i += 1
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>"); continue
        if line.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i][1:].lstrip()); i += 1
            out.append("<blockquote><p>" + inline_markdown("\n".join(block)).replace("\n", "<br>\n") + "</p></blockquote>"); continue
        if re.match(r"^\s{0,3}([-*_])(?:\s*\1){2,}\s*$", line): out.append("<hr>"); i += 1; continue
        block = [line]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,6}\s|```|\s*[-*+]\s+|\s*\d+[.)]\s+|>)", lines[i]):
            block.append(lines[i]); i += 1
        out.append("<p>" + inline_markdown("\n".join(block)).replace("\n", "<br>\n") + "</p>")
    return "\n".join(out) or "<p></p>"


def message_html(message: dict, asset_names: dict[str, str], seen: list[str]) -> str:
    role = (message.get("author") or {}).get("role")
    who = "나" if role == "user" else ("ChatGPT" if role == "assistant" else role)
    content = text_parts(message)
    items = attachments(message, asset_names)
    if not content and not items:
        # 2026-12-08: 생각 요약·도구 기록은 내보내기에 내용이 없어 빈 칸이 됨 → 빼고, 생각 시간만 한 줄로
        ctype = (message.get("content") or {}).get("content_type")
        if ctype == "reasoning_recap":
            recap = str((message.get("content") or {}).get("content") or "생각함").strip()
            return '<div class="thought-note">생각함 · ' + html.escape(recap) + "</div>"
        return ""
    prepared, gx = genui_prepare(content)
    body = '<section class="message ' + html.escape(str(role)) + '"><div class="message-head"><span class="who">' + html.escape(str(who)) + '</span><span class="time">' + html.escape(kst(message.get("create_time"))) + '</span></div><div class="message-content markdown-body">' + genui_finish(markdown_html(prepared), gx) + "</div>"
    if items:
        body += '<div class="attachment-area">'
        for source, output, label in items:
            seen.append(source); href = "../assets/" + html.escape(output, quote=True)
            body += '<a class="attachment-card" href="' + href + '" target="_blank" rel="noopener">'
            if is_image(output): body += '<img loading="lazy" src="' + href + '" alt="' + html.escape(label, quote=True) + '">'
            body += '<span class="attachment-label">첨부 · ' + html.escape(label) + "</span></a>"
        body += "</div>"
    return body + "</section>"


def page_html(conv: dict, record: dict, asset_names: dict[str, str]) -> tuple[str, int, int, list[str]]:
    path, all_nodes, used = main_path(conv), all_messages(conv), []
    messages = [message_html(n["message"], asset_names, used) for n in path if (n["message"].get("author") or {}).get("role") in {"user", "assistant", "tool", "system"}]
    pid = record.get("project_id")
    project = record["project"]
    label = "v0.3 · 공식 데이터의 프로젝트 ID 확인" if pid else "v0.3 · 공식 데이터에 프로젝트 ID 없음"
    caution = "실제 프로젝트명은 과거 URL로 확인 · 현재 표시명 재확인 필요" if pid else "이 채팅은 프로젝트를 추정하지 않습니다. 실제 소속은 별도 확인 필요"
    pid_text = pid or "(원본에 없음)"
    restore = ""
    if record.get("v04_user_confirmed_restored"):
        restore = '<div class="restore-note"><strong>2026-11-06 사용자 복원 확인</strong> · 새 내보내기의 원본 ID와 대조됨<div>이 표시는 2026-11-06 사용자의 복원 확인 기록입니다. 이번 공식 내보내기의 원본 날짜·소속 필드는 변경하지 않았습니다.</div></div>'
    title, cid = str(conv.get("title") or "(제목 없음)"), str(conv.get("id") or conv.get("conversation_id") or "")
    doc = """<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><meta name=\"referrer\" content=\"no-referrer\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; script-src 'self'; connect-src 'none'; base-uri 'none'; object-src 'none'; form-action 'none'\"><title>{title}</title><link rel=\"stylesheet\" href=\"../style.css\"><link rel=\"stylesheet\" href=\"../project-style.css\"><link rel=\"stylesheet\" href=\"../v03-style.css\"><link rel=\"stylesheet\" href=\"../v04-style.css\"><link rel=\"stylesheet\" href=\"../archive-fix.css\"><script src=\"../archive-fix.js\" defer></script></head><body><a class=\"open-original\" href=\"https://chatgpt.com/c/{cid}\" target=\"_blank\" rel=\"noopener\">ChatGPT에서 이 채팅 열기 ↗</a><div class=\"topbar\"><a class=\"brand\" href=\"../index.html\">ROUTABL <span>Archive</span><small>ChatGPT 공식 데이터 내보내기</small></a><a class=\"toplink\" href=\"../index.html\">← 대화 목록</a><a class=\"toplink\" href=\"https://chatgpt.com/c/{cid}\" target=\"_blank\" rel=\"noopener\">원래 채팅 열기</a></div><main><a class=\"back\" href=\"../index.html\">← 전체 대화로 돌아가기</a><div class=\"project-classification\"><span class=\"class-label\">{label}</span><span class=\"class-caution\">{caution}</span><div class=\"class-explanation\">프로젝트: {project} · ID: {pid} · 내보내기 당시 {archived}</div><div class=\"class-explanation\">이전 v0.2 제목 추정: {group} (참고용, 원래 소속 증거 아님)</div></div>{restore}<header class=\"chat-header\"><div class=\"eyebrow\">대화 원문 · {date}</div><h1>{title}</h1><div class=\"chips\"><span class=\"pill\">현재 흐름 {main}건</span><span class=\"pill neutral\">기타 분기 {alt}건</span><span class=\"pill neutral\">첨부 확인 {attachments}건</span></div><div class=\"muted\">원본 ID: {cid}</div></header>{body}</main></body></html>""".format(title=html.escape(title), cid=html.escape(cid, quote=True), label=label, caution=caution, project=html.escape(project["display_name"]), pid=html.escape(pid_text), archived="보관됨" if conv.get("is_archived") else "일반", group=html.escape(record["v02_inferred_group"]), restore=restore, date=kst(conv.get("update_time")), main=len(path), alt=max(0, len(all_nodes)-len(path)), attachments=len(used), body="".join(messages))
    doc = doc.replace('대화 원문 · ', '대화 원문 · <span class="source-badge source-chatgpt">ChatGPT</span> · ', 1)
    return doc, len(path), max(0, len(all_nodes)-len(path)), used


def iso_timestamp(value: str | None) -> float:
    if not value: return 0
    try: return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError: return 0


def claude_segments(message: dict) -> tuple[str, list[tuple[str, str]], list[str]]:
    text, folded, files = [], [], []
    for item in message.get("content") or []:
        typ = item.get("type")
        if typ == "text": text.append(str(item.get("text") or ""))
        elif typ in {"thinking", "tool_use", "tool_result"}:
            raw = item.get("text") or item.get("content") or item.get("name") or item.get("result") or ""
            value = raw if isinstance(raw, str) else "[구조화된 기록]"
            folded.append((typ, value[:500]))
        elif typ in {"image", "document"}:
            files.append((typ, str(item.get("name") or item.get("filename") or "")))
    images = sum(1 for k, _ in files if k == "image")
    for item in (message.get("attachments") or []) + (message.get("files") or []):
        name = str(item.get("name") or item.get("file_name") or item.get("filename") or "파일")
        if images and is_image(name): images -= 1; continue  # 같은 사진이 image 블록과 files에 두 번 나오는 경우
        files.append(("file", name))
    return "\n".join(text).strip() or str(message.get("text") or "").strip(), folded, files



# 2026-12-11: Claude 내보내기에는 올린 사진·파일 원본이 없다 → 자리 카드 + Mac 캡처 폴더에서 시각으로 짝 찾기
SHOT_DIR = Path("/Volumes/SSD2TB/스크린샷")
SHOT_WINDOW = 600  # 메시지 보낸 시각 10분 전까지 찍은 캡처
SHOTS: list[tuple[float, Path]] = []
USED_SHOTS: set[Path] = set()
OUT_DIR: Path | None = None


def load_shots() -> None:
    zone = dt.timezone(dt.timedelta(hours=9))
    if not SHOT_DIR.is_dir(): return
    for f in SHOT_DIR.iterdir():
        if not is_image(f.name): continue
        m = re.search(r"(\d{4})-(\d\d)-(\d\d) (오전|오후) (\d{1,2})\.(\d\d)\.(\d\d)", f.name)
        if m:
            y, mo, d, ap, h, mi, se = m.groups(); h = int(h) % 12 + (12 if ap == "오후" else 0)
            ts = dt.datetime(int(y), int(mo), int(d), h, int(mi), int(se), tzinfo=zone).timestamp()
        else:
            ts = f.stat().st_mtime
        SHOTS.append((ts, f))
    SHOTS.sort()


def sent_ts_of(shot: Path) -> float:
    return next(ts for ts, f in SHOTS if f == shot)


def claude_files_html(files: list[tuple[str, str]], message: dict, who: str) -> str:
    out, sent = "", iso_timestamp(message.get("created_at"))
    for kind, name in files:
        shot = None
        if kind == "image" and who == "나" and OUT_DIR is not None:
            cands = [(sent - ts, f) for ts, f in SHOTS if 0 <= sent - ts <= SHOT_WINDOW and f not in USED_SHOTS]
            if cands: shot = min(cands)[1]; USED_SHOTS.add(shot)
        if shot is not None:
            safe = "shot-" + dt.datetime.fromtimestamp(sent_ts_of(shot), dt.timezone(dt.timedelta(hours=9))).strftime("%Y%m%d-%H%M%S") + shot.suffix.lower()  # 한글 파일명(자모 분해)은 Safari가 못 찾음 → 영문 이름으로
            target = OUT_DIR / "assets" / "claude-shots" / safe
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(shot, target)
            href = "../assets/claude-shots/" + safe
            out += '<div class="attachment-area"><a class="attachment-card" href="' + href + '" target="_blank" rel="noopener"><img loading="lazy" src="' + href + '" alt="캡처"><span class="attachment-label">캡처 연결(시각으로 추정) · ' + html.escape(shot.name) + "</span></a></div>"
        elif kind == "image":
            out += '<div class="claude-file">📷 사진 1장 · Claude 내보내기에 원본 없음' + (" · " + html.escape(name) if name else "") + "</div>"
        else:
            out += '<div class="claude-file">📎 ' + html.escape(name or "파일") + " · 원본 없음</div>"
    return out

def claude_page_html(conv: dict) -> tuple[str, int, int]:
    cid, title = str(conv.get("uuid") or ""), str(conv.get("name") or "(제목 없음)")
    blocks, searchable, markdown = [], [], 0
    for message in conv.get("chat_messages") or []:
        content, folded, files = claude_segments(message); searchable.append(content)
        rendered = markdown_html(content)
        if "<table" in rendered or "<ul>" in rendered or "<ol>" in rendered: markdown += 1
        who = "나" if message.get("sender") == "human" else "Claude"
        body = '<section class="message ' + ("user" if who == "나" else "assistant") + '"><div class="message-head"><span class="who">' + who + '</span><span class="source-badge source-claude">Claude</span><span class="time">' + html.escape(kst(iso_timestamp(message.get("created_at")))) + '</span></div><div class="message-content markdown-body">' + rendered + '</div>'
        for typ, value in folded:
            body += '<details class="claude-detail"><summary>' + html.escape(typ) + '</summary><pre>' + html.escape(value) + '</pre></details>'
        body += claude_files_html(files, message, who)
        blocks.append(body + "</section>")
    doc = """<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><meta name=\"referrer\" content=\"no-referrer\"><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; script-src 'self'; connect-src 'none'; base-uri 'none'; object-src 'none'; form-action 'none'\"><title>{title}</title><link rel=\"stylesheet\" href=\"../style.css\"><link rel=\"stylesheet\" href=\"../project-style.css\"><link rel=\"stylesheet\" href=\"../v03-style.css\"><link rel=\"stylesheet\" href=\"../v04-style.css\"><link rel=\"stylesheet\" href=\"../archive-fix.css\"></head><body><a class=\"open-original\" href=\"https://claude.ai/chat/{cid}\" target=\"_blank\" rel=\"noopener\">Claude에서 이 채팅 열기 ↗</a><div class=\"topbar\"><a class=\"brand\" href=\"../index.html\">ROUTABL <span>Archive</span><small>Claude 내보내기</small></a><a class=\"toplink\" href=\"../index.html\">← 대화 목록</a><a class=\"toplink\" href=\"https://claude.ai/chat/{cid}\" target=\"_blank\" rel=\"noopener\">원래 채팅 열기</a></div><main><a class=\"back\" href=\"../index.html\">← 전체 대화로 돌아가기</a><header class=\"chat-header\"><div class=\"eyebrow\">대화 원문 · <span class=\"source-badge source-claude\">Claude</span> · {date}</div><h1>{title}</h1><div class=\"chips\"><span class=\"pill\">메시지 {count}건</span></div><div class=\"muted\">원본 ID: {cid}</div></header>{body}</main></body></html>""".format(title=html.escape(title), cid=html.escape(cid, quote=True), date=kst(iso_timestamp(conv.get("updated_at"))), count=len(conv.get("chat_messages") or []), body="".join(blocks))
    return doc, len(conv.get("chat_messages") or []), markdown


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("chatgpt_dir", type=Path); parser.add_argument("claude_dir", type=Path); parser.add_argument("output_dir", type=Path); args = parser.parse_args()
    source, claude_source, output = args.chatgpt_dir.resolve(), args.claude_dir.resolve(), args.output_dir.resolve()
    if output.exists() and not (output / "chats").is_dir(): raise SystemExit(f"Refusing to overwrite existing output: {output}")
    if not source.is_dir() or not claude_source.is_dir() or not REFERENCE.is_dir(): raise SystemExit("ChatGPT export, Claude export, or V04 reference not found")
    conversations = []
    for path in sorted(source.glob("conversations-*.json")): conversations.extend(json.loads(path.read_text(encoding="utf-8")))
    conversations.sort(key=lambda c: c.get("update_time") or 0, reverse=True)
    claude_conversations = json.loads((claude_source / "conversations.json").read_text(encoding="utf-8"))
    v02 = json.loads(V02.read_text(encoding="utf-8"))["conversations"]
    old_ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    old_projects = json.loads(PROJECT_DATA.read_text(encoding="utf-8").split("=", 1)[1].rstrip(";\n"))["projects"]
    project_meta = {p["project_id"]: {k:v for k,v in p.items() if k not in {"count", "source_export_count", "v04_user_reported_added_count", "v04_user_confirmed_restored_count"}} for p in old_projects if p["project_id"] != UNLINKED}
    fallback = {"display_name":"프로젝트명 확인 필요", "name_status":"NAME_UNVERIFIED", "name_evidence":"ID와 채팅 소속은 공식 내보내기로 확인, 실제 이름 미확인", "topic_hint":"새 프로젝트 ID", "label_number":99, "direct_id_from_export":True, "status_note":"실제 계정의 현재 표시명은 실시간 검증 전"}
    confirmations = {r["conversation_id"]: r for r in old_ledger.get("user_confirmation_records", [])}
    names = json.loads((source / "conversation_asset_file_names.json").read_text(encoding="utf-8"))
    export_date = kst(max(c.get("update_time") or 0 for c in conversations)).split(" ")[0]
    records, search, copied, attachment_count, markdown_pages = {}, [], set(), 0, 0
    output.mkdir(parents=True, exist_ok=True); (output / "chats").mkdir(exist_ok=True); (output / "assets").mkdir(exist_ok=True)
    global OUT_DIR; OUT_DIR = output; load_shots()
    for name in ("index.html", "app.js", "style.css", "project-style.css", "v03-style.css", "v04-style.css"): shutil.copy2(REFERENCE / name, output / name)
    (output / "archive-fix.css").write_text(FIX_CSS, encoding="utf-8"); (output / "archive-fix.js").write_text(FIX_JS, encoding="utf-8")
    for index, conv in enumerate(conversations, 1):
        cid, title, pid = str(conv.get("id") or conv.get("conversation_id")), str(conv.get("title") or "(제목 없음)"), conv.get("conversation_template_id")
        inferred = v02.get(cid, {"group":"review", "evidence":"새 내보내기 제목 분류 없음"})
        record = {"id":cid, "title":title, "source":"ChatGPT", "project_id":pid, "project_relation_basis":"OFFICIAL_EXPORT_CONVERSATION_TEMPLATE_ID" if pid else "ABSENT_IN_OFFICIAL_EXPORT", "export_archived":bool(conv.get("is_archived")), "v02_inferred_group":inferred["group"], "v02_inference_evidence":inferred["evidence"]}
        if cid in confirmations:
            record.update({"v04_user_confirmed_restored":True, "v04_user_reported_date_kst":confirmations[cid]["statement_date_kst"], "v04_confirmation_class":confirmations[cid]["evidence_class"]})
            if not pid: record["effective_project_id"] = confirmations[cid]["user_reported_project_id"]
        effective = record.get("effective_project_id") or pid or UNLINKED
        record["project"] = project_meta.get(effective, fallback if effective != UNLINKED else {"display_name":"프로젝트 ID 없음"})
        filename = f"{index:04d}-{cid}.html"; page_path = output / "chats" / filename
        doc, main_count, alt_count, used = page_html(conv, record, names)
        if "<table" in doc or "<ul>" in doc or "<ol>" in doc: markdown_pages += 1
        page_path.write_text(doc, encoding="utf-8")
        for source_name in used:
            if source_name not in copied and (source / source_name).is_file():
                resolved = asset_name(Path(source_name).stem, names)
                if resolved: shutil.copy2(source / source_name, output / "assets" / resolved[1]); copied.add(source_name); attachment_count += 1
        records[cid] = {k:v for k,v in record.items() if k != "project"}
        path = main_path(conv); main_text = "\n".join(text_parts(n["message"]) for n in path); preview = next((text_parts(n["message"]) for n in path if text_parts(n["message"])), "")[:280]
        search.append({"id":cid,"source":"ChatGPT","file":filename,"title":title,"titleNorm":title,"dateKst":kst(conv.get("update_time")),"updated":conv.get("update_time") or 0,"preview":preview,"mainCount":main_count,"alternativeCount":alt_count,"attachmentCount":len(set(used)),"search":main_text,"searchNorm":main_text.casefold()})
    claude_project = "CLAUDE"
    project_meta[claude_project] = {"display_name":"Claude", "name_status":"SOURCE_GROUP", "name_evidence":"Claude 내보내기", "topic_hint":"Claude 대화", "label_number":100, "direct_id_from_export":True, "status_note":"프로젝트 정보가 없어 출처별로 묶음"}
    for offset, conv in enumerate(claude_conversations, len(conversations) + 1):
        cid, title = str(conv.get("uuid") or ""), str(conv.get("name") or "(제목 없음)")
        filename = f"{offset:04d}-claude-{cid}.html"
        doc, message_count, page_markdown = claude_page_html(conv)
        (output / "chats" / filename).write_text(doc, encoding="utf-8")
        markdown_pages += page_markdown
        record = {"id":cid,"title":title,"source":"Claude","project_id":claude_project,"project_relation_basis":"CLAUDE_SOURCE_GROUP","export_archived":False,"v02_inferred_group":"Claude","v02_inference_evidence":"프로젝트 정보 없음"}
        records[cid] = record
        full_text = "\n".join(claude_segments(m)[0] for m in conv.get("chat_messages") or [])
        preview = next((claude_segments(m)[0] for m in conv.get("chat_messages") or [] if claude_segments(m)[0]), "")[:280]
        updated = iso_timestamp(conv.get("updated_at"))
        search.append({"id":cid,"source":"Claude","file":filename,"title":title,"titleNorm":title,"dateKst":kst(updated),"updated":updated,"preview":preview,"mainCount":message_count,"alternativeCount":0,"attachmentCount":0,"search":full_text,"searchNorm":full_text.casefold()})
    counts = Counter((r.get("effective_project_id") or r["project_id"] or UNLINKED) for r in records.values())
    projects = []
    for key, count in counts.most_common():
        base = project_meta.get(key, {"project_id":UNLINKED,"display_name":"프로젝트 ID 없음","name_status":"NOT_EXPORTED","name_evidence":"공식 내보내기에 프로젝트 ID 없음","topic_hint":"원래 소속 미확인","label_number":0,"direct_id_from_export":False,"status_note":"삭제나 미소속으로 단정하지 않음"})
        projects.append({**base, "project_id":key, "count":count})
    data = {"projects":projects,"conversations":records}
    (output / "project-id-data.js").write_text("window.ROUTABL_PROJECT_ID_DATA=" + json.dumps(data, ensure_ascii=False, separators=(",",":")) + ";\n", encoding="utf-8")
    (output / "search-data.js").write_text("window.ROUTABL_CHATS=" + json.dumps(search, ensure_ascii=False, separators=(",",":")) + ";\n", encoding="utf-8")
    linked, confirmed = sum(bool(r["project_id"]) for r in records.values() if r.get("source") == "ChatGPT"), sum(bool(r.get("v04_user_confirmed_restored")) for r in records.values())
    ledger = {"schema":"routabl-v04-export-and-user-confirmed-restoration","source_snapshot":export_date,"data_source":"OFFICIAL_ZIP_CONVERSATIONS_JSON_CONVERSATION_TEMPLATE_ID","current_account_live_verified":False,"total_chats":len(records),"linked_chats":linked,"no_project_id":len(records)-linked,"projects":projects,"conversations":records,"previous_v04_source_snapshot":old_ledger.get("source_snapshot"),"user_confirmation_records":[confirmations[cid] for cid in records if cid in confirmations],"generated_kst":kst(dt.datetime.now().timestamp()),"markdown_html_pages":markdown_pages}
    (output / "restoration-ledger.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    artifacts = json.loads((claude_source / "artifacts" / "artifacts.json").read_text(encoding="utf-8")).get("artifacts", [])
    artifact_html = '<section class="claude-artifacts"><h2>Claude 아티팩트</h2><ul>' + ''.join('<li><a href="' + html.escape(str(a.get("link") or ""), quote=True) + '" target="_blank" rel="noopener">' + html.escape(str(a.get("title") or "(제목 없음)")) + '</a></li>' for a in artifacts) + '</ul></section>'
    index = (output / "index.html").read_text(encoding="utf-8").replace("2026.11.05", "2026.12.10").replace("398", str(len(records))).replace("공식 ChatGPT 내보내기 기반", "ChatGPT · Claude 내보내기 기반").replace("프로젝트 복원 · Markdown 서식 개선", "통합 대화 아카이브 · Markdown 서식 개선")
    index = index.replace('<label class="toggle"><input id="titleOnly" type="checkbox">제목만</label>', '<label class="toggle"><input id="titleOnly" type="checkbox">제목만</label><select class="select" id="sourceFilter" aria-label="출처 필터"><option value="all">출처 전체</option><option value="ChatGPT">ChatGPT</option><option value="Claude">Claude</option></select>')
    index = index.replace('<div class="notice"><strong>사용법:', artifact_html + '<div class="notice"><strong>사용법:')
    (output / "index.html").write_text(index, encoding="utf-8")
    app = (output / "app.js").read_text(encoding="utf-8").replace("398", str(len(records)))
    app = app.replace('const titleOnly=el("titleOnly"),count=', 'const titleOnly=el("titleOnly"),sourceFilter=el("sourceFilter"),count=')
    app = app.replace('if(selected!=="ALL"&&projOf(record)!==selected)return false;', 'if(selected!=="ALL"&&projOf(record)!==selected)return false;\n     if(sourceFilter.value!=="all"&&ch.source!==sourceFilter.value)return false;')
    app = app.replace('for(const s of [ch.dateKst,String(ch.mainCount)+"개 메시지",c.export_archived?', 'const sourceBadge=document.createElement("span");sourceBadge.className="source-badge "+(ch.source==="Claude"?"source-claude":"source-chatgpt");sourceBadge.textContent=ch.source||"ChatGPT";meta.append(sourceBadge);\n     for(const s of [ch.dateKst,String(ch.mainCount)+"개 메시지",c.export_archived?')
    app = app.replace('for(const c of [order,archived,titleOnly,restored])', 'for(const c of [order,archived,titleOnly,restored,sourceFilter])')
    app = app.replace('count.textContent="검색 결과 "+rows.length+"건 · 전체 398건 · 원본 프로젝트 ID 199건 · 사용자 추가 분류 2건 · 복원 확인 20건";', 'count.textContent="검색 결과 "+rows.length+"건 · 전체 "+chats.length+"건 · ChatGPT 398건 · Claude 153건";')
    (output / "app.js").write_text(app, encoding="utf-8")
    print(json.dumps({"conversations":len(records),"chatgpt_conversations":len(conversations),"claude_conversations":len(claude_conversations),"claude_original_links":len(claude_conversations),"claude_empty_conversations":sum(not c.get("chat_messages") for c in claude_conversations),"markdown_pages":markdown_pages,"attachments":attachment_count,"artifacts":len(artifacts)}, ensure_ascii=False))




def polish(output: Path) -> None:
    """2026-12-10 Claude 보완: 11-05 고정 문구를 실제 숫자로, Claude 대화의 ChatGPT용 표식 정리, 출처 배지 CSS 연결."""
    t = (output / "search-data.js").read_text(encoding="utf-8")
    data = json.loads(t[t.index("["):t.rindex("]") + 1])
    total = len(data); g = sum(1 for d in data if d.get("source") != "Claude"); c = total - g
    def rep(text, old, new):
        if text.count(old) != 1: raise SystemExit(f"polish: 바꿀 문구를 못 찾음({text.count(old)}): {old[:60]}")
        return text.replace(old, new)
    idx = (output / "index.html").read_text(encoding="utf-8")
    idx = rep(idx, '<link rel="stylesheet" href="v04-style.css">', '<link rel="stylesheet" href="v04-style.css"><link rel="stylesheet" href="archive-fix.css">')
    hero = (f'<section class="hero"><div><div class="eyebrow">CHATGPT · CLAUDE CONVERSATION MIRROR</div>'
            f'<h1>통합 대화 아카이브</h1><p class="muted">ChatGPT와 Claude 공식 내보내기를 한곳에서 찾고, 대화마다 원래 채팅으로 바로 갑니다.</p>'
            f'</div><div class="stats"><div class="stat"><strong>{total}</strong><span>전체 대화</span></div>'
            f'<div class="stat"><strong>{g}</strong><span>ChatGPT</span></div><div class="stat"><strong>{c}</strong><span>Claude</span></div></div></section>')
    idx = re.sub(r'<section class="hero">.*?</section>', lambda m: hero, idx, count=1, flags=re.S)
    idx = re.sub(r'<div class="proof-warning">.*?</div>', lambda m: (f'<div class="proof-warning"><strong>출처 구분:</strong> ChatGPT {g}개는 공식 내보내기의 프로젝트 ID로 묶었고, '
            f'Claude {c}개는 내보내기에 프로젝트 정보가 없어 "Claude" 한 묶음입니다. Claude 대화의 사진·파일 원본은 내보내기에 들어 있지 않아 이름만 표시합니다.</div>'), idx, count=1, flags=re.S)
    (output / "index.html").write_text(idx, encoding="utf-8")
    app = (output / "app.js").read_text(encoding="utf-8")
    app = rep(app, 'pr.textContent=p.project_id==="ALL"?"327개 전체 대화"', f'pr.textContent=p.project_id==="CLAUDE"?"Claude 공식 내보내기 · 원래 채팅 링크":p.project_id==="ALL"?"{total}개 전체 대화"')
    app = rep(app, 'subtitle.textContent=p?(', 'subtitle.textContent=p&&p.project_id==="CLAUDE"?"Claude 공식 내보내기 대화(프로젝트 정보 없음)":p?(')
    app = rep(app, '"원본 프로젝트 ID로 그룹화한 327개 대화"', f'"ChatGPT {g}개 · Claude {c}개, 전체 {total}개 대화"')
    app = rep(app, '"검색 결과 "+rows.length+"건 · 전체 327건 · 원본 프로젝트 ID 164건 · 사용자 추가 분류 2건 · 복원 확인 21건"', f'"검색 결과 "+rows.length+"건 · 전체 {total}건 (ChatGPT {g} · Claude {c})"')
    app = rep(app, 'c.export_archived?"11/05 보관":"11/05 일반"]){', 'ch.source==="Claude"?"":(c.export_archived?"11/05 보관":"11/05 일반")].filter(Boolean)){')
    app = rep(app, 'status.textContent=c.project_id?"공식 내보내기 ID 확인":', 'if(ch.source==="Claude")status.classList.add("src-claude");status.textContent=ch.source==="Claude"?"Claude 내보내기":c.project_id?"공식 내보내기 ID 확인":')
    app = rep(app, 'labels.append(status,group);', 'if(ch.source==="Claude")labels.append(status);else labels.append(status,group);')
    app = rep(app, 'diff.textContent=!c.project_id?', 'diff.textContent=ch.source==="Claude"?"Claude 공식 내보내기 · 대화 페이지에서 \'Claude에서 이 채팅 열기\'로 원래 채팅 이동":!c.project_id?')
    app = rep(app, 'card.append(sym,body);frag.append(card);', 'card.append(sym,body);card.style.cursor="pointer";card.addEventListener("click",e=>{if(e.target.closest("a,button,input,select,textarea,label"))return;location.href=a.href;});frag.append(card);')  # 2026-12-11: 카드 어디를 눌러도 대화 열기
    app = 'if(/^#open=/.test(location.hash)){location.replace(decodeURIComponent(location.hash.slice(6)));}\n' + app  # 2026-12-11: index.html#open=chats/파일 → 그 대화로 (Safari가 위 폴더까지 읽게 목록을 거쳐 엶)
    (output / "app.js").write_text(app, encoding="utf-8")
    css = output / "archive-fix.css"
    css.write_text(css.read_text(encoding="utf-8") + "\n.project-indicator.src-claude{background:#fff0dc;color:#9a4c08;border-color:#f0c58a}.source-badge{margin-right:4px}.claude-file{margin:8px 0;padding:8px 12px;border:1px dashed #d8c3a5;border-radius:10px;background:#fffaf3;color:#7a5a2e;font-size:13px}\n", encoding="utf-8")
    print(json.dumps({"polish": "ok", "total": total, "chatgpt": g, "claude": c}, ensure_ascii=False))


if __name__ == "__main__":
    main(); polish(Path(sys.argv[3]))

