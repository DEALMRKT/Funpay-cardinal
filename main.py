import asyncio, hmac, json, os, re, secrets, time
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from core.plugins import PluginManager
from core.telegram_control import TelegramControl
from core.funpay import (funpay_status, verify_funpay, get_funpay_dashboard, get_funpay_chat, send_funpay_chat_message, get_funpay_order, get_funpay_categories, get_funpay_lots, get_funpay_lot_fields, update_funpay_lot, deactivate_funpay_lot, close_funpay)

ROOT = Path(__file__).parent
manager = PluginManager(ROOT / "plugins", ROOT / "data" / "plugins.json")
bot = TelegramControl(manager)

@asynccontextmanager
async def lifespan(app: FastAPI):
    manager.discover()
    bot_task = asyncio.create_task(bot.run())
    yield
    await close_funpay()
    bot.stop()
    bot_task.cancel()
    try:
        await bot_task
    except asyncio.CancelledError:
        pass

app = FastAPI(title="GARIK SHOP", version="0.4.0", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SESSION_SECRET") or secrets.token_urlsafe(48), same_site="lax", https_only=True)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

def require_admin(request: Request):
    if request.session.get("admin") is not True:
        raise HTTPException(401, "Требуется вход администратора")

@app.get("/")
async def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/healthz")
async def health():
    return {"ok": True, "service": "garik-shop"}

@app.post("/api/login")
async def login(request: Request):
    body = await request.json()
    expected = os.getenv("ADMIN_PASSWORD", "")
    supplied = str(body.get("password", ""))
    if not expected:
        raise HTTPException(503, "Добавьте ADMIN_PASSWORD в переменные окружения Render")
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(401, "Неверный пароль")
    request.session["admin"] = True
    return {"ok": True}

@app.post("/api/logout")
async def logout(request: Request):
    request.session.clear()
    return {"ok": True}

@app.get("/api/status")
async def status(request: Request):
    require_admin(request)
    return {
        "service": "GARIK SHOP",
        "funpay": funpay_status(),
        "telegram": {
            "configured": bool(os.getenv("TG_TOKEN") and os.getenv("USER_ID")),
            "running": bot.running,
            "verified": bool(bot.last_check and bot.last_check.get("verified")),
            "username": (bot.last_check or {}).get("username"),
            "message": (bot.last_check or {}).get("message", "Добавь TG_TOKEN и USER_ID в Render Environment.")
        },
        "security": {
            "admin_password_configured": bool(os.getenv("ADMIN_PASSWORD")),
            "session_secret_configured": bool(os.getenv("SESSION_SECRET"))
        },
        "plugins": manager.summary(),
        "uptime": int(time.monotonic() - STARTED)
    }

@app.post("/api/funpay/check")
async def check_funpay(request: Request):
    require_admin(request)
    return await verify_funpay()


@app.get("/api/funpay/data")
async def funpay_data(request: Request):
    require_admin(request)
    try:
        return await get_funpay_dashboard(force=request.query_params.get('refresh') == '1')
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))
    except Exception:
        raise HTTPException(502, "Не удалось загрузить данные FunPay. Проверь подключение и повтори позже.")

@app.get("/api/funpay/chats/{chat_id}")
async def funpay_chat_history(chat_id: str, request: Request):
    require_admin(request)
    try:
        return await get_funpay_chat(chat_id)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))
    except Exception:
        raise HTTPException(502, "Не удалось открыть историю чата FunPay.")


@app.post("/api/funpay/chats/{chat_id}/messages")
async def funpay_chat_send(chat_id: str, request: Request):
    require_admin(request)
    try:
        body = await request.json()
        message = str(body.get("text", "")).strip()
        if not message or len(message) > 2000:
            raise HTTPException(400, "Сообщение должно содержать от 1 до 2000 символов.")
        return await send_funpay_chat_message(chat_id, message)
    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))
    except Exception:
        raise HTTPException(502, "Не удалось отправить сообщение в FunPay.")


