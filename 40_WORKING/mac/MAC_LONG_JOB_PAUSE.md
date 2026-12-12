# 긴 작업 멈춤·재시작 버튼 (MAC-JOB-PAUSE-01)

등록 2026-12-12 · 검증: 문서 장부 v2(2주짜리 로컬 AI 작업)에서 관제판 버튼으로 멈춤(T)→재시작(S) 확인 · 원본 ~/Digitopia/도구/문서장부/장부제어.sh

## 언제 쓰나
몇 시간~몇 주 걸리는 작업을 급한 일 때 잠깐 비키게 하고, 처음부터가 아니라 **멈춘 곳부터** 잇고 싶을 때.

## 방법
- 멈춤: `kill -STOP <pid>` (프로세스를 얼림, 메모리·진행 상태 그대로) / 재시작: `kill -CONT <pid>`
- 메모리를 실제로 비워야 하면 함께 모델 내림: `curl $API/api/generate -d '{"model":"<이름>","keep_alive":0}'`
- 수동 멈춤은 플래그 파일(`manual_pause`)로 두고 1분 감시기(LOCALAI-AIGUARD-01)가 존중 → 자동 재개와 충돌 안 함
- 꺼졌을 때 다시 시작은 작업 자체가 "끝낸 것은 건너뛰기"여야 함(장부에 경로+크기+수정시각 기록)
- pgrep 패턴은 본체만: `pgrep -f "Python[^ ]* worktag\.py"` (caffeinate·셸 제외)

## GUI 연결
- 관제판 버튼: live.py `do_POST /api/pause|resume` → 제어 스크립트 실행
- 바탕화면 아이콘: `문서장부_멈춤/재시작/시작.command` (더블클릭)
- 「시작」은 바탕화면에서만: launchd에서 띄우면 외장 볼륨 접근이 막힘(MAC-LIVEDASH-01 함정)
