"""
title: 그림 그리기
description: 실물 재료 원칙(README 규칙 10) — 실물이 있는 대상은 웹에서 실사 사진을 찾아 재료로 쓰고(최대 4장, FLUX.2 Klein) 배치·합성만 생성한다. 실물이 없는 상상 장면만 Z-Image로 그린다.
version: 3.4.0
"""

import asyncio, os, time, urllib.request

MFLUX = os.path.expanduser("~/.local/bin/mflux-generate-flux2-edit")
REF_DIR = os.path.expanduser("~/.open-webui/refs")
MAX_REFS = 3


def _find_reference(query: str, idx: int) -> str | None:
    """웹 이미지 검색으로 실사 사진 1장을 받아 경로를 돌려준다."""
    from ddgs import DDGS
    os.makedirs(REF_DIR, exist_ok=True)
    try:
        results = DDGS().images(query, max_results=12)
    except Exception:
        return None
    for r in results:
        url = r.get("image", "")
        ext = os.path.splitext(url.lower().split("?")[0])[1]
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15).read()
        except Exception:
            continue
        if len(b) > 40000:
            path = os.path.join(REF_DIR, f"ref_{int(time.time())}_{idx}{ext}")
            open(path, "wb").write(b)
            return path
    return None


def _free_memory():
    """메모리 36GB에서 대화 모델(약 22GB)과 그림 모델(약 10GB)이 겹치면 스왑으로 몇 분씩 느려진다.
    그림을 그리기 전에 Ollama에 올라간 모델을 잠시 내린다(답을 쓸 때 다시 올라옴, 약 10초)."""
    import json
    try:
        ps = json.load(urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=5))
        for m in ps.get("models", []):
            body = json.dumps({"model": m["name"], "keep_alive": 0}).encode()
            urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", body,
                                                          {"Content-Type": "application/json"}), timeout=30).read()
    except Exception:
        pass


class Tools:
    def __init__(self):
        pass

    async def draw_image(self, prompt: str, real_objects: str = "", size: str = "1024x768", high_quality: bool = False, __request__=None,
                         __user__=None, __event_emitter__=None, __chat_id__=None, __message_id__=None,
                         __metadata__=None, __event_call__=None) -> str:
        """
        Draw (generate) an image and show it in the chat. Use this whenever the user asks to draw, create, make or generate a picture.
        RULE: real things are materials, the scene is newly generated. List in real_objects only SPECIFIC real items whose exact
        look matters (a car model, device, product, a famous landmark building), as Korean web image search queries separated by
        "|" (max 3), e.g. "기아 모하비 검정 | 다마스 흰색 실사". Do NOT list generic scenery (city street, sky, sunset, road, park):
        those are generated so the whole picture is one natural photo. Leave empty for purely imaginary subjects.
        :param prompt: Detailed English description of the NEW scene: action (e.g. driving with motion blur), camera angle, lighting, mood. Refer to the real items as "the vehicle model in image 1", "the SUV model in image 2" in the same order as real_objects.
        :param real_objects: Korean image search queries for each real object, separated by "|" (max 4), or empty
        :param size: WIDTHxHEIGHT, e.g. "1024x768"
        :param high_quality: true ONLY when the user explicitly asks for high quality (고화질, 고품질, 선명하게, 9B). Slower (about 2 minutes). Default false.
        """
        async def status(msg, done=False):
            if __event_emitter__:
                await __event_emitter__({"type": "status", "data": {"description": msg, "done": done}})

        async def imaginary():
            from open_webui.tools.builtin import generate_image
            return await generate_image(prompt, size, __request__, __user__, __event_emitter__,
                                        __chat_id__, __message_id__, __metadata__, __event_call__)

        queries = [q.strip() for q in real_objects.split("|") if q.strip()][:MAX_REFS]
        if not queries:
            return await imaginary()

        refs, found = [], []
        for i, q in enumerate(queries, 1):
            await status(f"실물 재료 찾는 중 ({i}/{len(queries)}): {q}")
            p = await asyncio.to_thread(_find_reference, q, i)
            if p:
                refs.append(p)
                found.append(q)
        if not refs:
            await status("실물 사진을 못 찾아 상상 방식으로 그립니다")
            return await imaginary()

        try:
            w, h = (int(x) // 16 * 16 for x in size.lower().split("x"))
        except Exception:
            w, h = 1024, 768
        order = "; ".join(f"image {i} = {q}" for i, q in enumerate(found, 1))
        full_prompt = (f"A new photograph. {prompt} Reference images: {order}. Keep each real item's identity from its "
                       f"reference (body shape, front design, lights, colors, lettering) but re-photograph it in the new "
                       f"scene: new pose, new camera angle, scene lighting and reflections on it, natural shadows, one "
                       f"coherent realistic photo. Do not copy the backgrounds, poses or camera angles of the reference "
                       f"images. Blank license plates.")
        vehicle_words = ("car", "van", "suv", "truck", "vehicle", "bus", "taxi", "차", "다마스", "모하비")
        if any(v in (prompt + real_objects).lower() for v in vehicle_words):
            full_prompt += (" Traffic must be realistic for South Korea (right-hand traffic): all vehicles in the same lane "
                            "face the same direction, vehicles coming toward the camera are in the lanes on the left side "
                            "of the image, vehicles driving away show their rear and taillights; no vehicle faces against "
                            "its lane.")
        out = os.path.join(REF_DIR, f"out_{int(time.time())}.png")
        await status("메모리 확보 중(대화 모델 잠시 내림)")
        await asyncio.to_thread(_free_memory)
        await status(f"실물 사진 {len(refs)}장을 재료로 합성 중" + ("(고화질 9B, 약 2분)" if high_quality else "(약 40초)"))
        proc = await asyncio.create_subprocess_exec(
            MFLUX, "--model", ("flux2-klein-9b" if high_quality else "flux2-klein-4b"), "-q", "8", "--image-paths", *refs, "--prompt", full_prompt,
            "--width", str(w), "--height", str(h), "--steps", "8", "--output", out,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
        _, err = await proc.communicate()
        if not os.path.exists(out):
            await status("합성 실패", True)
            return f"실물 합성 실패: {err.decode()[-300:]}"

        from open_webui.routers.images import upload_image
        from open_webui.models.users import UserModel
        user = UserModel(**__user__) if __user__ else None
        meta = {"chat_id": __chat_id__, "message_id": __message_id__} if __chat_id__ else {}
        _, img = await upload_image(__request__, open(out, "rb").read(), "image/png", meta, user, name="real-composite")
        if __event_emitter__:
            await __event_emitter__({"type": "chat:message:files", "data": {"files": [{"type": "image", **img}]}})
        await status("완료", True)
        missing = [q for q in queries if q not in found]
        note = f" 못 찾은 재료: {', '.join(missing)}." if missing else ""
        return f"실물 재료 {len(found)}개({', '.join(found)})를 합성한 그림이 채팅에 표시되었습니다.{note}"
