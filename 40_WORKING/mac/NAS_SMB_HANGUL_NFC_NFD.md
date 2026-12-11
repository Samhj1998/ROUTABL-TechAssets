# NAS(SMB) 한글 파일 이름이 "없는 파일"로 나올 때 — NFC/NFD 표기 섞임

- 증상: os.walk·find로 목록에는 나오는데 os.stat/open에서 FileNotFoundError. 사람이 입력한 폴더 이름으로 경로를 만들 때 자주 발생
- 원인: 한글을 완성형(NFC)과 자모 분리형(NFD)으로 적는 방식이 섞임. macOS·Synology SMB가 이름마다 다르게 줌
- 해결: 열기 전에 원래·NFD·NFC 세 표기 중 실제로 존재하는 것을 고름
```python
import unicodedata, os
def real(p):
    for f in (None, "NFD", "NFC"):
        q = p if f is None else unicodedata.normalize(f, p)
        if os.path.exists(q): return q
```
- 검증: 2026-12-11 /Volumes/Private 스캔 문서 처리(수정 전 전부 실패 → 수정 후 전부 성공)
- 관련: 대화 아카이브 V05의 'Safari가 한글 자모 분해 파일명을 못 찾음'과 같은 뿌리
