# 폰박스(PhoneBox) 운영 메모 (MAC-PHONEBOX-OPS-01)

등록 2026-12-05 · PhoneBox 0.10.12 (github.com/ersinkoc/phonebox, MIT) · 설치 순서는 AI-INSTALL-DRYRUN-01

## 구성
- Mac 에이전트: ~/Library/Application Support/PhoneBox (app/, config.json, agent.log), 로그인 시 자동 시작
  - launchd: ~/Library/LaunchAgents/net.oxog.phonebox.agent.plist
  - 재시작: `launchctl kickstart -k gui/$(id -u)/net.oxog.phonebox.agent`
- 폰: 노트10(SM-N971N) = USB / S25 Ultra(SM-S938N) = Wi-Fi 페어링. 두 폰이 같은 config(화면 배치)를 공유.
- 화면 꺼짐(2026-12-05): 시간 야간 모드 끔(night.enabled=false), Mac 꺼짐·잠자기 5분 뒤 어둡게(display.nightWhenUnreachable), 규칙 mac-away-dark = Mac 키보드·마우스 10분 미사용 시 야간 화면(when=idle, value=분, then=night, 만지면 복귀)
- 첫 화면: 오른쪽 위 음악 칸 대신 Claude 원형 게이지 2개(quotaring, limit 0=5시간 / 1=주간). 되돌리기 원본: config.before-claude-ring.json

## 설정 칸 바로 열기 (GUI 직접 열기)
- 주소: `http://127.0.0.1:8765/#s/<영역>/<칸이름>`  예) Wi-Fi: `open "http://127.0.0.1:8765/#s/system/wifi"`
- 칸이름 규칙: 카드 id에서 Card/Settings 뺀 것, 없으면 제목 i18n 키(s.xxx.title → xxx)
- `#s/system`만 주면 첫 칸(모양)이 열림 → 반드시 칸이름까지.

## 두 번째 폰부터
- USB 자동 연결은 **한 대만**(선택된 폰). 무선 adb로 adb reverse를 수동으로 걸어도 연결 안 됨(실패 확인).
- 해결: Wi-Fi & Tailscale 스위치 켜기(lan.enabled=true) → 에이전트 재시작 → "Wi-Fi로 휴대폰 페어링" QR → 폰 **기본 카메라**로 스캔(앱 안에는 스캔 버튼 없음) → Mac "들어오는 연결 허용".

## 설정을 코드로 바꿀 때
- GET /api/settings (헤더 X-Config-Version) → 수정 → PUT /api/settings (같은 헤더, JSON). 비밀값은 빠져도 유지됨.
- 한도 확인: `curl -s http://127.0.0.1:8765/api/quotas`

## 고장 대처
- Claude 한도 안 보임 + /api/quotas에 "Token expired" → Claude Code 로그인 만료. Mac에서 `claude` 한 번 실행(약 1분 뒤 반영). 보통은 PHONEBOX-CLAUDE-TOKEN-01이 30분 안에 자동 처리.
- "No Claude Code sign-in" → 로그아웃. `claude auth login` 후 브라우저 승인(감시 장치가 알림·로그인 창을 띄워 줌).
- 폰박스는 Claude Code 로그인 열쇠(키체인 "Claude Code-credentials")를 읽기 전용으로 써서 api.anthropic.com/api/oauth/usage(비공식)로만 보냄 → 예고 없이 막힐 수 있음.
- 제거: `curl -fsSL https://raw.githubusercontent.com/ersinkoc/phonebox/main/scripts/uninstall.sh | bash -s -- [--purge] [--apk]`
