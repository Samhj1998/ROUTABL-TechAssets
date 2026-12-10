# MAC-ADB-GUIPATH-01 — Mac GUI 앱이 adb를 못 찾을 때 (안드로이드 연동 앱 공통)

검증: 2026-12-10, SideScreen 1.2.1 (레노보 TB371FC 태블릿 → Mac Studio 보조 디스플레이)

## 증상
- 앱 화면에 "ADB reverse: Pending", 터미널 `adb devices`는 정상인데 앱만 연결 안 됨
- 원인: adb가 Android Studio 폴더(~/Library/Android/sdk/platform-tools)에만 있음.
  Dock·Finder로 실행한 GUI 앱은 터미널 PATH 설정을 못 읽어 adb를 못 찾음

## 해결 (한 줄)
```
ln -s ~/Library/Android/sdk/platform-tools/adb /opt/homebrew/bin/adb
```
→ 앱 종료 후 다시 실행. (SDK가 업데이트돼도 링크라 그대로 따라감)

## 함께 필요한 것 (태블릿·폰 쪽)
- 개발자 옵션 → USB 디버깅 ON, 처음 연결 시 "이 컴퓨터에서 항상 허용"

## Mac 권한 창 바로 열기 (경로 안내 대신 직접 열기)
- 화면 기록: `open "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"`
- 손쉬운 사용(터치·원격조작): `open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"`
- 디스플레이: `open "x-apple.systempreferences:com.apple.Displays-Settings.extension"`

## 확인
- `system_profiler SPDisplaysDataType | grep -E ':$|Resolution'` → 새 디스플레이 이름이 보이면 성공
