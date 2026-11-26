# Google Play 배포 절차 (Digitopia 앱 공용) v1.0.0

검증: 2026-11-27 Digitopia Vault 리허설(라우터블 적용 전). 근거 카드 ~/Digitopia/작업/디지토피아/암호관리앱.md

## 핵심 결론
- 패키지 이름은 유지한다. 디버그 키(~/.android/debug.keystore) 서명본은 Play가 받지 않으므로 출시 키를 새로 만들고, 기존 설치본은 1회 지우고 Play판으로 교체한다.
- Play 앱 서명 키 = 우리 출시 키(Google 생성 키 X). 그래야 Mac에서 만든 판(Run·adb)으로 Play판을 덮어쓸 수 있다.
- 디버그 판(Android Studio Run)도 출시 키로 서명한다. 안 하면 Run 순간 기존 앱이 지워지고 데이터가 사라진다.

## 순서
1. targetSdk·compileSdk 36 이상 (2026-11 기준 Play 업로드 필수). 36은 화면이 상태바 밑까지 그려지므로 위아래 가림 확인.
2. 출시 키 만들기: `~/Digitopia-keys/<앱>-release.jks` + `<앱>-release.properties`(비밀번호). GitHub 금지(규칙 8), NAS 백업.
   keytool -genkeypair -storetype PKCS12 -keyalg RSA -keysize 4096 -validity 10000
3. build.gradle.kts: properties를 읽어 signingConfigs.release 만들고, buildTypes의 release와 debug 둘 다 이 키로 서명. 버전 올리기.
4. Play Console → 앱 만들기(같은 패키지). 동의 2개는 사용자가 클릭.
5. 앱을 만드는 순간 Google이 자체 서명 키를 붙인다 → 첫 업로드 전에 [앱 무결성 → 앱 서명 → 키 변경] → "Java Keystore의 키 내보내기 및 업로드".
   - 암호화 공개 키: 사용자가 직접 클릭해 받음(브라우저 창은 AI 클릭으로 다운로드 불가)
   - PEPK: https://www.gstatic.com/play-apps-publisher-rapid/signing-tool/prod/pepk.jar
   - java -jar pepk.jar --keystore=… --alias=… --output=<앱>-play-upload.zip --include-cert --rsa-aes-encryption --encryption-key-path=… --keystore-pass=…
   - ZIP 업로드(파일 선택은 사용자) → [저장] → 화면의 SHA-256이 우리 키와 같은지 확인
6. 내부 테스트: 테스터 목록 '본인' 선택 → 첫 AAB는 수동 업로드 → 저장 및 출시.
   테스트 링크: Play Console 테스터 탭 "링크 복사" (형식 https://play.google.com/apps/internaltest/<트랙ID>)
7. 폰 교체: 기존(디버그 키) 앱 제거 → 링크로 설치 → 로그인·데이터 확인. Firebase를 쓰는 앱은 출시 키 SHA-1을 Firebase에 추가.
8. 자동 업로드: 서비스 계정 play-publisher@digitopia-vault.iam.gserviceaccount.com (키 ~/Digitopia-keys/play-publisher-service-account.json)
   - Play Console 사용자 및 권한에서 앱 추가 → "앱을 테스트 트랙으로 출시"만(프로덕션 불가)
   - python3 ~/Digitopia/도구/play_upload.py <패키지> <AAB> internal "출시 노트"

## 확인된 동작 (Vault 0.1.6~0.1.11)
| 시험 | 결과 |
|---|---|
| Play판 설치 | 아이콘 1개, 정상 |
| Mac adb 덮어쓰기(install -r) | 데이터 유지 |
| Android Studio Run(installDebug, 출시 키 서명) | Play판 위에 덮어쓰기, 데이터 유지 |
| Play 업데이트(링크) | 업로드 직후 바로 「업데이트」, 데이터 유지 |
| Play 업데이트 목록 | 약 3시간 반 뒤 반영(04:20 업로드 → 07:59 표시). Mac 설치판도 서명이 같으면 업데이트 대상 |
| 자동 업로드 | 명령 하나로 출시 |

급한 업데이트는 테스트 링크를 보내고, 아니면 목록·자동 업데이트(수 시간)를 기다린다.

## 막혔던 것
- Cloud 프로젝트 개수 한도 → 새 프로젝트 대신 digitopia-vault 프로젝트에 서비스 계정. 앱마다 Play 권한만 추가.
- 스토어 등록정보가 없으면 이름이 "(unreviewed)", 아이콘이 기본 로봇.
- 무선 adb는 기기 이름이 mDNS 이름(adb-…_adb-tls-connect._tcp)으로 잡히므로 IP 대신 `adb devices`의 이름을 쓴다.
