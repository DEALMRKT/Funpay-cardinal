import asyncio, os
import httpx

class TelegramControl:
    def __init__(self, plugins):
        self.plugins = plugins
        self.running = False
        self.stopping = False
        self.last_check = None

    def stop(self):
        self.stopping = True

    async def check_connection(self):
        token = os.getenv("TG_TOKEN", "").strip()
        admin_id = os.getenv("USER_ID", "").strip()
        if not token or not admin_id:
            self.last_check = {
                "configured": False,
                "verified": False,
                "message": "Добавь TG_TOKEN и USER_ID в Render Environment."
            }
            return self.last_check

        url = f"https://api.telegram.org/bot{token}/getMe"
        try:
            async with httpx.AsyncClient(timeout=12) as client:
                response = await client.get(url)
                response.raise_for_status()
                payload = response.json()
            if not payload.get("ok") or not payload.get("result"):
                raise ValueError("Telegram API не подтвердил токен.")
            user = payload["result"]
            self.last_check = {
                "configured": True,
                "verified": True,
                "username": user.get("username"),
                "first_name": user.get("first_name"),
                "message": "Telegram-бот успешно подтверждён."
            }
        except httpx.HTTPStatusError as exc:
            message = "Telegram отклонил токен. Проверь TG_TOKEN." if exc.response.status_code == 401 else f"Telegram вернул HTTP {exc.response.status_code}."
            self.last_check = {"configured": True, "verified": False, "message": message}
        except (httpx.HTTPError, ValueError):
            self.last_check = {
                "configured": True,
                "verified": False,
                "message": "Не удалось проверить Telegram. Проверь сеть и токен."
            }
        return self.last_check

    async def run(self):
        token = os.getenv("TG_TOKEN", "").strip()
        admin_id = os.getenv("USER_ID", "").strip()
        if not token or not admin_id:
            return
        check = await self.check_connection()
        if not check.get("verified"):
            return

        self.running = True
        offset = None
        url = f"https://api.telegram.org/bot{token}"
        try:
            async with httpx.AsyncClient(timeout=35) as client:
                while not self.stopping:
                    try:
                        response = await client.get(url + "/getUpdates", params={"timeout": 25, "offset": offset})
                        response.raise_for_status()
                        for update in response.json().get("result", []):
                            offset = update["update_id"] + 1
                            message = update.get("message", {})
                            chat = message.get("chat", {})
                            if str(chat.get("id", "")) != admin_id:
                                continue
                            text = (message.get("text") or "").strip()
                            reply = self.handle(text)
                            if reply:
                                await client.post(url + "/sendMessage", json={"chat_id": admin_id, "text": reply})
                    except (httpx.HTTPError, ValueError):
                        await asyncio.sleep(5)
        finally:
            self.running = False

    def handle(self, text):
        parts = text.split()
        command = parts[0].lower() if parts else ""
        if command in ("/start", "/help"):
            return "GARIK SHOP\\n/status — состояние\\n/plugins — список плагинов\\n/enable ИМЯ — включить\\n/disable ИМЯ — выключить"
        if command == "/status":
            s = self.plugins.summary()
            return f"GARIK SHOP работает. Плагины: {s['enabled']}/{s['total']} включено."
        if command == "/plugins":
            items = self.plugins.list_plugins()
            return "\\n".join(f"{'🟢' if p['enabled'] else '⚪'} {p['name']} — {p['title']}" for p in items) or "Плагины не найдены."
        if command in ("/enable", "/disable") and len(parts) == 2:
            try:
                result = self.plugins.set_enabled(parts[1], command == "/enable")
                return f"Плагин {parts[1]} {'включён' if result['enabled'] else 'выключен'}."
            except KeyError:
                return "Плагин не найден."
        return "Неизвестная команда. Напишите /help."
