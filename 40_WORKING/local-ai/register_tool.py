import asyncio, os, sys

TOOL_ID = "find_open_folder"
MODEL_ID = "gemma3:12b"
SRC = os.path.expanduser("~/.open-webui/tools/find_open_folder.py")


async def main():
    from open_webui.models.tools import Tools, ToolForm, ToolMeta
    from open_webui.models.models import Models, ModelForm, ModelMeta, ModelParams
    from open_webui.models.users import Users
    from open_webui.utils.plugin import load_tool_module_by_id, replace_imports
    from open_webui.utils.tools import get_tool_specs

    users = await Users.get_users()
    admin = [u for u in (users["users"] if isinstance(users, dict) else users) if u.role == "admin"][0]
    content = replace_imports(open(SRC, encoding="utf-8").read())
    mod, front, _ = await load_tool_module_by_id(TOOL_ID, content=content)
    specs = get_tool_specs(mod)
    meta = ToolMeta(description=front.get("description", ""), manifest=front)
    form = ToolForm(id=TOOL_ID, name=front.get("title", TOOL_ID), content=content, meta=meta,
                    access_grants=[{"principal_type": "user", "principal_id": "*", "permission": "read"}])
    if await Tools.get_tool_by_id(TOOL_ID):
        await Tools.delete_tool_by_id(TOOL_ID)
    t = await Tools.insert_new_tool(admin.id, form, specs, module=mod)
    print("tool:", bool(t), [s["name"] for s in specs])

    m = await Models.get_model_by_id(MODEL_ID)
    if m:
        await Models.delete_model_by_id(MODEL_ID)
    mf = ModelForm(id=MODEL_ID, base_model_id=None, name=MODEL_ID,
                   meta=ModelMeta(toolIds=[TOOL_ID]), params=ModelParams(),
                   access_grants=[{"principal_type": "user", "principal_id": "*", "permission": "read"}])
    print("model:", bool(await Models.insert_new_model(mf, admin.id)))


asyncio.run(main())
