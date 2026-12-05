# Open WebUI 도구 붙이기 — "파일 찾아 폴더 열기" (LOCALAI-OWUI-TOOL-01)

등록 2026-12-05 · 첫 사례: "11월 세원텍스 전자세금계산서 폴더 열어줘" → SSD2TB 원본 PDF를 Finder로 엶

## 개념
- 로컬 AI는 글만 다룬다. **도구(Tools)** = AI가 부르는 짧은 Python 프로그램(손 역할).
- gemma3는 도구 기능이 없지만 `function_calling: legacy`(LOCALAI-OWUI-01)면 Open WebUI가 대신 골라 실행 → 동작함. 답 문장이 어색하면 qwen3로 교체.

## 검색 순서(저장소 우선순위, 2026-12-05 · v1.2.0)
1. **외장 SSD2TB** — Spotlight 색인 꺼짐(`mdutil -s` = disabled) → os.walk 직접 훑기, 무거운 폴더(SteamLibrary·VMs·Library·Backups 등) 제외 → 0.4초
2. **NAS** — 매일 04:40 만드는 이름 목록만 검색(LOCALAI-NAS-INDEX-01). 직접 훑기는 너무 느림
3. **Google Drive·내 Mac** — `mdfind -onlyin ~`
- 순서 근거: Digitopia 저장공간 카드 결정(2026-12-05) — SSD·NAS는 실제 물리 저장소, Google Drive는 요금제에 따라 사라질 수 있는 바깥 사본
- 앞 순위에서 검색어 2개 이상 맞으면 거기서 멈춤. 못 맞추면 아무것도 열지 않고 "없음".
- 한글 파일명은 NFD/NFC가 섞이므로 비교 전 NFC로 맞춘다. "11월" → `11월, -11, _11` 등 변형도 비교.

## 등록(화면 없이)
- 소스: 이 폴더 `find_open_folder.py`, 등록 스크립트 `register_tool.py`
- 실행: `DATA_DIR=~/.open-webui FROM_INIT_PY=true WEBUI_SECRET_KEY="$(cat ~/.open-webui/.webui_secret_key)" ~/.local/share/uv/tools/open-webui/bin/python register_tool.py` → 서버 재시작
  - FROM_INIT_PY·비밀키 없으면 import 단계에서 실패
- 모델 기본 도구: model 표의 `meta.toolIds`에 도구 ID → 그 모델 고르면 자동으로 켜짐
- 손대기 전 `webui.db` 백업. 도구는 찾기·열기만(삭제·이동 금지).

## 고장 기록
- "아파트 단지 **앞**"의 한 글자 단어로 엉뚱한 폴더(역앞에 산다)가 열림 → 2글자 미만 검색어 제외(v1.3.2)
- 터미널 시험은 되는데 Open WebUI에선 엉뚱한 폴더 → launchd 프로세스 권한 부족(전체 디스크 접근 권한으로 해결)
- 실제 원본은 SSD2TB인데 Google Drive 사본이 열림 → 외장 디스크 Spotlight 꺼짐(직접 훑기 + 1순위로 해결)
