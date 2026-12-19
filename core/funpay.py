import os
from datetime import datetime, timezone

from funpay_api_python import FunPayAccount, FunPayClient

_LAST_CHECK = None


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
    golden_key = os.getenv("GOLDEN_KEY", "").strip()
    if not golden_key:
        raise RuntimeError("GOLDEN_KEY не настроен в Render.")
    user_agent = os.getenv("FUNPAY_USER_AGENT", "").strip() or None
    client = FunPayClient(golden_key=golden_key, user_agent=user_agent, timeout=20)
    account = FunPayAccount(client)
    return client, account


async def verify_funpay():
    global _LAST_CHECK
    client = None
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
    finally:
        if client is not None:
            await client.close()


async def get_funpay_dashboard():
    client = None
    try:
        client, account = await _load_account()
        me = await account.get_me()
        balance = await account.get_balance()
        counters = await account.get_orders_counters()
        sales = await account.get_sales(include_paid=True, include_closed=False,
                                        include_refunded=False, limit=30)
        chats = await account.get_chats()
        return {
            "ok": True,
            "profile": {"id": me.id, "username": me.username},
            "balance": balance.model_dump(mode="json"),
            "counters": counters,
            "orders": [item.model_dump(mode="json") for item in sales],
            "chats": [item.model_dump(mode="json") for item in chats],
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "read_only": True,
        }
    finally:
        if client is not None:
            await client.close()
