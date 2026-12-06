"""모델별 기본 설정: qwen3=주력(도구 직접 호출 native), gemma3=이미지 읽기(legacy)."""
import asyncio

TOOLS = ["find_open_folder", "draw_image", "server:mcp:desktop-commander", "server:mcp:firebase"]
SYSTEM = "항상 한국어로 답한다. 도구에 넘기는 그림 설명(prompt)만 영어로 쓰고, 사용자에게 하는 말은 모두 한국어로 짧고 쉽게 쓴다. 도구로 찾은 결과(파일 목록·검색 결과 등)는 '확인했다'로 끝내지 말고 핵심 내용을 목록으로 보여 준다. 정보가 필요하면 '확인하겠다·검색 중'이라고 말하지 말고 바로 도구를 호출한다. 최신 정보(날씨·뉴스·가격 등)는 반드시 search_web을 먼저 호출한다. 그림 요청에서 실물이 있는 대상(차·장비·제품·건물·실제 장소)은 draw_image의 real_objects에 한국어 검색어로 넣는다(거리·하늘 같은 일반 배경은 넣지 않는다). 상상 대상만 비워 둔다."

# 기본 내장 도구 중 안 쓰는 것은 꺼서 매 질문마다 모델이 읽는 분량을 줄인다(속도)
OFF = ["automations", "calendar", "channels", "chats", "code_interpreter", "memory", "notes", "notifications", "skills",
       "subagents", "tasks", "tools", "users", "video_generation", "visualizations", "user_input"]
BUILTIN = {k: False for k in OFF}

MODELS = {
    "qwen3-vl:30b-a3b-instruct": {"desc": "주력(빠름): 글·이미지 읽기·요약·파일 찾기·그림·검색", "params": {"function_calling": "native"},
                     "caps": {"vision": True, "image_generation": True, "web_search": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "qwen3-vl:30b": {"desc": "깊게 생각(느림): 복잡한 추론이 필요할 때", "params": {"function_calling": "native"},
                     "caps": {"vision": True, "image_generation": True, "web_search": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "qwen3:30b-a3b": {"desc": "주력: 요약·분류·초안·파일 찾기", "params": {"function_calling": "native"},
                      "caps": {"image_generation": True, "web_search": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "qwen3:8b": {"desc": "예비: 가벼운 모델(무거운 앱과 함께 쓸 때)", "params": {"function_calling": "native"},
                 "caps": {"image_generation": True, "web_search": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "gemma3:12b": {"desc": "이미지 읽기(스크린샷·영수증)", "params": {"function_calling": "legacy"},
                   "caps": {"vision": True, "image_generation": True, "web_search": True, "builtin_tools": True, "file_upload": True, "citations": True}},
}


async def main():
    from open_webui.models.models import Models, ModelForm, ModelMeta, ModelParams
    from open_webui.models.users import Users
    users = await Users.get_users()
    admin = [u for u in (users["users"] if isinstance(users, dict) else users) if u.role == "admin"][0]
    for mid, c in MODELS.items():
        if await Models.get_model_by_id(mid):
            await Models.delete_model_by_id(mid)
        f = ModelForm(id=mid, base_model_id=None, name=mid,
                      meta=ModelMeta(description=c["desc"], toolIds=TOOLS, capabilities=c["caps"], builtinTools=BUILTIN, defaultFeatureIds=(["image_generation", "web_search"] if c["caps"].get("image_generation") else [])), params=ModelParams(**c["params"], system=SYSTEM, think=False, keep_alive="30m"),
                      access_grants=[{"principal_type": "user", "principal_id": "*", "permission": "read"}])
        print(mid, bool(await Models.insert_new_model(f, admin.id)))


asyncio.run(main())
