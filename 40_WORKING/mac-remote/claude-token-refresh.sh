#!/bin/zsh
# Phone Box의 Claude 사용량 감시(30분마다).
#  - "expired"(토큰 만료): Claude Code로 짧은 요청을 보내 자동 갱신.
#  - "sign-in"(로그아웃): 자동 복구 불가 → Mac 알림 + 터미널에 로그인 창을 한 번만 띄움.
LOG=~/Library/Logs/claude-token-refresh.log
FLAG=~/Library/Logs/claude-signin-alerted
ERR=$(curl -s -m 5 http://127.0.0.1:8765/api/quotas | /usr/bin/python3 -c "import sys,json
try:
  p=[x for x in json.load(sys.stdin)['providers'] if x['id']=='claude'][0]; print(p.get('error') or '')
except Exception: print('')")
if [[ "$ERR" == *"expired"* ]]; then
  cd /tmp && /opt/homebrew/bin/claude -p "reply ok" --model haiku < /dev/null >/dev/null 2>&1
  echo "$(date '+%F %T') refreshed (exit $?)" >> $LOG
elif [[ "$ERR" == *"sign-in"* || "$ERR" == *"sign in"* ]]; then
  if [[ ! -f $FLAG ]]; then
    touch $FLAG
    /usr/bin/osascript -e 'display notification "로그인 창에서 Claude 계정으로 승인해 주세요." with title "폰박스: Claude 로그아웃됨" sound name "Glass"' \
      -e 'tell application "Terminal" to do script "/opt/homebrew/bin/claude auth login"' \
      -e 'tell application "Terminal" to activate'
    echo "$(date '+%F %T') signed out → alert + login window" >> $LOG
  fi
else
  [[ -f $FLAG ]] && rm -f $FLAG && echo "$(date '+%F %T') sign-in restored" >> $LOG
fi
exit 0
