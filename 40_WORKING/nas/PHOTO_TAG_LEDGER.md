# MEDIA-TAGLEDGER-01 — 지문 기반 사진 태그 장부 (원본 불변)

검증: 2026-12-07, Mac Studio M4 Max + Ollama qwen3-vl:30b-a3b-instruct, NAS Photo(SMB). 약 3초/장, 화면 속 글자(IP·금액·앱 이름)까지 태그.
파일: photo_tagger.py (원본: ~/Digitopia/도구/사진태그/tagger.py), 장부: SSD2TB/태그장부/photo_tags.db (Git 밖 — 개인 사진 설명)

## 원리
- 사진을 경로가 아닌 지문(SHA-256)으로 알아봄 → 옮기거나 이름 바꿔도 재실행 때 같은 지문을 찾아 경로만 갱신, 태그 유지
- 같은 지문이 2곳 이상 = 중복 파일 (`tagger.py 중복`)
- 원본에 쓰지 않음 → 백업(Hyper Backup·rsync 스냅샷·Google 동기화)이 다시 돌지 않음
- 이미 태그한 경로는 크기·수정시각이 같으면 건너뜀 → 중단 후 재실행해도 이어서

## 사용
- `python3 tagger.py 태그 <폴더> [--최대 N]` (새 사진부터)
- `python3 tagger.py 찾기 단어 단어`
- 사진은 sips로 1024px JPEG 축소 후 Ollama /api/generate (format=json)에 전달

## 함정
- XMP를 원본에 쓰면 수만 장이 '수정됨' → 백업 전체 재복사. 장부 방식이 그 대안
- 장부에는 영수증·병원 등 민감한 글자도 들어감 → GitHub에 올리지 말 것

## v2 (2026-12-07)
- Vision OCR(photo_ocr.swift, `swiftc -O`)로 화면 속 글자를 정확히 뽑아 장부 ocr 칸에 저장, 찾기에 포함
- AI 지시문: 보이지 않는 것 추측 금지(서비스 종류·나이 등), 숫자는 화면 이름과 함께 그대로, OCR 글자를 근거로만 해석
- 결과: 캡처 해석 오류(대리운전·총수입) 해소
