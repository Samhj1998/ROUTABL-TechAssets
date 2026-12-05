"""
title: 그림 그리기
description: 실물 재료 원칙(README 규칙 10) — 실물이 있는 대상은 웹에서 실사 사진을 찾아 재료로 쓰고(최대 4장, FLUX.2 Klein) 배치·합성만 생성한다. 실물이 없는 상상 장면만 Z-Image로 그린다.
version: 3.0.0
"""

import asyncio, os, time, urllib.request

MFLUX = os.path.expanduser("~/.local/bin/mflux-generate-flux2-edit")
REF_DIR = os.path.expanduser("~/.open-webui/refs")
MAX_REFS = 4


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


class Tools:
    def __init__(self):
        pass

    async def draw_image(self, prompt: str, real_objects: str = "", size: str = "1024x768", __request__=None,
                         __user__=None, __event_emitter__=None, __chat_id__=None, __message_id__=None,
                         __metadata__=None, __event_call__=None) -> str:
        """
        Draw (generate) an image and show it in the chat. Use this whenever the user asks to draw, create, make or generate a picture.
        RULE: real things are materials, only the arrangement is generated. Every REAL thing in the request (a specific car model,
        device, product, building, landmark, real place/street) must be listed in real_objects as a Korean web image search query,
        separated by "|" (max 4), e.g. "기아 모하비 검정 | 다마스 흰색 실사 | 대구 동성로 거리". Leave real_objects empty ONLY for
        purely imaginary subjects (black hole, spaceship, fantasy).
        :param prompt: Detailed English description of the final image: arrangement, lighting, mood, style. Refer to the real objects as "the car in image 1", "the van in image 2", "the street in image 3" in the same order as real_objects.
        :param real_objects: Korean image search queries for each real object, separated by "|" (max 4), or empty
        :param size: WIDTHxHEIGHT, e.g. "1024x768"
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
        full_prompt = (f"{prompt} Reference images: {order}. Use the real objects exactly as they appear in the reference "
                       f"images (same design, shape, color, grille, lights, emblem); only arrange them and change the "
                       f"scene, lighting and camera. Blank license plates.")
        out = os.path.join(REF_DIR, f"out_{int(time.time())}.png")
        await status(f"실물 사진 {len(refs)}장을 재료로 합성 중(약 1~2분)")
        proc = await asyncio.create_subprocess_exec(
            MFLUX, "--model", "flux2-klein-4b", "-q", "8", "--image-paths", *refs, "--prompt", full_prompt,
            "--width", str(w), "--height", str(h), "--steps", "6", "--output", out,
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
