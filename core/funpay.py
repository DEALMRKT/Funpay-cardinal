import os
import asyncio
from datetime import datetime, timezone

from funpay_api_python import FunPayAccount, FunPayClient

_LAST_CHECK = None
_CLIENT = None
_ACCOUNT = None
_ACCOUNT_READY = False
_ACCOUNT_LOCK = asyncio.Lock()
_DASHBOARD_CACHE = None
_DASHBOARD_CACHE_AT = 0.0


def funpay_status():
    configured = bool(os.getenv("GOLDEN_KEY", "").strip())
    if not configured:
        return {"key_configured": False, "connection": "not_configured",
                "message": "Добавь GOLDEN_KEY в Render Environment."}
    if _LAST_CHECK:
        return {**_LAST_CHECK, "key_configured": True}
    return {"key_configured": True, "connection": "not_checked",
            "message": "Ключ задан. Нажми «Проверить подключение»."}


async def _load_account():
    global _CLIENT, _ACCOUNT, _ACCOUNT_READY
    golden_key = os.getenv("GOLDEN_KEY", "").strip()
    if not golden_key:
        raise RuntimeError("GOLDEN_KEY не настроен в Render.")
    async with _ACCOUNT_LOCK:
        if _CLIENT is None or _ACCOUNT is None:
            user_agent = os.getenv("FUNPAY_USER_AGENT", "").strip() or None
            _CLIENT = FunPayClient(golden_key=golden_key, user_agent=user_agent, timeout=12)
            _ACCOUNT = FunPayAccount(_CLIENT)
            _ACCOUNT_READY = False
        if not _ACCOUNT_READY:
            await _ACCOUNT.get_me()
            _ACCOUNT_READY = True
        return _CLIENT, _ACCOUNT


async def close_funpay():
    global _CLIENT, _ACCOUNT, _ACCOUNT_READY, _DASHBOARD_CACHE
    async with _ACCOUNT_LOCK:
        if _CLIENT is not None:
            await _CLIENT.close()
        _CLIENT = None
        _ACCOUNT = None
        _ACCOUNT_READY = False
        _DASHBOARD_CACHE = None


async def verify_funpay():
    global _LAST_CHECK
    try:
        client, account = await _load_account()
        me = await account.get_me()
        balance = await account.get_balance()
        _LAST_CHECK = {
            "connection": "connected",
            "message": "Аккаунт FunPay подтверждён.",
            "username": me.username,
            "user_id": str(me.id),
            "balance": f"{balance.total_rub:.2f} ₽",
            "active_sales": "—",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        return {**_LAST_CHECK, "key_configured": True}
    except Exception as exc:
        _LAST_CHECK = {
            "connection": "unauthorized" if "Unauthorized" in type(exc).__name__ else "error",
            "message": "Не удалось получить данные FunPay. Проверь Golden Key или повтори позже.",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        return {**_LAST_CHECK, "key_configured": bool(os.getenv("GOLDEN_KEY", "").strip())}


async def get_funpay_dashboard(force: bool = False):
    global _DASHBOARD_CACHE, _DASHBOARD_CACHE_AT
    now = asyncio.get_running_loop().time()
    if not force and _DASHBOARD_CACHE is not None and now - _DASHBOARD_CACHE_AT < 12:
        return _DASHBOARD_CACHE
    client, account = await _load_account()
    me, balance, counters, sales, chats = await asyncio.gather(
        account.get_me(), account.get_balance(), account.get_orders_counters(),
        account.get_sales(include_paid=True, include_closed=False, include_refunded=False, limit=30),
        account.get_chats(),
    )
    _DASHBOARD_CACHE = {
        "ok": True,
        "profile": {"id": me.id, "username": me.username,
                    "active_sales": counters.get("seller"),
                    "active_purchases": counters.get("buyer")},
        "balance": balance.model_dump(mode="json"),
        "counters": counters,
        "orders": [item.model_dump(mode="json") for item in sales],
        "chats": [item.model_dump(mode="json") for item in chats],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "read_only": True,
    }
    _DASHBOARD_CACHE_AT = now
    return _DASHBOARD_CACHE

async def get_funpay_chat(chat_id: str):
    client, account = await _load_account()
    messages = await account.get_chat_history(chat_id)
    return {"chat": {"id": chat_id}, "messages": [m.model_dump(mode="json") for m in messages]}


async def send_funpay_chat_message(chat_id: str, message: str):
    global _DASHBOARD_CACHE
    client, account = await _load_account()
    result = await account.send_message(chat_id, message)
    message_id = result.message_id
    if message_id is None:
        history = await account.get_chat_history(chat_id)
        match = next((item for item in reversed(history) if item.text == message and not item.is_incoming), None)
        if match is None:
            raise RuntimeError("FunPay не подтвердил отправку сообщения. Проверь диалог на FunPay.")
        message_id = match.id
    _DASHBOARD_CACHE = None
    return {"ok": True, "chat_id": str(result.chat_id), "message_id": message_id}

async def get_funpay_order(order_id: str):
    client, account = await _load_account()
    order = await account.get_order(order_id)
    return order.model_dump(mode="json")


async def get_funpay_categories():
    client, account = await _load_account()
    categories = await account.get_categories()
    return [c.model_dump(mode="json") for c in categories]


async def get_funpay_lots(subcategory_id: int):
    client, account = await _load_account()
    lots = await account.get_my_lots(subcategory_id)
    return [lot.model_dump(mode="json") for lot in lots]


async def get_funpay_lot_fields(lot_id: int):
    client, account = await _load_account()
    lot = await account.get_lot_fields(lot_id)
    return lot.model_dump(mode="json")


async def update_funpay_lot(lot_id: int, fields: dict):
    global _DASHBOARD_CACHE
    client, account = await _load_account()
    result = await account.save_lot(lot_id, fields)
    if not result.saved:
        raise RuntimeError(result.error or "FunPay не сохранил изменения товара.")
    _DASHBOARD_CACHE = None
    return {"ok": True, "lot_id": lot_id}


async def deactivate_funpay_lot(lot_id: int):
    global _DASHBOARD_CACHE
    client, account = await _load_account()
    result = await account.delete_lot(lot_id)
    if not result.saved:
        raise RuntimeError(result.error or "FunPay не подтвердил деактивацию товара.")
    _DASHBOARD_CACHE = None
    return {"ok": True, "lot_id": lot_id}
