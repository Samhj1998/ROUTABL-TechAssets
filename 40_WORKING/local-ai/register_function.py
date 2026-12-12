"""Open WebUI 함수(필터) 등록·전역 활성화: python register_function.py date_table (2026-12-12)
실행: FRONTEND_BUILD_DIR=…/open_webui/frontend WEBUI_SECRET_KEY=$(cat ~/.open-webui/.webui_secret_key) DATA_DIR=~/.open-webui <open-webui python>"""
import asyncio, os, sys

FID = sys.argv[1] if len(sys.argv) > 1 else "date_table"
SRC = os.path.expanduser(f"~/.open-webui/tools/{FID}.py")


async def main():
    from open_webui.models.functions import Functions, FunctionForm, FunctionMeta
    from open_webui.models.users import Users
    from open_webui.utils.plugin import load_function_module_by_id, replace_imports
    users = await Users.get_users()
    admin = [u for u in (users["users"] if isinstance(users, dict) else users) if u.role == "admin"][0]
    content = replace_imports(open(SRC, encoding="utf-8").read())
    r = await load_function_module_by_id(FID, content=content)
    mod, ftype, front = r[0], r[1], r[2]
    form = FunctionForm(id=FID, name=front.get("title", FID), content=content,
                        meta=FunctionMeta(description=front.get("description", ""), manifest=front))
    if await Functions.get_function_by_id(FID):
        await Functions.delete_function_by_id(FID)
    f = await Functions.insert_new_function(admin.id, ftype, form)
    await Functions.update_function_by_id(FID, {"is_active": True, "is_global": True})
    g = await Functions.get_function_by_id(FID)
    print("function:", FID, ftype, bool(f), "active", g.is_active, "global", g.is_global)


asyncio.run(main())
