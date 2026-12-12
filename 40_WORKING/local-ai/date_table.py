"""
title: 날짜표 넣기
description: 모든 질문에 오늘부터 3주간 날짜·요일 표를 시스템 메시지로 넣어 로컬 모델의 요일 계산 실수를 막는다 (2026-12-12)
version: 1.0.0
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

WD = "월화수목금토일"


class Filter:
    def __init__(self):
        pass

    def inlet(self, body: dict, __user__: dict | None = None) -> dict:
        now = datetime.now(ZoneInfo("Asia/Seoul"))
        f = lambda d: f"{d.month}/{d.day}({WD[d.weekday()]})"
        days = ", ".join(f(now + timedelta(i)) for i in range(-7, 22))
        mon = now - timedelta(now.weekday())                      # 이번 주 월요일
        wk = lambda k: f"{f(mon + timedelta(7 * k))}~{f(mon + timedelta(7 * k + 6))}"
        note = (f"[날짜표] 오늘은 {now:%Y-%m-%d}({WD[now.weekday()]}) {now:%H:%M} (한국 시간). "
                f"지난주 {wk(-1)} · 이번 주 {wk(0)} · 다음 주 {wk(1)} · 다다음 주 {wk(2)}. "
                f"날짜·요일 표(지난 7일~앞으로 3주): {days}. "
                "날짜의 요일과 주(週) 범위는 반드시 이 표의 값을 그대로 쓰고 직접 계산하지 않는다.")
        msgs = body.get("messages", [])
        if msgs and msgs[0].get("role") == "system" and isinstance(msgs[0].get("content"), str):
            msgs[0]["content"] += "\n\n" + note
        else:
            msgs.insert(0, {"role": "system", "content": note})
        body["messages"] = msgs
        return body
