# NAS 파일 이름 목록(색인)으로 빠르게 찾기 (LOCALAI-NAS-INDEX-01)

등록 2026-12-05 · 첫 사례: Open WebUI 파일 찾기 도구 2순위(NAS)

## 왜 필요한가
- NAS(SMB)는 Spotlight가 안 되고, 네트워크로 직접 훑으면 초당 수백 개 → Work 하나에 30초 넘음.
- 그래서 **새벽에 이름 목록을 한 번 만들고**, 검색은 목록(텍스트 파일)만 본다 → 즉시.

## 구성
- 스크립트: `build_nas_index.py` → `~/.open-webui/nas_index.txt` (첫 줄: 만든 시각·공유폴더·개수)
- 대상 공유폴더: SYNC, Private, Work, Scan, video (5개, 2026-12-05 기준 29만 개)
- 연결 안 돼 있으면 `osascript mount volume "smb://pyh1772@DiskStation._smb._tcp.local/<공유>"`로 연결(키체인 암호 사용)
- 자동: `com.digitopia.nasindex.plist` 매일 04:40 (launchd StartCalendarInterval)
- 한글 파일명은 NFC로 맞춰 저장

## 주의
- 오늘 넣은 파일은 다음 날 새벽부터 찾아짐. 급하면 `launchctl kickstart gui/$(id -u)/com.digitopia.nasindex`
- 공유폴더 목록 확인은 `smbutil view //pyh1772@DiskStation._smb._tcp.local` — **출력을 head로 자르지 말 것**(SYNC·Private를 못 보고 놓친 사례)
