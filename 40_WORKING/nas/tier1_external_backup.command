#!/bin/zsh
# Tier1 외장백업 v2 — 도시바2TB에 날짜별 스냅샷 (바뀐 파일만 새로 저장, 나머지는 하드링크)
# 사용: 도시바2TB를 Mac에 꽂고 더블클릭 → 완료 알림 → 꺼내기
#  · 매월: 활성 폴더만 NAS에서 훑음, 보관 폴더는 지난 스냅샷을 도시바 안에서 이어 붙임(빠름)
#  · 3·6·9·12월(또는 첫 백업): 전체를 NAS에서 훑음
#  · 강제 전체: 터미널에서  ./"Tier1 외장백업.command" 전체
#  · 일부 재시도: 터미널에서 ./"Tier1 외장백업.command" Dev_Assets Sooya  (최신 스냅샷에 덮어 맞춤)
# 자산: NAS-EXTSNAP-01 / 결정: 저장공간 카드 2026-12-07 활성/보관

DISK="/Volumes/도시바2TB"
DEST="$DISK/Tier1_백업"
NAS="pyh1772@DiskStation.local"
ACTIVE=(Dev_Assets Firebase SYNC Scan)             # 최근 30일 수정 있음
PHOTO_ACTIVE="갤럭시s25_yh"                         # Photo 안의 활성 하위 폴더
ARCHIVE=(Work Private 삼형제 Sooya homes Backup_SmartDispatch_Data)   # 보관(+Photo 나머지)
RSYNC=/opt/homebrew/bin/rsync; [[ -x $RSYNC ]] || RSYNC=rsync
EXC=(--exclude '[#]recycle' --exclude '@eaDir' --exclude '.DS_Store' --exclude '[#]snapshot')

alert() { osascript -e "display alert \"Tier1 외장백업\" message \"$1\"" >/dev/null 2>&1 & }
[[ -d "$DISK" ]] || { alert "도시바2TB가 연결되지 않았어요. 꽂고 다시 실행하세요."; exit 1; }

mkdir -p "$DEST/_기록"
PREV=""; [[ -L "$DEST/최신" ]] && PREV="$DEST/$(readlink "$DEST/최신")"
MONTH=$(date +%m)

# 모드 결정
RETRY=(); MODE=""
if [[ "$1" == "전체" ]]; then MODE="전체"
elif [[ -n "$1" ]]; then RETRY=("$@"); MODE="재시도"
elif [[ -z "$PREV" || "$MONTH" == (03|06|09|12) ]]; then MODE="전체"
else MODE="빠름"; fi

if [[ $MODE == "재시도" ]]; then
  [[ -n "$PREV" ]] || { alert "재시도할 최신 스냅샷이 없어요."; exit 1; }
  TODAY=$(readlink "$DEST/최신"); NASLIST=($RETRY); LINKBASE=""
else
  TODAY=$(date +%Y-%m-%d); LINKBASE="$PREV"
  [[ "$PREV" == "$DEST/$TODAY" ]] && LINKBASE=""
  if [[ $MODE == "전체" ]]; then NASLIST=($ACTIVE Photo $ARCHIVE); else NASLIST=($ACTIVE); fi
fi
T="$DEST/$TODAY"; mkdir -p "$T"
LOG="$DEST/_기록/$(date +%Y-%m-%d).log"

# NAS 연결 (끊긴 연결 정리 후 재연결)
NEED=($NASLIST); [[ $MODE == "빠름" ]] && NEED+=(Photo)
for s in $NEED; do
  if ! ls "/Volumes/$s" >/dev/null 2>&1; then
    [[ -e "/Volumes/$s" ]] && diskutil unmount force "/Volumes/$s" >/dev/null 2>&1
    osascript -e "mount volume \"smb://$NAS/$s\"" >/dev/null 2>&1
  fi
done
for i in {1..15}; do missing=(); for s in $NEED; do ls "/Volumes/$s" >/dev/null 2>&1 || missing+=$s; done; (( ${#missing} )) || break; sleep 2; done
(( ${#missing} )) && { alert "NAS 폴더 연결 실패: ${missing[*]}"; exit 1; }

echo "시작 $(date '+%F %T')  모드:$MODE  스냅샷:$TODAY  이전:${LINKBASE:-없음}" | tee -a "$LOG"
fail=()
run() { caffeinate -i $RSYNC -a --delete "$@" >>"$LOG" 2>&1; local rc=$?; [[ $rc -ne 0 && $rc -ne 24 ]] && return $rc; return 0; }

# 1) NAS에서 훑는 폴더
for s in $NASLIST; do
  echo "── NAS $s" | tee -a "$LOG"
  L=(); [[ -n "$LINKBASE" && -d "$LINKBASE/$s" ]] && L=(--link-dest="$LINKBASE/$s")
  run $L $EXC "/Volumes/$s/" "$T/$s/" || fail+="$s"
done

# 2) 빠름 모드: 보관 폴더는 지난 스냅샷에서 하드링크로 이어 붙이기, Photo는 활성 하위 폴더만 NAS에서
if [[ $MODE == "빠름" ]]; then
  for s in $ARCHIVE Photo; do
    echo "── 이어붙임 $s" | tee -a "$LOG"
    run --link-dest="$PREV/$s" "$PREV/$s/" "$T/$s/" || fail+="$s(이어붙임)"
  done
  echo "── NAS Photo/$PHOTO_ACTIVE" | tee -a "$LOG"
  run --link-dest="$PREV/Photo/$PHOTO_ACTIVE" $EXC "/Volumes/Photo/$PHOTO_ACTIVE/" "$T/Photo/$PHOTO_ACTIVE/" || fail+="Photo/$PHOTO_ACTIVE"
fi

if (( ${#fail} == 0 )); then
  ln -sfn "$TODAY" "$DEST/최신"
  echo "완료 $(date '+%F %T')" | tee -a "$LOG"
  alert "백업 완료 ($TODAY, $MODE). 도시바2TB를 꺼내서 보관하세요. 남은 공간: $(df -h "$DISK" | awk 'NR==2{print $4}')"
else
  echo "일부 실패: ${fail[*]}" | tee -a "$LOG"
  alert "일부 실패: ${fail[*]}. 다시 시도: 터미널에서 이 아이콘 뒤에 폴더 이름. 기록: Tier1_백업/_기록"
fi
