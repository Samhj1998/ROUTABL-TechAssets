# Mac 관제판 — launchd 수집 + 로컬 포트 화면 (MAC-LIVEDASH-01)

등록 2026-12-12 · 검증: 왼쪽 태블릿(SideScreen 1280×800)에서 1초 갱신 확인 · 원본 ~/Digitopia/도구/ssd_health/

## 언제 쓰나
Mac 상태(저장장치·메모리·작업 진행)를 상용 앱처럼 GUI로 상시 보고 싶을 때. 범용 성능 숫자는 기존 앱(PhoneBox·iStat Menus)에 맡기고, **내 데이터**(SSD 하루 쓰기 추이·작업 장부 진행·가드 기록)만 직접 만든다.

## 구조
1. 측정은 오픈소스에 맡김: `brew install macmon` → `macmon pipe -i 1000` (CPU·GPU·온도·전력·팬·메모리·스왑 JSON, sudo 불필요, Apple Silicon)
2. 느린 값은 launchd로 10분마다 기록: `collect.py` → smartctl -j(내장 disk0 + 외장은 `diskutil list external physical`로 찾음) → `history.jsonl`
3. 화면 서버: `live.py`(ThreadingHTTPServer, 127.0.0.1:8797) — macmon·`iostat -d -w 1 disk0 diskN`을 스레드로 읽고 `/api` JSON, `live.html`이 1초마다 fetch
4. launchd: com.digitopia.ssdhealth(10분 수집) · com.digitopia.livedash(KeepAlive 서버)
5. 보조 모니터에 띄우기: `osascript -l JavaScript`로 NSScreen 좌표 확인 → Chrome 별도 프로필 앱 창
   `open -na "Google Chrome" --args --user-data-dir=... --app=http://127.0.0.1:8797 --window-position=-1280,0 --window-size=1280,800`

## 함정
- **launchd로 띄운 python3는 외장 볼륨(/Volumes/...)을 못 읽음(TCC, Operation not permitted).** 외장 파일이 필요하면 전체 디스크 접근 권한을 주거나 터미널에서 띄운 프로세스가 기록하게 한다.
- Chrome `--window-position`은 왼쪽 위 기준 좌표(Cocoa는 아래 기준). 메인 위쪽 = 0.
- 화면 설계는 폰 위젯과 겹치지 않게 역할 분리부터(첫 판이 PhoneBox 복제라 "성의 없다" 피드백).
