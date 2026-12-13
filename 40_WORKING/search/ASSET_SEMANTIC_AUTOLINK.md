# 작업 문장 → 관련 기술자산 자동 연결 (SEARCH-SEMANTIC-AUTOLINK-01)
검증: 2026-12-13. 사람은 검색하지 않고 AI가 작업을 받을 때 자동으로 붙인다.

## 구성
- 조각·단어 색인: 검색 서비스 v1.8 (127.0.0.1:8772)
- 뜻 벡터: 80_RUNTIME/SEMANTIC_V1/vec_v1.sqlite (bge-m3, 조각마다 해시 → 바뀐 것만 다시)
- 뜻 검색: semantic_find.py → 서비스 /api/semantic?q=문장&k=3 → 명령 `~/bin/assetfind "문장"`
- 자동 안내: Codex `~/.codex/AGENTS.md`, Claude는 Digitopia README 규칙 9
- 자동 갱신: 기술자산 커밋 → post-commit 훅 → 색인 새로 고침 → 벡터 증분 갱신
- 기록: find.log (시각·범위·건수·검색어) → 활용률 측정

## 품질을 올린 두 가지 (2/10 → 6/10)
1. 범위를 기술자산(TA::)으로 한정 — 대화 기록이 상위를 독차지하던 문제
2. 잡음 제외: RECEIPT·/cases/·_superseded·_archive·.json
   + 색인이 오래되면 새 자산을 놓침 → 커밋 때 증분 갱신 연결

## 품질 시험법 (다른 검색에도 재사용)
실제 작업 문장 10개로 상위 3개를 보고 "쓸 만함" 개수를 센다. 5개 이상이면 연결, 미만이면 정리 먼저.
