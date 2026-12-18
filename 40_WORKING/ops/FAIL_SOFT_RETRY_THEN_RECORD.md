# 멈춤 대신 「몇 번 시도 → 오류 기록 → 계속」 (FAIL-SOFT-RETRY-01)

## 언제 쓰나
한 군데(파일 하나, 네트워크 연결 하나)가 안 될 때 프로그램·Finder 전체가 멈추거나 대량 작업이 통째로 끝나 버리는 문제.

## 원칙
1. 위험한 일은 따로 떼어 실행한다(죽어도 본체는 산다).
2. 시도 횟수와 한 번당 시간 제한을 정한다(무한 대기 금지).
3. 끝내 안 되면 실패 이유를 기록하고 다음으로 넘어간다. 다시 켜도 같은 실패를 반복 시도하지 않는다.
4. 「끝남」과 「중간에 죽음」을 구분할 수 있게 마무리 줄을 남긴다.

## 사례 1 — Finder SMB 먹통 방지 (2026-11-22)
- 문제: S25(EMSMBS) 등 네트워크 폴더가 응답 없으면 Finder 전체가 멈춤.
- 조치: `/etc/nsmb.conf`
  ```
  [default]
  soft=yes
  ```
  응답 없는 서버를 계속 기다리지 않고 몇 번 시도 후 오류 → Finder는 계속 사용. (+ 네트워크 폴더 .DS_Store 안 쓰기)
- 기록: Digitopia `작업/디지토피아/장비.md`, 커밋 ccf2849

## 사례 2 — 문서장부 깨진 파일 (2026-12-18)
- 문제: 깨진 옛 .xls를 읽다가 일꾼 프로그램이 오류 메시지 없이 죽음(40,716/102,376건에서 정지), 가드는 「끝남」으로 오판.
- 조치: `~/Digitopia/도구/문서장부/worktag.py`
  - `safe_extract()`: `python3 worktag.py 꺼내기 <파일>`을 따로 띄워 글자만 받음, 3번 × 300초.
  - 3번 실패 → 장부에 제목 「읽기 오류」, 요약 「읽기 오류: 이유」 저장(완료로 간주, 재시작해도 재시도 안 함).
  - 파일별 try/except → 예상 못 한 오류는 「건너뜀(오류)」 로그 후 계속.
- 시험: 정상 파일 꺼내기 성공, 제한 0.01초로 3회 실패 → 오류 반환 확인.
- 기록: Digitopia 커밋 256f154

## 공용 부품 (2026-12-18) — 새로 짜지 말고 이걸 불러 쓴다
- 위치: `~/Digitopia/도구/공통/safe_run.py` (Digitopia 커밋으로 관리)
- `run_isolated(args, tries=3, sec=300)`: 따로 띄워 실행 → (출력, 오류이유)
- `retry(fn, tries=3, wait=30)`: 같은 프로그램 안 일시 오류 재시도 → (값, 오류이유)
- 쓰는 곳: 문서장부 `worktag.py`(파일 읽기), 사진태그 `tagger.py`(AI 태그, 실패 시 「태그 오류」 기록)

## 참고용 뼈대 (부품 내부와 같음)
```python
def safe_run(args, tries=3, sec=300):
    err = ""
    for i in range(tries):
        try:
            r = subprocess.run(args, capture_output=True, timeout=sec)
            if r.returncode == 0: return r.stdout, ""
            err = f"종료코드 {r.returncode}"
        except subprocess.TimeoutExpired: err = f"{sec}초 초과"
        time.sleep(5)
    return b"", err   # 호출한 쪽에서 오류로 기록하고 다음으로
```
