# Z-Image(로컬 그림)를 Open WebUI 채팅에 붙이기 (LOCALAI-ZIMAGE-01)

등록 2026-12-05 · 첫 사례: "다마스 그려줘" → 채팅에 그림 표시

## 왜 이렇게 했나
- Ollama 0.40의 이미지 생성(x/z-image-turbo)은 Homebrew판·공식 앱판 모두 "image generation models are not currently supported" → 사용 불가.
- 같은 모델을 Mac(MPS)에서 돌리는 **Z-Image Studio**로 대체: `uv tool install --python 3.11 z-image-studio --with 'mcp<2'` (mcp 2.x는 FastMCP 이름이 바뀌어 실패)
- 생성 속도: 9단계 1초 미만(모델이 메모리에 올라간 뒤). 첫 실행은 모델 다운로드(약 11GB, ~/.cache/huggingface → SSD2TB/AI로 옮김)

## 구성
1. **연결 다리** `zimage_bridge.py`(127.0.0.1:8002, launchd 상시): OpenAI 방식 `/v1/images/generations` → Z-Image `/generate`
   - 메모리 절약: 요청 올 때만 `zimg serve`(127.0.0.1:8001, 약 11GB)를 켜고 5분 미사용 시 끔. 쉬었다 첫 그림은 약 80초
2. **Open WebUI 0.13 이미지 설정**: 옛 `image_generation.openai.*` 칸이 아니라
   - `images.connections` = [{id:"zimage", type:"openai", url:"http://127.0.0.1:8002/v1", config.model_ids:["z-image-turbo"]}] (normalize_image_connection으로 생성)
   - `image_generation.default_model` = `"zimage:z-image-turbo"` (연결ID:모델ID)
   - `image_generation.enable` = true
3. **그림 그리기 도구** `draw_image.py`: 화면의 이미지 스위치가 안 보여 내장 generate_image가 모델에 안 넘어감 → 내장 함수를 감싼 도구를 모델 toolIds에 상시 부착
   - 도구 설명에 "프롬프트는 영어로" → 답까지 영어가 됨 → 모델 system에 "항상 한국어로 답, 그림 설명만 영어" 추가(setup_models.py)
4. 모델 capabilities에 image_generation·vision 등 명시(비어 있으면 UI가 기능 버튼을 숨김)

## 고장 기록
| 증상 | 원인 | 해결 |
|---|---|---|
| does not support chat | 그림 모델(x/z-image-turbo)을 대화 모델로 선택 | 목록에서 숨김(model is_active=0) |
| 그림 대신 파일 찾기 실행 | 그림 도구가 모델에 없음 | draw_image 도구 부착 + 새로고침 |
| No image model is available | 0.13 새 방식(images.connections) 미등록 | 위 2번 |
| 메모리 91%·스왑 9GB | qwen3 30B(19GB)+그림(11GB) 동시 상주 | 그림 서버 요청 시만 켜기 |

## v1.1.0 (2026-12-05) 실물 재료 합성 — README 공통 규칙 10
- 그림 도구 draw_image v3: 실물 대상은 `real_objects`("기아 모하비 검정 | 대구 동성로 거리", 최대 4개)로 받아 ddgs 이미지 검색 → 실사 1장씩 → `mflux-generate-flux2-edit --model flux2-klein-4b -q 8 --image-paths 사진들` 로 배치·합성만 생성(약 1분, 메모리 10GB)
- 프롬프트에 "image 1 = …" 순서 표시 + "실물 그대로, 장면·빛·구도만 변경, 번호판 비움"
- 실물이 없는 상상 대상만 Z-Image
- 시험: 흰색 다마스 + 동성로 실사 2장 → 실물 다마스(전면·DAMAS 표기) 그대로 노을 거리에 합성
