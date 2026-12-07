#!/bin/zsh
# Tier1 외장백업 — 도시바2TB에 날짜별 스냅샷(바뀐 파일만 새로 저장, 나머지는 하드링크)
# 사용: 도시바2TB를 Mac에 꽂고 이 아이콘을 더블클릭. 끝나면 알림 → 꺼내기.
# 자산: NAS-SHARESIZE-01 (Tier 구성) / 2026-12-06 Claude

DISK="/Volumes/도시바2TB"
DEST="$DISK/Tier1_백업"
NAS="pyh1772@DiskStation.local"
SHARES=(Photo Work Private 삼형제 Dev_Assets Sooya homes Firebase SYNC Scan Backup_SmartDispatch_Data)
[[ -n "$1" ]] && SHARES=("$@")   # 시험용: 폴더 이름을 주면 그것만

RSYNC=/opt/homebrew/bin/rsync; [[ -x $RSYNC ]] || RSYNC=rsync   # 정식 rsync 3.x 우선(macOS 기본 openrsync는 'poll: bad fd' 오류·# 제외 문제)
alert() { osascript -e "display alert \"Tier1 외장백업\" message \"$1\"" >/dev/null 2>&1 & }

[[ -d "$DISK" ]] || { alert "도시바2TB가 연결되지 않았어요. 꽂고 다시 실행하세요."; exit 1; }

# NAS 공유폴더 연결(창 안 띄움, 저장된 암호 사용)
for s in $SHARES; do
  if ! ls "/Volumes/$s" >/dev/null 2>&1; then
    [[ -e "/Volumes/$s" ]] && diskutil unmount force "/Volumes/$s" >/dev/null 2>&1   # 끊긴 연결 정리
    osascript -e "mount volume \"smb://$NAS/$s\"" >/dev/null 2>&1
  fi
done
for i in {1..15}; do
  missing=()
  for s in $SHARES; do ls "/Volumes/$s" >/dev/null 2>&1 || missing+=$s; done
  (( ${#missing} )) || break
  sleep 2
done
(( ${#missing} )) && { alert "NAS 폴더 연결 실패: ${missing[*]} — Finder에서 NAS에 로그인 후 다시 실행하세요."; exit 1; }

TODAY=$(date +%Y-%m-%d)
mkdir -p "$DEST/$TODAY" "$DEST/_기록"
LOG="$DEST/_기록/$TODAY.log"
PREV=""
[[ -L "$DEST/최신" ]] && PREV="$DEST/$(readlink "$DEST/최신")"
[[ "$PREV" == "$DEST/$TODAY" ]] && PREV=""

echo "시작 $(date '+%F %T')  이전: ${PREV:-없음}" | tee -a "$LOG"
fail=()
for s in $SHARES; do
  echo "── $s" | tee -a "$LOG"
  LINK=()
  [[ -n "$PREV" && -d "$PREV/$s" ]] && LINK=(--link-dest="$PREV/$s")
  caffeinate -i $RSYNC -a --delete $LINK \
    --exclude '[#]recycle' --exclude '@eaDir' --exclude '.DS_Store' --exclude '[#]snapshot' \
    "/Volumes/$s/" "$DEST/$TODAY/$s/" >>"$LOG" 2>&1
  rc=$?; [[ $rc -ne 0 && $rc -ne 24 ]] && fail+="$s($rc)"
done

if (( ${#fail} == 0 )); then
  ln -sfn "$TODAY" "$DEST/최신"
  echo "완료 $(date '+%F %T')" | tee -a "$LOG"
  alert "백업 완료 ($TODAY). 도시바2TB를 꺼내서 보관하세요. 남은 공간: $(df -h "$DISK" | awk 'NR==2{print $4}')"
else
  echo "일부 실패: ${fail[*]}" | tee -a "$LOG"
  alert "일부 폴더 실패: ${fail[*]}. 기록: Tier1_백업/_기록/$TODAY.log"
fi
