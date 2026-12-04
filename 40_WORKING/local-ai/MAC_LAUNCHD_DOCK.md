# 웹 서비스 상시 실행(launchd) + Dock 바로가기 앱 (MAC-LAUNCHD-DOCK-01)

등록 2026-12-05 · 첫 사례: Open WebUI(localhost:8080)

## 상시 실행 — LaunchAgent
1. `~/Library/LaunchAgents/<이름>.plist` 작성(예: 이 폴더의 com.digitopia.openwebui.plist)
   - ProgramArguments(실행 파일 전체 경로), EnvironmentVariables(PATH 포함), RunAtLoad=true(로그인 시), KeepAlive=true(꺼지면 재시작), 로그 경로
2. 등록: `launchctl bootstrap gui/$(id -u) <plist>` · 재시작: `launchctl kickstart -k gui/$(id -u)/<Label>` · 해제: `launchctl bootout gui/$(id -u)/<Label>`
3. 주의: launchd로 뜬 프로그램은 터미널과 권한이 다르다(Google Drive·외장 디스크 접근 불가) → 실행 파일 자체에 전체 디스크 접근 권한을 준다. 확인은 재부팅 후 화면으로.

## Dock 바로가기 — 주소 여는 앱
```
osacompile -o "/Applications/<이름>.app" -e 'open location "http://localhost:8080"'
# 아이콘: PNG → sips로 크기별 → iconutil -c icns → Contents/Resources/applet.icns
defaults write com.apple.dock persistent-apps -array-add "<dict><key>tile-data</key><dict><key>file-data</key><dict><key>_CFURLString</key><string>file:///Applications/<이름>.app/</string><key>_CFURLStringType</key><integer>15</integer></dict></dict></dict>"; killall Dock
```
