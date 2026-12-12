# AI 가드 — 로컬 AI 대량 작업이 SSD 스왑을 만들기 전에 멈추기 (LOCALAI-AIGUARD-01)

등록 2026-12-12 · 원본 ~/Digitopia/도구/ai_guard.sh · launchd com.digitopia.aiguard(60초)

## 왜
Mac Studio 36GB에서 밤새 태그 작업(Ollama) + Time Machine + 앱이 겹쳐 스왑 4GB, 부팅 7일 스왑 쓰기 약 7.9TB(내장 SSD 하루 1~1.6TB). GPU·RAM은 사용량으로 닳지 않지만 SSD는 쓰기로 닳는다.

## 조건(1분마다)
| 조건 | 동작 |
|---|---|
| 수동 멈춤 플래그 | 일시정지 + 모델 내림 |
| Time Machine 백업 중(`tmutil status` Running=1) | 일시정지만(모델 유지 — 다시 올릴 때 스왑 방지) |
| 남은 메모리 < 10% (`memory_pressure -Q`) | 일시정지 + 모델 내림 |
| 스왑 쓰기 1분 2만 페이지↑ 2번 연속 (`vm_stat` Swapouts 차이) | 일시정지 + 모델 내림 |
| 조건 모두 풀림 | `kill -CONT` 이어서 실행 |
| 작업 끝남 | 남은 모델 바로 내림 |

## 기준값을 정한 근거
- 8B(9.5GB) 때는 메모리 25%였지만 30B(22GB, num_ctx 32768) 올리면 평상시 남은 메모리 16~21% → 25%면 계속 멈춤 → 10%로.
- 스왑 1000페이지 1번 기준은 모델 올릴 때 한 번 튀는 것에도 반응해 "내림→다시 올림→스왑" 악순환 → 2만 페이지 2번 연속으로.
- 확인: `smartctl -a disk0`(Data Units Written·Percentage Used), 관제판 MAC-LIVEDASH-01.