@app.get("/api/funpay/orders/{order_id}")
async def funpay_order_detail(order_id: str, request: Request):
    require_admin(request)
    try:
        return await get_funpay_order(order_id)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))
    except Exception:
        raise HTTPException(502, "Не удалось открыть заказ FunPay.")


@app.get("/api/funpay/categories")
async def funpay_categories(request: Request):
    require_admin(request)
    try:
        return {"categories": await get_funpay_categories()}
    except Exception as exc:
        raise HTTPException(502, "Не удалось загрузить категории FunPay.") from exc


@app.get("/api/funpay/lots/{subcategory_id}")
async def funpay_lots(subcategory_id: int, request: Request):
    require_admin(request)
    try:
        return {"lots": await get_funpay_lots(subcategory_id)}
    except Exception as exc:
        raise HTTPException(502, "Не удалось загрузить товары этой категории.") from exc


@app.get("/api/funpay/lots/{lot_id}/fields")
async def funpay_lot_fields(lot_id: int, request: Request):
    require_admin(request)
    try:
        return await get_funpay_lot_fields(lot_id)
    except Exception as exc:
        raise HTTPException(502, "Не удалось открыть форму товара.") from exc


@app.put("/api/funpay/lots/{lot_id}")
async def funpay_lot_update(lot_id: int, request: Request):
    require_admin(request)
    body = await request.json()
    fields = body.get("fields")
    if not isinstance(fields, dict):
        raise HTTPException(400, "Не переданы поля товара.")
    try:
        return await update_funpay_lot(lot_id, fields)
    except Exception as exc:
        raise HTTPException(502, "FunPay не сохранил товар: " + str(exc)[:180]) from exc


@app.delete("/api/funpay/lots/{lot_id}")
async def funpay_lot_delete(lot_id: int, request: Request):
    require_admin(request)
    try:
        return await deactivate_funpay_lot(lot_id)
    except Exception as exc:
        raise HTTPException(502, "FunPay не подтвердил деактивацию товара.") from exc


@app.post("/api/telegram/check")
async def check_telegram(request: Request):
    require_admin(request)
    return await bot.check_connection()

@app.get("/api/plugins")
async def plugins(request: Request):
    require_admin(request)
    return {"plugins": manager.list_plugins()}


@app.post("/api/plugins/install")
async def install_plugin(request: Request):
    require_admin(request)
    try:
        body = await request.json()
        data = body.get("manifest", {})
        name = str(data.get("name", "")).strip()
        title = str(data.get("title", name)).strip()
        description = str(data.get("description", "")).strip()
        version = str(data.get("version", "1.0.0")).strip()
        if not re.fullmatch(r"[a-zA-Z0-9_-]{2,40}", name):
            raise HTTPException(400, "Имя должно содержать 2–40 символов: латиница, цифры, _ или -.")
        if not title or len(title) > 80 or len(description) > 500 or len(version) > 30:
            raise HTTPException(400, "Проверь длину названия, описания и версии.")
        manager.root.mkdir(parents=True, exist_ok=True)
        folder = manager.root / name
        if folder.exists():
            raise HTTPException(409, "Плагин с таким именем уже существует.")
        folder.mkdir()
        manifest = {"name": name, "title": title, "description": description, "version": version, "enabled": False}
        (folder / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), "utf-8")
        manager.discover()
        return {"ok": True, "message": f"Плагин «{title}» добавлен в каталог. Код не запускался."}
    except json.JSONDecodeError:
        raise HTTPException(400, "Некорректный JSON.")
    except (AttributeError, TypeError):
        raise HTTPException(400, "Неверный формат манифеста.")
    except FileExistsError:
        raise HTTPException(409, "Папка плагина уже существует.")


DRAFTS_FILE = ROOT / "data" / "product_drafts.json"

