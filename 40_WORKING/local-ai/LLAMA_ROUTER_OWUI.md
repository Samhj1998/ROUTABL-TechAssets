# llama.cpp 라우터를 Mac 서비스로 — 부르면 켜고 5분 쉬면 내림, Open WebUI 연결 (LOCALAI-LLAMA-ROUTER-01)

등록 2026-12-12 · v1.0.0 · 첫 사례: Qwen4(LOCALAI-LLAMA-LAZY-01)를 Open WebUI 기본 모델 + 문서 장부(worktag.py)가 같이 사용

## 왜
- llama-server를 상시로 띄우면 22GB를 계속 차지하고, 따로 띄우면 장부·대화창이 각각 올려 두 벌이 될 수 있다.
- llama.cpp 자체 라우터 모드(추가 다운로드 없음, llama-swap 대신)로 접수창구 하나만 상시 실행 → 요청 때 모델을 켜고, 쉬면 내린다. `--models-max 1`이라 두 벌이 안 뜬다.

## 파일
- 모델 목록: `~/Digitopia/도구/로컬AI/qwen4_router.ini` (사본: 이 폴더 qwen4_router.ini) — `[qwen4]` 아래 model·mmproj·lazy-mode·ctx-size·n-gpu-layers·jinja·`sleep-idle-seconds = 300`·`reasoning = off`
- Mac 서비스: `~/Library/LaunchAgents/com.digitopia.qwen4router.plist` (사본: 이 폴더) — `llama-server --models-preset <ini> --models-max 1 --host 127.0.0.1 --port 8090`

## 쓰는 법
- 요청에 `"model":"qwen4"`를 반드시 넣는다(라우터가 이 이름으로 모델을 고름)
- 상태: `curl -s localhost:8090/v1/models` → status.value = loaded/unloaded
- 즉시 내리기(메모리 반환): `curl -X POST localhost:8090/models/unload -d '{"model":"qwen4"}'` — AI 가드가 메모리 부족 때 사용
- 재시작: `launchctl kickstart -k gui/$(id -u)/com.digitopia.qwen4router`

## Open WebUI 연결(설정은 DB 우선 — LOCALAI-OWUI-01)
- `webui.db`의 config 표: `openai.api_base_urls`=`["http://127.0.0.1:8090/v1"]`, `openai.api_keys`=`["none"]`, `openai.api_configs`=`{"0":{"enable":true,...}}`, 기본 모델 `ui.default_models`=`"qwen4"` → Open WebUI 재시작
- 바꾸기 전 `webui.db` 백업

## 겪은 문제
| 증상 | 원인 | 해결 |
|---|---|---|
| launchd 서비스가 종료 코드 78로 바로 꺼짐, 로그 없음 | WorkingDirectory·로그 파일을 외장 SSD(/Volumes)에 둠 → launchd가 못 엶 | 작업 폴더는 홈, 로그는 `~/Library/Logs/qwen4router.log`. 모델 파일은 외장에 있어도 됨 |
| 새 작업이 가드에 안 잡혀 메모리 9%·스왑 증가 | 옛 작업의 "멈춤 중" 표시 파일이 남아 가드가 이미 멈춘 걸로 착각 | 작업 시작 스크립트에서 `paused` 표시를 먼저 지움(MAC-JOB-PAUSE-01 보완) |
| Open WebUI 모델 설정 스크립트가 `Static asset source directory not found`로 중단 | Open WebUI 업데이트 뒤 외부에서 config 모듈 import 시 경로 확인 실패 | 실행 때 `FRONTEND_BUILD_DIR=<site-packages>/open_webui/frontend`와 `WEBUI_SECRET_KEY=$(cat ~/.open-webui/.webui_secret_key)`를 함께 지정하면 해결 |
| 요일·'다음 주' 범위를 틀림(12/14를 일요일로 등) | 로컬 모델은 요일 계산에 약함, {{CURRENT_WEEKDAY}}만으론 부족 | 전역 필터 `date_table.py`(register_function.py로 등록)가 매 질문에 지난주~다다음 주 범위와 날짜·요일 표를 넣음 → 시험 통과 |
| 러시아어·한자가 한두 글자 섞임 | Qwen 계열의 언어 섞임 버릇 | 라우터 샘플링 temp 0.6·top-k 20·top-p 0.8·min-p 0.05 + 지시문 '한글로만' |
