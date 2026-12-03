#!/bin/zsh
# 무인 복구 설치 v0.1 (2026-12-04) — 실행: sudo zsh 이파일   / 되돌리기: sudo zsh 이파일 remove
# ① 무인 재부팅: 로그인 화면 상태가 10분 넘게 이어지면 재부팅 → 자동 로그인(yongho) 작동
#    안전장치: 부팅 후 15분 이내엔 안 함, 1시간에 1번까지만(재부팅 반복 방지)
# ② 검색 서비스(8772)를 로그인 없이 도는 시스템 작업으로 옮김(사용자 작업은 꺼 두기만, 파일은 그대로)
# 배경: WindowServer 자원 초과 강제 종료 → 로그아웃(12/1, 12/4). 자동 로그인은 부팅 때만 작동함.
[[ $EUID -ne 0 ]] && { echo "sudo로 실행하세요: sudo zsh $0"; exit 1; }
U=yongho; UID_U=$(id -u $U)
RB_SH=/usr/local/sbin/digitopia_unattended_reboot.sh
RB_PL=/Library/LaunchDaemons/com.digitopia.unattended-reboot.plist
SR_PL=/Library/LaunchDaemons/com.routabl.assetsearch.v18.daemon.plist
AGENT=com.routabl.assetsearch.v18

if [[ "$1" == remove ]]; then
  launchctl bootout system $RB_PL 2>/dev/null; launchctl bootout system $SR_PL 2>/dev/null
  rm -f $RB_SH $RB_PL $SR_PL
  launchctl enable gui/$UID_U/$AGENT
  sudo -u $U launchctl bootstrap gui/$UID_U /Users/$U/Library/LaunchAgents/$AGENT.plist 2>/dev/null
  echo "되돌림 완료"; exit 0
fi

mkdir -p /usr/local/sbin
cat > $RB_SH <<'EOS'
#!/bin/zsh
# 1분마다(root) 실행: 로그인 화면이 10분 이어지면 재부팅
S=/var/db/digitopia_unattended; LOG=/Library/Logs/DigitopiaUnattendedReboot.log; mkdir -p $S
who=$(stat -f%Su /dev/console)
if [[ "$who" != root ]]; then rm -f $S/minutes; exit 0; fi
boot=$(sysctl -n kern.boottime | awk '{print $4}' | tr -d ,); now=$(date +%s)
(( now - boot < 900 )) && exit 0
m=$(( $(cat $S/minutes 2>/dev/null || echo 0) + 1 )); echo $m > $S/minutes
(( m < 10 )) && exit 0
last=$(cat $S/last_reboot 2>/dev/null || echo 0)
if (( now - last < 3600 )); then
  (( m == 10 )) && echo "$(date '+%F %T') 로그인 화면 10분, 1시간 내 재부팅 이력 있어 보류" >> $LOG; exit 0
fi
echo $now > $S/last_reboot; rm -f $S/minutes
echo "$(date '+%F %T') 로그인 화면 10분 지속 → 재부팅(자동 로그인용)" >> $LOG
/sbin/shutdown -r now
EOS
chown root:wheel $RB_SH; chmod 755 $RB_SH

cat > $RB_PL <<EOP
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.digitopia.unattended-reboot</string>
  <key>ProgramArguments</key><array><string>/bin/zsh</string><string>$RB_SH</string></array>
  <key>StartInterval</key><integer>60</integer>
</dict></plist>
EOP

cat > $SR_PL <<EOP
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.routabl.assetsearch.v18.daemon</string>
  <key>UserName</key><string>$U</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/python3</string><string>-B</string>
    <string>/Users/$U/ROUTABL-TechAssets/80_RUNTIME/ASSET_SEARCH_V1_8/routabl_search_v1_8.py</string><string>serve</string>
  </array>
  <key>WorkingDirectory</key><string>/Users/$U/ROUTABL-TechAssets/80_RUNTIME/ASSET_SEARCH_V1_8</string>
  <key>EnvironmentVariables</key><dict><key>HOME</key><string>/Users/$U</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>StandardOutPath</key><string>/Users/$U/ROUTABL-TechAssets/80_RUNTIME/ASSET_SEARCH_V1_8/service.log</string>
  <key>StandardErrorPath</key><string>/Users/$U/ROUTABL-TechAssets/80_RUNTIME/ASSET_SEARCH_V1_8/service.log</string>
</dict></plist>
EOP
chown root:wheel $RB_PL $SR_PL; chmod 644 $RB_PL $SR_PL

# 사용자 검색 작업은 끄기만(파일 유지) → 같은 포트 충돌 방지
launchctl bootout gui/$UID_U/$AGENT 2>/dev/null; launchctl disable gui/$UID_U/$AGENT
launchctl bootstrap system $RB_PL; launchctl bootstrap system $SR_PL
sleep 4
echo "무인 재부팅: $(launchctl print system/com.digitopia.unattended-reboot >/dev/null 2>&1 && echo 등록됨 || echo 실패)"
echo "검색 서비스: $(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8772/api/help) (200이면 정상)"
