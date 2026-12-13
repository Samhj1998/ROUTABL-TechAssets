# Ollama 없이 임베딩 모델 띄우기 — llama-server 직접 실행 (LOCALAI-EMBED-LLAMACPP-01)
검증: 2026-12-13, Mac Studio M4 Max. Ollama가 시작 직후 멈춘 상태에서 bge-m3 사용.

## 언제
- Ollama가 고장/업데이트 중이거나, 임베딩 하나만 가볍게 늘 켜 두고 싶을 때.

## 방법
1. Ollama 모델 파일(GGUF) 위치 찾기: `~/.ollama/models/manifests/registry.ollama.ai/library/<모델>/latest`의
   layers 중 mediaType이 `...model`인 digest → `blobs/sha256-<digest>` (콜론을 하이픈으로)
2. 실행: `llama-server -m <blob> --embedding --pooling cls -c 8192 -ub 8192 --host 127.0.0.1 --port 8091`
   (bge-m3는 cls 풀링. -ub를 -c와 같게 해야 긴 조각도 한 번에 처리)
3. 호출: POST /v1/embeddings {"input":[...]} → data[].embedding. **정규화(길이 1)해서** 쓰면 Ollama /api/embed 결과와 일치도 1.0.
4. 상시 실행: LaunchAgent `com.digitopia.embed`(RunAtLoad·KeepAlive), 메모리 약 1.3GB.

## 주의
- AI 가드는 11434·8090만 내림 → 8091은 영향 없음.
- 모델 파일이 외장 SSD2TB에 있음: SSD가 빠지면 서버가 60초마다 재시도.
