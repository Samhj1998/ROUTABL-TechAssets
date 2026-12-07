# NAS-EXTSNAP-01 — 외장 HDD 날짜별 스냅샷 백업 아이콘 (rsync --link-dest)

검증: 2026-12-06~07, 도시바2TB(HFS+) ← NAS Tier1 11개 공유폴더(SMB). 첫 백업 771GB 약 16시간, 시험 2회차 추가 용량 0B.
파일: tier1_external_backup.command (바탕화면 'Tier1 외장백업.command' 원본)

## 무엇
- 더블클릭 → NAS 공유폴더 자동 연결(끊긴 연결은 강제 해제 후 재연결) → `날짜/폴더`로 복사 → 안 바뀐 파일은 지난 스냅샷에 하드링크 → `최신` 링크 갱신 → 완료/실패 알림
- 결과는 Finder에서 그냥 열리는 폴더. 오래된 날짜 폴더를 지워도 다른 날짜는 안전

## 꼭 지킬 것(함정)
- 외장 디스크는 HFS+/APFS. exFAT·NTFS는 하드링크 불가 → 매번 통째 복사
- macOS 기본 rsync(openrsync)는 쓰지 말 것: `poll: bad fd` 오류, `#`으로 시작하는 제외 패턴 무시 → `brew install rsync`(3.x) 사용
- 시놀로지 휴지통 제외는 `--exclude '[#]recycle'` (괄호로 # 감싸기)
- 공유폴더를 다른 볼륨으로 옮기면 Mac에 끊긴 마운트가 남음 → `ls`로 확인 후 `diskutil unmount force` → `mount volume`
- 원격 실행(Desktop Commander)으로 돌리면 시간 제한에 같이 죽음 → `nohup … & disown` 또는 `open` 으로 Terminal 실행
- 첫 백업은 SMB+작은 파일 수 때문에 느림(약 15~25MB/s). 안 바뀌는 폴더는 훑는 주기를 늘릴 것(활성/보관)
