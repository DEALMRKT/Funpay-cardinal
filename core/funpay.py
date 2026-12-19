import json
import os
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

_LAST_CHECK = None

def funpay_status():
    configured = bool(os.getenv("GOLDEN_KEY", "").strip())
    if not configured:
        return {
            "key_configured": False,
            "connection": "not_configured",
            "message": "Добавь GOLDEN_KEY в Render Environment."
        }
    if _LAST_CHECK:
        return {**_LAST_CHECK, "key_configured": True}
    return {
        "key_configured": True,
        "connection": "not_checked",
        "message": "Ключ задан. Нажми «Проверить подключение»."
    }

async def verify_funpay():
    """Read-only session check against the FunPay account page."""
    global _LAST_CHECK
    golden_key = os.getenv("GOLDEN_KEY", "").strip()
    if not golden_key:
        _LAST_CHECK = None
        return funpay_status()

    user_agent = os.getenv(
        "FUNPAY_USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ).strip()
    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.7",
        "Cookie": f"golden_key={golden_key}",
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(20.0, connect=10.0),
            follow_redirects=True,
            headers=headers,
        ) as client:
            response = await client.get("https://funpay.com/")
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        username_node = soup.select_one(".user-link-name")
        if username_node is None:
            _LAST_CHECK = {
                "connection": "unauthorized",
                "message": "FunPay не подтвердил сессию. Проверь Golden Key и срок его действия.",
                "checked_at": datetime.now(timezone.utc).isoformat(),
            }
            return {**_LAST_CHECK, "key_configured": True}

        username = username_node.get_text(" ", strip=True)
        body = soup.body
        user_id = None
        if body and body.get("data-app-data"):
            try:
                app_data = json.loads(body["data-app-data"])
                user_id = app_data.get("userId")
            except (TypeError, ValueError):
                user_id = None

        balance_node = soup.select_one(".badge-balance")
        balance = balance_node.get_text(" ", strip=True) if balance_node else None
        sales_node = soup.select_one(".badge-trade")
        active_sales = sales_node.get_text(" ", strip=True) if sales_node else "0"

        _LAST_CHECK = {
            "connection": "connected",
            "message": "Аккаунт FunPay успешно подтверждён.",
            "username": username,
            "user_id": str(user_id) if user_id is not None else None,
            "balance": balance,
            "active_sales": active_sales,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        return {**_LAST_CHECK, "key_configured": True}
    except httpx.TimeoutException:
        _LAST_CHECK = {
            "connection": "error",
            "message": "FunPay не ответил вовремя. Попробуй проверить подключение позже.",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    except httpx.HTTPStatusError as exc:
        _LAST_CHECK = {
            "connection": "error",
            "message": f"FunPay вернул HTTP {exc.response.status_code}.",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    except httpx.HTTPError:
        _LAST_CHECK = {
            "connection": "error",
            "message": "Не удалось связаться с FunPay. Проверь доступность сайта.",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception:
        _LAST_CHECK = {
            "connection": "error",
            "message": "Не удалось разобрать ответ FunPay. Возможно, сайт изменил страницу.",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    return {**_LAST_CHECK, "key_configured": True}
