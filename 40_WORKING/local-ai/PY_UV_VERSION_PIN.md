# Mac Python이 너무 새 버전일 때 필요한 버전만 따로 쓰기 (PY-UV-PIN-01)

등록 2026-12-05 · 첫 사례: Open WebUI 설치(Mac Python 3.15, 앱은 3.11 필요)

## 왜 필요한가
- Homebrew Python은 계속 최신으로 올라간다. 일부 앱(Open WebUI 등)은 특정 버전(3.11)에서만 설치된다.
- 시스템 Python을 내리면 다른 도구가 깨진다 → **앱마다 따로 쓰는 Python**을 쓴다.

## 순서
1. `brew install uv` (Python 버전·패키지 관리 도구, 1회)
2. `uv tool install --python 3.11 <패키지>` — 3.11을 자동으로 받아 그 앱 전용 공간에 설치
3. 실행 파일은 `~/.local/bin/<이름>`에 생긴다.
4. 지우기: `uv tool uninstall <패키지>` (시스템 Python은 그대로)

## 확인
- `python3 --version`(시스템)과 앱이 요구하는 버전을 먼저 비교. 다르면 이 방식.
