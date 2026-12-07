# PHONEBOX-CLAUDE-TOKEN-01 — Phone Box Claude 사용량 멈춤 자동 해결

## 증상
Phone Box 링(5시간 세션·매주)이 Claude 설정 화면보다 낮거나 0%로 멈춤.

## 원인
Phone Box 에이전트(~/Library/Application Support/PhoneBox)는 Claude Code의 Keychain 로그인 토큰으로 사용량을 가져온다.
토큰은 Claude Code를 실행할 때만 갱신되므로, 채팅·데스크톱 앱만 쓰면 만료되어 마지막 값(claude-quota.json)에 멈춘다.
확인: `curl -s http://127.0.0.1:8765/api/quotas` → error "Token expired; it will refresh when Claude Code runs".
에이전트 재시작(launchctl kickstart)으로는 해결되지 않음.

## 해결(자동)
- 스크립트 ~/.local/bin/claude-token-refresh.sh (사본: claude-token-refresh.sh)
- 등록 ~/Library/LaunchAgents/com.digitopia.claude-token-refresh.plist (30분마다, 로그인 시 실행)
- 동작: /api/quotas 에러에 "expired"가 있을 때만 `claude -p "reply ok" --model haiku` 1회 → 토큰 갱신. 정상이면 아무것도 안 함.
- 로그아웃(에러 "No Claude Code sign-in", 2026-12-08 추가): 자동 복구 불가 → Mac 알림 + 터미널에 `claude auth login` 창을 **한 번만** 띄움(표시 파일 ~/Library/Logs/claude-signin-alerted, 정상 복귀 시 자동 삭제). 사용자는 브라우저에서 승인만.
- 기록 ~/Library/Logs/claude-token-refresh.log (갱신한 때만 한 줄)

## 끄기
launchctl bootout gui/$(id -u)/com.digitopia.claude-token-refresh

## 검증(2026-12-06)
수동 갱신 직후 Phone Box 30%/14% ↔ 설정 화면 26%/13%(작업분 차이) 일치. 사용자 폰 화면 확인 완료.

## 사례(2026-12-08)
로그인 자체가 풀려(claude auth status: loggedIn false) 36시간 값 멈춤. 기존 장치는 "expired"만 감시해 무반응 → 로그아웃 분기 추가. 원인(로그아웃 계기)은 미확인.
