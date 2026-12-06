#!/bin/zsh
# Phone Box의 Claude 사용량이 "Token expired"일 때만 Claude Code로 짧은 요청을 보내 토큰을 갱신한다.
LOG=~/Library/Logs/claude-token-refresh.log
ERR=$(curl -s -m 5 http://127.0.0.1:8765/api/quotas | /usr/bin/python3 -c "import sys,json
try:
  p=[x for x in json.load(sys.stdin)['providers'] if x['id']=='claude'][0]; print(p.get('error') or '')
except Exception: print('')")
if [[ "$ERR" == *"expired"* ]]; then
  cd /tmp && /opt/homebrew/bin/claude -p "reply ok" --model haiku < /dev/null >/dev/null 2>&1
  echo "$(date '+%F %T') refreshed (exit $?)" >> $LOG
fi
