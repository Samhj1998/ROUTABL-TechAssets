"""모델별 기본 설정: qwen3=주력(도구 직접 호출 native), gemma3=이미지 읽기(legacy)."""
import asyncio

TOOLS = ["find_open_folder", "draw_image"]
SYSTEM = "항상 한국어로 답한다. 도구에 넘기는 그림 설명(prompt)만 영어로 쓰고, 사용자에게 하는 말은 모두 한국어로 짧고 쉽게 쓴다."

MODELS = {
    "qwen3-vl:30b": {"desc": "주력: 글·이미지 읽기·요약·파일 찾기·그림", "params": {"function_calling": "native"},
                     "caps": {"vision": True, "image_generation": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "qwen3:30b-a3b": {"desc": "주력: 요약·분류·초안·파일 찾기", "params": {"function_calling": "native"},
                      "caps": {"image_generation": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "qwen3:8b": {"desc": "예비: 가벼운 모델(무거운 앱과 함께 쓸 때)", "params": {"function_calling": "native"},
                 "caps": {"image_generation": True, "builtin_tools": True, "file_upload": True, "citations": True, "status_updates": True}},
    "gemma3:12b": {"desc": "이미지 읽기(스크린샷·영수증)", "params": {"function_calling": "legacy"},
                   "caps": {"vision": True, "image_generation": True, "builtin_tools": True, "file_upload": True, "citations": True}},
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
                      meta=ModelMeta(description=c["desc"], toolIds=TOOLS, capabilities=c["caps"], defaultFeatureIds=(["image_generation"] if c["caps"].get("image_generation") else [])), params=ModelParams(**c["params"], system=SYSTEM),
                      access_grants=[{"principal_type": "user", "principal_id": "*", "permission": "read"}])
        print(mid, bool(await Models.insert_new_model(f, admin.id)))


asyncio.run(main())
