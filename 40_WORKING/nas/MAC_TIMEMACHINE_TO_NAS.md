# Mac Time Machine → Synology NAS (외장 SSD 포함)

ID: BACKUP-TIMEMACHINE-NAS-01 · v1.0.0 · 2026-12-09 · 실사례: Mac Studio → DS(192.168.0.4) 볼륨1 TimeMachine 공유폴더

## 언제 쓰나
Mac 전체(내장 + 외장 SSD)를 NAS에 자동·버전 백업하고 싶을 때. 파일 단위가 아니라 "Mac 통째 복원"용.

## 구성 (현재 값)
- NAS 공유폴더: `TimeMachine` (볼륨1). 새로 만들 때는 DSM 제어판 → 파일 서비스 → 고급의 "Bonjour Time Machine 브로드캐스트"에서 이 폴더를 지정(현재 설정값은 미확인)
- Mac 백업 대상: `smb://pyh1772@192.168.0.4/TimeMachine` (네트워크)
- NAS 안 실체: `MacStudio의 Mac Studio.sparsebundle` 하나(약 300GB, 계속 커짐)
- 외장 SSD2TB 포함, 제외: `AI`, `Applications`, `Backups`, `SteamLibrary`, 도시바2TB(오프라인 백업 디스크)
  - 이유: AI 모델·앱·옛 VM/스튜디오 이미지·게임은 다시 받으면 되거나 이미 다른 백업에 있음

## 설정 순서
1. 시스템 설정 → 일반 → Time Machine → 백업 디스크 추가 → NAS `TimeMachine` 선택, NAS 계정 로그인(암호는 사용자가 입력)
2. 같은 화면 "옵션" → 외장 SSD를 목록에서 **빼서**(=포함) 백업, 제외할 폴더만 + 로 추가
3. 메뉴 막대에 Time Machine 표시: 시스템 설정 → **메뉴 막대**(제어 센터 아님) → Time Machine

## 확인 명령 (터미널)
```
tmutil destinationinfo                 # 백업 대상(NAS URL) 확인
tmutil isexcluded /Volumes/SSD2TB      # [Included]여야 함
tmutil isexcluded /Volumes/SSD2TB/AI   # [Excluded]여야 함
defaults read /Library/Preferences/com.apple.TimeMachine SkipPaths   # 제외 목록
```
- `tmutil latestbackup` 등 일부 명령은 터미널에 "전체 디스크 접근" 권한이 있어야 함
- 외장 디스크는 `diskutil info`에서 Owners: Disabled여도 백업에 문제없음

## 주의 (원칙 TI01·120 감사와 연결)
- Time Machine이 있다고 "전체 복원 가능"의 증거로 보지 않는다. 복원 시험을 따로 한다.
- 진행 중인 sparsebundle을 Cloud Sync 등으로 실시간 복사한 것은 완전한 백업이 아니다.
- NAS 공유폴더 정리 때 `TimeMachine`은 지우지 않는다(Hyper Backup Tier와 별개).
- 11-02 기록의 "No destinations configured"는 옛 상태. 12-07부터 NAS 대상으로 운영 중.
