# WATCH-ALERT-OPENFIX-01 — 자동 복구가 안 되는 고장은 "알림 + 고칠 창 미리 열기"

등록 2026-12-08 · 첫 사례: PHONEBOX-CLAUDE-TOKEN-01 (폰박스 Claude 한도 감시)

## 언제 쓰나
감시 장치(launchd 등)가 고장을 찾아도 **사람만 고칠 수 있는 경우** — 로그인·승인·비밀번호·하드웨어 연결 등.
조용히 넘어가면 값이 멈춘 채 아무도 모름(사례: 36시간 멈춤).

## 규칙 4가지
1. **오류를 종류별로 나눈다**: 자동으로 고칠 수 있는 것(예: "expired" → 짧은 재실행)과 사람이 필요한 것(예: "sign-in" → 로그인)을 따로 분기. 모르는 오류 문구를 "정상"으로 흘려보내지 않는다.
2. **사람이 필요한 것은 알림 + 고칠 창을 미리 연다**: Mac 알림(제목에 무엇이 고장났는지) + 바로 해결할 화면(터미널 로그인 명령, 설정 창 주소 등). 사람은 승인만 누르면 끝.
3. **한 번만 띄운다**: 표시 파일(flag)을 만들어 같은 고장으로 반복 알림·창 열기를 막는다. 정상으로 돌아오면 표시 파일을 지워 다음 고장을 다시 잡는다.
4. **기록은 상태가 바뀔 때만 한 줄**: 고장 발견 / 복구됨.

## 틀 (zsh)
```zsh
FLAG=~/Library/Logs/<이름>-alerted
if [[ "$ERR" == *"<자동복구 가능 문구>"* ]]; then
  <자동 복구 명령>
elif [[ "$ERR" == *"<사람 필요 문구>"* ]]; then
  if [[ ! -f $FLAG ]]; then
    touch $FLAG
    /usr/bin/osascript -e 'display notification "<할 일>" with title "<무엇이 고장>" sound name "Glass"' \
      -e 'tell application "Terminal" to do script "<고칠 명령>"' -e 'tell application "Terminal" to activate'
  fi
else
  [[ -f $FLAG ]] && rm -f $FLAG
fi
```
- 설정 화면이 해결책이면 `open "<주소>"`로 바꾼다(예: 폰박스 `http://127.0.0.1:8765/#s/<영역>/<칸>`).
- osascript는 이벤트당 1회만(초당 반복 금지 — 12-04 WindowServer 강제 종료 사례 참고).

## 시험 방법
가짜 오류 문구로 분기만 확인(알림·창은 띄우지 않음) → 실제 알림은 다음 고장 때 첫 확인.