@app.get("/api/product-drafts")
async def get_product_drafts(request: Request):
    require_admin(request)
    try:
        drafts = json.loads(DRAFTS_FILE.read_text("utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        drafts = []
    changed = False
    for draft in drafts:
        if not draft.get("id"):
            draft["id"] = secrets.token_urlsafe(9)
            changed = True
    if changed:
        DRAFTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        DRAFTS_FILE.write_text(json.dumps(drafts[-100:], ensure_ascii=False, indent=2), "utf-8")
    return {"drafts": drafts[-100:]}

@app.post("/api/product-drafts")
async def save_product_draft(request: Request):
    require_admin(request)
    body = await request.json()
    fields = {k: str(body.get(k, "")).strip() for k in ("subject", "category", "details", "price", "delivery", "title", "description")}
    if not fields["subject"] or not fields["category"] or not fields["details"] or not fields["title"] or not fields["description"]:
        raise HTTPException(400, "Заполни обязательные поля и сначала создай описание.")
    if fields["delivery"] not in ("manual", "auto"):
        raise HTTPException(400, "Неверный способ выдачи.")
    if len(fields["details"]) > 3000 or len(fields["description"]) > 5000 or len(fields["title"]) > 100:
        raise HTTPException(400, "Текст слишком длинный.")
    DRAFTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        drafts = json.loads(DRAFTS_FILE.read_text("utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        drafts = []
    fields["id"] = secrets.token_urlsafe(9)
    drafts.append({**fields, "created_at": int(time.time())})
    DRAFTS_FILE.write_text(json.dumps(drafts[-100:], ensure_ascii=False, indent=2), "utf-8")
    return {"ok": True, "message": "Черновик сохранён на сервере. Он ещё не опубликован на FunPay."}


@app.put("/api/product-drafts/{draft_id}")
async def update_product_draft(draft_id: str, request: Request):
    require_admin(request)
    body = await request.json()
    fields = {k: str(body.get(k, "")).strip() for k in ("subject", "category", "details", "price", "delivery", "title", "description")}
    if not fields["subject"] or not fields["category"] or not fields["details"] or not fields["title"] or not fields["description"]:
        raise HTTPException(400, "Заполни обязательные поля и сначала создай описание.")
    if fields["delivery"] not in ("manual", "auto") or len(fields["details"]) > 3000 or len(fields["description"]) > 5000 or len(fields["title"]) > 100:
        raise HTTPException(400, "Проверь поля и длину текста.")
    try:
        drafts = json.loads(DRAFTS_FILE.read_text("utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        drafts = []
    for i, draft in enumerate(drafts):
        if draft.get("id") == draft_id:
            drafts[i] = {**draft, **fields, "id": draft_id, "updated_at": int(time.time())}
            DRAFTS_FILE.write_text(json.dumps(drafts[-100:], ensure_ascii=False, indent=2), "utf-8")
            return {"ok": True, "message": "Изменения черновика сохранены."}
    raise HTTPException(404, "Черновик не найден.")

@app.delete("/api/product-drafts/{draft_id}")
async def delete_product_draft(draft_id: str, request: Request):
    require_admin(request)
    try:
        drafts = json.loads(DRAFTS_FILE.read_text("utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        drafts = []
    updated = [d for d in drafts if d.get("id") != draft_id]
    if len(updated) == len(drafts):
        raise HTTPException(404, "Черновик не найден.")
    DRAFTS_FILE.write_text(json.dumps(updated, ensure_ascii=False, indent=2), "utf-8")
    return {"ok": True, "message": "Черновик удалён."}

@app.post("/api/plugins/{name}/{action}")
async def plugin_action(name: str, action: str, request: Request):
    require_admin(request)
    if action not in ("enable", "disable"):
        raise HTTPException(400, "Неизвестное действие")
    try:
        return manager.set_enabled(name, action == "enable")
    except KeyError:
        raise HTTPException(404, "Плагин не найден")

STARTED = time.monotonic()
