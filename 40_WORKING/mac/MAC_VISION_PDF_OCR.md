# Mac 기본 글자 인식으로 PDF·스캔 이미지 글자 꺼내기 (Vision + PDFKit)

- 언제: 스캔 PDF·사진 문서의 글자를 무료·오프라인으로 꺼낼 때(유료 OCR·클라우드 불필요)
- 방법: PDF 각 페이지를 2.5배로 그림으로 그린 뒤 VNRecognizeTextRequest(ko-KR, en-US, accurate)로 읽음. 이미지 파일은 바로 읽음
- 소스: 같은 폴더 MAC_VISION_PDF_OCR.swift
- 빌드: `swiftc -O MAC_VISION_PDF_OCR.swift -o pdfocr`
- 사용: `./pdfocr 파일.pdf` → 페이지마다 `=== p N` 다음 줄에 글자 (최대 30쪽)
- 속도: 1쪽 약 2~7초(Mac Studio M4 Max)
- 주의: 흐린 스캔은 글자가 거의 안 읽힘 → 그 결과로 AI 요약을 만들면 엉터리가 됨. 글자 수가 적으면 '재스캔 대상'으로 표시
- 검증: 2026-12-11 NAS Scan·Private 문서 60건(처방전·사업자등록증·세금계산서·자동차등록증 정확)
- 사용처: Digitopia/도구/스캔글자/scanocr.py
