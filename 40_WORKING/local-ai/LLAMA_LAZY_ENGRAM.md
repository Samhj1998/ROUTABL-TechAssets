# 메모리보다 큰 모델: 사전(Engram/PLE)은 SSD에 두고 본체만 올리기 — llama.cpp --lazy-mode (LOCALAI-LLAMA-LAZY-01)

등록 2026-12-12 · v1.0.0 · 첫 사례: Mac Studio M4 Max 36GB에서 Qwen4-35B-A3B(Q4) 실행

## 언제 쓰나
- 모델 파일이 메모리(36GB)와 비슷하거나 더 커서 Ollama로 올리면 스왑(SSD)으로 넘쳐 Mac이 멈출 때
- 모델에 단어 조합 사전(Engram, `per_layer_token_embd` = PLE)이 들어 있을 때(Qwen4 등). `ollama show`의 parameters가 이름보다 훨씬 크면 의심(Qwen4 "35b" → 실제 56.4B = 본체 35B + 사전 약 20B)

## 핵심
- 사전은 한 번에 몇 줄만 찾아 읽는 표라 SSD에 둬도 속도가 거의 안 떨어진다. 스왑(본체가 밀려남)과 다르다.
- Ollama는 사전까지 전부 메모리에 올린다 → Qwen4 Q4 = 36GB(실행 불가 수준)
- Unsloth GGUF는 본체(00001)·사전(00002) 두 파일로 나뉘어 있고, llama.cpp `--lazy-mode on`이 사전을 디스크에서 필요할 때만 읽는다.

## 순서
1. `brew install llama.cpp hf`
2. 받기(외장 SSD에): `hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-Q4_K_XL/*" --local-dir .` (36.2GB, 2.5GbE에서 약 7분) + 이미지 읽기용 `mmproj-BF16.gguf`
   - 주의: `--include` 뒤에 파일 이름을 따로 적으면 include가 무시되고 그 파일만 받는다
3. 실행: `llama-server -m UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf --mmproj mmproj-BF16.gguf --lazy-mode on -c 32768 -ngl 99 --port 8090 --jinja`
   - 생각 끄기: 요청에 `"chat_template_kwargs":{"enable_thinking":false}` 또는 서버 `--reasoning off`
4. 메모리 재기: 끄기 전·후 `vm_stat`의 wired 차이(llama-server의 RSS는 GPU 메모리를 안 보여 줌)

## 실측(2026-12-12)
| 방식 | 메모리 | 남은 여유 | 속도 |
|---|---|---|---|
| Ollama qwen4:35b-a3b-q4_K_M | 36GB(넘침) | — | — |
| llama.cpp lazy, 8K + 이미지 | 약 24GB | 11% | 초당 63토큰 |
| llama.cpp lazy, 32K, 이미지 없음 | 약 22GB | 17% | 문서 장부 1건 9~38초 |
- 문서 장부 3건 비교: qwen3-vl:30b 대비 숫자 정확·큰 표 성공. 약어를 지어내는 버릇 → 프롬프트에 "약어 뜻이 글자에 없으면 풀지 말 것" + 회사 용어 힌트

## 같이 쓰는 자산
- 상시 연결·자동 켜고 끄기: LOCALAI-LLAMA-ROUTER-01 · 메모리 보호: LOCALAI-AIGUARD-01
