# 옛 PPT(.ppt)·HWP 등 글자 꺼내기 — LibreOffice 없이 Mac 기본 읽기 기능(mdimport)

- 언제: python-pptx·openpyxl이 못 읽는 옛 바이너리 문서(.ppt, .pps, .hwp, .doc 등)에서 글자를 꺼낼 때. NAS(SMB)처럼 Spotlight 색인이 안 되는 곳의 파일도 됨
- 원리: `mdimport -t -d3 <파일>`은 Spotlight 읽기 도구(설치된 PowerPoint·한컴 등이 제공)를 그 파일에 바로 돌려 `kMDItemTextContent`를 출력. 색인에 저장하지 않음(-t 시험 모드)
- 함정 2가지:
  1. 결과가 stdout이 아니라 stderr로 나옴 → 둘 다 합쳐서 읽기
  2. 한글이 `\Uc724` 꼴로 이스케이프됨 → 정규식으로 chr(int(hex,16)) 변환, `\n`도 줄바꿈으로
- 파이썬 조각:
```python
out = subprocess.run(["mdimport","-t","-d3",p], capture_output=True, text=True, timeout=60)
out = out.stdout + out.stderr
m = re.search(r'kMDItemTextContent = "(.*?)";\n', out, re.S)
s = re.sub(r"\\U([0-9a-fA-F]{4})", lambda x: chr(int(x.group(1),16)), m.group(1).replace('\\"','"')).replace("\\n","\n")
```
- 조건: 해당 형식의 읽기 도구가 Mac에 있어야 함(.ppt는 Microsoft PowerPoint 설치로 됨). 그림만 있는 PPT는 0자
- 검증: 2026-12-11 NAS Work 옛 PPT 15건 중 12건 글자 추출(나머지 그림뿐), 1건 0.2~1.7초
- 사용처: Digitopia/도구/문서장부/worktag.py (md_text)
