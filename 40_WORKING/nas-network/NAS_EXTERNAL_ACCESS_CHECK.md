# NAS-EXTACCESS-CHECK-01 — NAS 외부 접속·공유 링크가 안 될 때 점검 순서

검증: 2026-11-29 (synology.me DDNS가 10.41.0.10으로 잘못 등록 + 5001 미개방 → 공유 링크 무한 로딩 해결)
현재 구성: 집 안 192.168.0.4 / 밖 digitopia.iptime.org:55001 / 공유 링크 digitopian.synology.me:55001 (Digitopia 장비 카드 결정)

## 증상
링크·DS file·Drive 앱이 동그라미만 돌고 안 열림

## 1. 주소록(DDNS) 번호가 맞나
    dig +short digitopian.synology.me @8.8.8.8
    dig +short digitopia.iptime.org @8.8.8.8
    curl -s https://api.ipify.org          # 우리 집 공인 IP
- 셋이 같아야 정상. 10.x·192.168.x·100.x면 DDNS 잘못 → DSM 제어판 > 외부 액세스 > DDNS > 편집 > 외부 IP 설정 "기본 설정(자동)"
- 폰만 안 되면 옛 번호 캐시 → 비행기 모드 껐다 켜기

## 2. 바깥 문이 열렸나
    for p in 55001 6690 80 5000; do printf "$p: "; nc -z -G 3 <공인IP> $p >/dev/null 2>&1 && echo 열림 || echo 닫힘; done
- 55001 닫힘 → ipTIME 포트포워드에 55001→192.168.0.4:5001 (외부 포트는 앞에 5를 붙이는 규칙)
- 5000·80이 열려 있으면 NAS UPnP → DSM 외부 액세스 > 라우터 구성에서 해제
- 주의: 집 안에서 공인IP:80을 찌르면 공유기 자기 관리화면이 대답함(NAS 아님)

## 3. 인증서 이름이 주소와 맞나
    curl -s -o /dev/null -w "%{http_code} 인증서:%{ssl_verify_result}\n" https://<주소>:55001   # 0이면 정상
    echo | openssl s_client -connect 192.168.0.4:5001 -servername <주소> 2>/dev/null | openssl x509 -noout -subject -enddate
- 인증서는 digitopian.synology.me(Let's Encrypt, 80 없이 시놀로지가 자동 갱신). iptime 주소는 경고가 뜸 → 공유 링크는 synology.me로 (DSM 외부 액세스 > 고급 호스트 이름)

## 4. 링크 자체
- Drive 공유 창 "권한" 탭 링크는 비공개(로그인 필요). 남에게는 "공개 링크" 탭 + 만료일
- 폰에서 "Drive에서 열기"는 앱 호출이라 돌 수 있음 → "다운로드"
