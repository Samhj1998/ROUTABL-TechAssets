# NAS-SHARESIZE-01 — 공유폴더 용량 일괄 측정 + Hyper Backup Tier 작업 만들기

검증: 2026-12-06 DS(DSM 6.2), 공유폴더 30개 약 1분. Tier1_Daily 생성·첫 백업 시작.

## 언제 쓰나
- 백업 대상을 Tier로 나누기 전, 공유폴더별 실제 용량·파일 수를 한 번에 알고 싶을 때
- File Station에서 폴더마다 '속성'을 하나씩 여는 대신

## 순서
1. 내장 브라우저로 DSM을 연다(집: https://192.168.0.4:5001, 밖: https://digitopian.synology.me:55001).
   - 비밀번호는 사용자가 직접 로그인. 브라우저마다·주소마다 로그인 기록(쿠키)이 따로라 Chrome에서 로그인해도 내장 브라우저는 모름.
2. 로그인된 탭에서 javascript_tool로 아래 실행.

```js
const t=SYNO.SDS.Session.SynoToken;
const api=q=>fetch('/webapi/entry.cgi?'+q+'&SynoToken='+t).then(r=>r.json());
// ① 공유폴더 목록 + 볼륨
const sh=(await api('api=SYNO.Core.Share&method=list&version=1&additional=%5B%22vol_path%22%5D')).data.shares;
const names=sh.map(s=>s.name);            // 필요하면 vol_path로 거르기
// ② 용량 측정(DirSize는 version=1, path는 문자열 '/이름')
const ids={};for(const n of names){ids[n]=(await api('api=SYNO.FileStation.DirSize&version=1&method=start&path='+encodeURIComponent('/'+n))).data.taskid;}
const res={};for(let i=0;i<80;i++){for(const n of names){if(res[n]?.finished)continue;
 const r=await api('api=SYNO.FileStation.DirSize&version=1&method=status&taskid='+encodeURIComponent(ids[n]));res[n]=r.data||{finished:true,err:r.error?.code};}
 if(names.every(n=>res[n].finished))break;await new Promise(r=>setTimeout(r,3000));}
names.map(n=>n+' | '+((res[n].total_size||0)/1e9).toFixed(1)+'GB | '+(res[n].num_file||0)).join('\n')
```

## 함정
- DirSize version=2(path를 JSON 배열로) → status에서 error 599(작업 없음). version=1 + 문자열 경로가 정답.
- 내장 브라우저 창이 작으면 resize_window 1280x900 후 작업, 끝나면 preset desktop으로 복구.
- Hyper Backup 마법사 입력칸: 클릭→End→BackSpace 여러 번→입력 (triple_click·cmd+a 후 입력은 뒤에 붙음).
- 폴더 목록 스크롤은 휠이 거의 안 먹음 → 스크롤바 끌기.

## Hyper Backup Tier 작업 설정(2026-12-06 값)
- + → 데이터 백업 작업 → 로컬 폴더 및 USB → 공유폴더 Backup_1, 디렉터리 Tier1_Daily
- 폴더: Tier 1만 체크. 앱: Cloud Sync·Hyper Backup·Note Station(비밀번호 메모)
- 매일 03:00, 압축 켬, 무결성 검사 주 1회
- 회전(버전 정리) 반드시 켬: Smart Recycle, 최대 60버전 — 꺼 두면 버전이 끝없이 쌓여 원본보다 커짐(옛 작업 2.4TB의 원인)
- 원칙: 같은 원본을 여러 작업이 백업하지 않기(작업 간 중복 제거 안 됨)
