# ChatGPT 내보내기 → 대화 아카이브 뷰어 V04 만들기 (ARCHIVE-CHATGPT-V04-01)

검증: 2026-12-08, 2026-12-06 공식 내보내기(1.65GB) → 대화 398·프로젝트 ID 199·첨부 1,841·링크 누락 0. 사용자 화면 확인 완료.

## 쓰는 법 (매주 재사용)
1. ChatGPT 설정 > 데이터 제어 > 내보내기 → 메일 링크로 zip 받기(링크 24시간 만료, Gmail에서 프로모션으로 분류될 수 있음).
2. zip을 `~/ROUTABL-ChatGPT-Archive/원본/`에 복사·압축 풀기(원본 보존).
3. `python3 ~/ROUTABL-ChatGPT-Archive/도구/build_v04.py <내보내기 폴더> <결과 폴더>` (결과 폴더가 있으면 거부 → 새 이름으로 만든 뒤 이름 교체).
4. `~/ROUTABL-ChatGPT-Archive/뷰어/라우터블 ChatGPT 아카이브.html` 바로가기(심볼릭 링크)를 새 판 index.html로.

## 핵심 방법
- 화면 파일(index.html, app.js, css 4종)은 11-05 V04 기준 판에서 복사, 데이터만 생성.
- 프로젝트 소속: 내보내기 `conversation_template_id`(V03 방식). 이름은 이전 판 project-data에서 이어받음.
- 첨부: `conversation_asset_file_names.json`으로 file-*.dat → 원래 확장자.
- Markdown: 오프라인 렌더러(제목·목록·표·코드·인용). 여러 줄 문단은 이스케이프 후 줄바꿈→`<br>`(이스케이프 전에 `<br>`을 넣으면 글자로 찍힘).
- 기울임(_x_)은 단어 경계에서만 → 파일 경로의 밑줄 보호.
- **ChatGPT 화면 부품 표시 변환**(GenUI): `<box>`→카드 div, `<badge>`→초록 배지, `<button onClick={() => GenUI.copy("…")}>`→실제 복사 버튼(data-copy + archive-fix.js), `<icon>` 삭제. Markdown 처리 전에 토큰(GXTOKnnnnZ)으로 빼 두었다가 렌더 후 되돌린다. 정규식에서 속성 안 `=>`를 먼저 매칭(`(?:=>|[^<>])*`)해야 버튼이 잡힘.
- 빈 메시지(생각 요약·도구 기록 — 내보내기에 내용 없음)는 빼고, reasoning_recap만 "생각함 · N초" 한 줄.
- 모든 대화 페이지 오른쪽 아래 고정 버튼 "ChatGPT에서 이 채팅 열기 ↗"(`https://chatgpt.com/c/<id>`).
- CSP가 script-src 'self'라 스크립트는 별도 파일(archive-fix.js), 복사는 execCommand → clipboard 순.

## 한계
- 내보내기에 AI가 만든 다운로드 파일(sandbox 링크)은 거의 없음(11-05 기준 955개 중 3개), 도구 작업 기록 0건.
