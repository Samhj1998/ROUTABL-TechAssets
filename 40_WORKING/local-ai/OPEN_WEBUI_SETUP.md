# Open WebUI 설정은 DB 값이 우선 — 설치·고장 해결 메모 (LOCALAI-OWUI-01)

등록 2026-12-05 · v1.1.0(자동 실행·Dock·권한 추가) · 첫 사례: Mac Studio에 Open WebUI 0.13.5 + Ollama(gemma3:12b, bge-m3)

## 설치·실행
- 설치: `uv tool install --python 3.11 open-webui` (PY-UV-PIN-01)
- 실행: `DATA_DIR=~/.open-webui OLLAMA_BASE_URL=http://127.0.0.1:11434 nohup ~/.local/bin/open-webui serve --port 8080 > ~/.open-webui/server.log 2>&1 &`
- 주소 http://localhost:8080 · 데이터 `~/.open-webui/webui.db` · 첫 가입 계정 = 관리자
- 첫 실행은 내장 모델 다운로드로 1~2분 걸림(그동안 접속 안 됨)
- 자동 실행: `~/Library/LaunchAgents/com.digitopia.openwebui.plist`(사본: 이 폴더) — 로그인 시 시작, 꺼지면 재시작. 재시작 `launchctl kickstart -k gui/$(id -u)/com.digitopia.openwebui` (MAC-LAUNCHD-DOCK-01)
- Dock 아이콘: `/Applications/Open WebUI.app`(주소 여는 앱)
- 권한: 자동 실행된 Open WebUI는 Google Drive·외장 디스크를 못 봄 → `~/.local/share/uv/python/cpython-3.11.*/bin/python3.11`에 **전체 디스크 접근 권한**(시스템 설정, 사용자가 직접)
- 도구(파일 찾아 폴더 열기): LOCALAI-OWUI-TOOL-01

## 핵심 규칙: 설정은 첫 실행 뒤 DB가 우선
- 첫 실행 때 설정이 `webui.db`의 `config` 표에 저장된다. 이후에는 **환경변수(DEFAULT_MODELS 등)를 넣어도 무시**된다.
- 고치는 법: 서버 끄기 → DB 값 수정 → 다시 켜기
  ```
  pkill -f "open-webui serve"
  sqlite3 ~/.open-webui/webui.db "update config set value='...' where key='...';"
  ```
- 또는 화면의 관리자 설정에서 바꾼다.

## 겪은 에러 2개
| 에러 | 원인 | 해결(config 키) |
|---|---|---|
| `"bge-m3" does not support chat` | bge-m3는 검색(임베딩)용, 대화 불가인데 첫 모델로 선택됨 | `ui.default_models` = `"gemma3:12b"` |
| `gemma3:12b does not support tools` | 0.13부터 도구 호출을 모델에 직접 맡기는 방식(native)이 기본. gemma3는 도구 기능 없음 | `models.default_params` = `{"function_calling":"legacy"}` |

- 에러 난 예전 채팅에서 다시 보내도 같은 에러가 보일 수 있으니 **새 채팅**으로 확인.
