import asyncio
import logging
import os
import secrets
from aiohttp import web
from aiogram.types import Update
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from .db import Database

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "8799034811"))
CURRENCY = os.getenv("CURRENCY", "₽")
db = Database(os.getenv("DB_PATH", "shop.db"))
dp = Dispatcher()
logging.basicConfig(level=logging.INFO)

class AddProduct(StatesGroup):
    title = State()
    description = State()
    price = State()

class OrderFlow(StatesGroup):
    comment = State()
    proof = State()

def owner(uid):
    return uid == OWNER_ID

def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)

def main_menu(uid):
    rows = [[InlineKeyboardButton(text="🛍 Каталог", callback_data="catalog")],
            [InlineKeyboardButton(text="📦 Мои заказы", callback_data="myorders")],
            [InlineKeyboardButton(text="ℹ️ Поддержка", callback_data="support")]]
    if owner(uid):
        rows.append([InlineKeyboardButton(text="⚙️ Панель владельца", callback_data="admin")])
    return kb(rows)

def admin_menu():
    return kb([[InlineKeyboardButton(text="➕ Добавить товар", callback_data="add")],
               [InlineKeyboardButton(text="📦 Товары", callback_data="manage")],
               [InlineKeyboardButton(text="🧾 Заказы", callback_data="orders")],
               [InlineKeyboardButton(text="📊 Статистика", callback_data="stats")],
               [InlineKeyboardButton(text="⬅️ В меню", callback_data="home")]])

@dp.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("✨ <b>MURRLEY SHOP</b>\n<i>Цифровые решения для CRMP-проектов</i>\n\nВыберите раздел:", reply_markup=main_menu(m.from_user.id))

@dp.message(Command("admin"))
async def admin_cmd(m: Message):
    if owner(m.from_user.id):
        await m.answer("⚙️ <b>Панель владельца</b>", reply_markup=admin_menu())

@dp.callback_query(F.data == "home")
async def home(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.message.edit_text("✨ <b>MURRLEY SHOP</b>\n\nВыберите раздел:", reply_markup=main_menu(c.from_user.id))
    await c.answer()

@dp.callback_query(F.data == "admin")
async def admin(c: CallbackQuery):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    await c.message.edit_text("⚙️ <b>Панель владельца</b>", reply_markup=admin_menu())
    await c.answer()

@dp.callback_query(F.data == "catalog")
async def catalog(c: CallbackQuery):
    products = db.products()
    if not products:
        await c.message.edit_text("🛍 <b>Каталог</b>\n\nТовары скоро появятся.", reply_markup=kb([[InlineKeyboardButton(text="⬅️ В меню", callback_data="home")]]))
    else:
        rows = [[InlineKeyboardButton(text=f'{p["title"]} · {p["price"]:g} {CURRENCY}', callback_data=f'product:{p["id"]}')] for p in products]
        rows.append([InlineKeyboardButton(text="⬅️ В меню", callback_data="home")])
        await c.message.edit_text("🛍 <b>Каталог MURRLEY SHOP</b>\nВыберите товар:", reply_markup=kb(rows))
    await c.answer()

@dp.callback_query(F.data.startswith("product:"))
async def product(c: CallbackQuery):
    p = db.product(int(c.data.split(":")[1]))
    if not p or not p["active"]:
        await c.answer("Товар недоступен", show_alert=True); return
    await c.message.edit_text(f'💎 <b>{p["title"]}</b>\n\n{p["description"]}\n\n💰 Цена: <b>{p["price"]:g} {CURRENCY}</b>',
        reply_markup=kb([[InlineKeyboardButton(text="🛒 Заказать", callback_data=f'order:{p["id"]}')],
                         [InlineKeyboardButton(text="⬅️ Каталог", callback_data="catalog")]]))
    await c.answer()

@dp.callback_query(F.data.startswith("order:"))
async def order_start(c: CallbackQuery, state: FSMContext):
    pid = int(c.data.split(":")[1])
    if not db.product(pid):
        await c.answer("Товар не найден", show_alert=True); return
    await state.update_data(pid=pid)
    await state.set_state(OrderFlow.comment)
    await c.message.answer("Напишите комментарий к заказу или отправьте «-», если комментария нет.")
    await c.answer()

@dp.message(OrderFlow.comment)
async def order_finish(m: Message, state: FSMContext, bot: Bot):
    d = await state.get_data()
    p = db.product(d["pid"])
    if not p or not p["active"]:
        await m.answer("Этот товар больше недоступен."); await state.clear(); return
    comment = (m.text or "").strip()
    if not comment or comment == "-": comment = "Без комментария"
    oid = db.order(m.from_user.id, m.from_user.username or "", p["title"], p["price"], comment)
    uname = "@" + m.from_user.username if m.from_user.username else "не указан"
    notice = (f"🆕 <b>Новый заказ #{oid}</b>\nТовар: <b>{p['title']}</b>\nЦена: {p['price']:g} {CURRENCY}"
              f"\nПокупатель: {m.from_user.full_name}\nUsername: {uname}\nID: <code>{m.from_user.id}</code>\nКомментарий: {comment}")
    actions = kb([[InlineKeyboardButton(text="✅ Принять", callback_data=f"status:{oid}:В работе"),
                   InlineKeyboardButton(text="🏁 Завершить", callback_data=f"status:{oid}:Завершён")],
                  [InlineKeyboardButton(text="❌ Отменить", callback_data=f"status:{oid}:Отменён")]])
    try:
        await bot.send_message(OWNER_ID, notice, reply_markup=actions)
        payment_details = os.getenv("PAYMENT_DETAILS", "").strip()
        if payment_details:
            await m.answer(
                f"✅ Заказ #{oid} создан!\n\n💳 <b>Оплата переводом</b>\nПереведите сумму {p['price']:g} {CURRENCY} по реквизитам:\n<code>{payment_details}</code>\n\nПосле перевода отправьте сюда фото или скриншот подтверждения. Не отправляйте PIN, CVV/CVC или коды из SMS.",
                reply_markup=main_menu(m.from_user.id)
            )
            await state.update_data(order_id=oid)
            await state.set_state(OrderFlow.proof)
        else:
            await m.answer(f"✅ Заказ #{oid} создан! Владелец получил уведомление. Реквизиты оплаты пока не настроены.", reply_markup=main_menu(m.from_user.id))
            await state.clear()
    except Exception:
        await m.answer(f"Заказ #{oid} сохранён, но уведомление не доставлено. Владелец должен открыть бота и нажать /start.")
        await state.clear()

@dp.message(OrderFlow.proof, F.photo)
async def payment_proof(m: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    oid = data.get("order_id")
    caption = f"🧾 <b>Подтверждение оплаты заказа #{oid}</b>\nПокупатель: {m.from_user.full_name}\nID: <code>{m.from_user.id}</code>"
    try:
        await bot.send_photo(OWNER_ID, m.photo[-1].file_id, caption=caption)
        await m.answer("✅ Подтверждение отправлено владельцу. Дождитесь проверки оплаты.")
    except Exception:
        await m.answer("Не удалось отправить подтверждение. Попробуйте позже.")
    await state.clear()

@dp.message(OrderFlow.proof)
async def payment_proof_hint(m: Message):
    await m.answer("Отправьте подтверждение оплаты именно фотографией или скриншотом. Не присылайте PIN, CVV/CVC или SMS-коды.")

@dp.callback_query(F.data.startswith("status:"))
async def status(c: CallbackQuery, bot: Bot):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    _, oid, st = c.data.split(":", 2)
    order = db.set_status(int(oid), st)
    if order:
        try: await bot.send_message(order["user_id"], f"📦 Статус заказа #{oid}: <b>{st}</b>")
        except Exception: pass
        await c.message.edit_reply_markup(reply_markup=None)
        await c.answer("Статус обновлён")
    else:
        await c.answer("Заказ не найден", show_alert=True)

@dp.callback_query(F.data == "myorders")
async def myorders(c: CallbackQuery):
    orders = db.user_orders(c.from_user.id)
    text = "📦 <b>Мои заказы</b>\n\n" + ("\n\n".join(f'#{o["id"]} · {o["title"]}\n{o["price"]:g} {CURRENCY} · {o["status"]}' for o in orders) if orders else "Заказов пока нет.")
    await c.message.edit_text(text, reply_markup=kb([[InlineKeyboardButton(text="⬅️ В меню", callback_data="home")]]))
    await c.answer()

@dp.callback_query(F.data == "support")
async def support(c: CallbackQuery):
    await c.message.edit_text("ℹ️ <b>Поддержка</b>\n\nПо вопросам заказа напишите владельцу магазина.", reply_markup=kb([[InlineKeyboardButton(text="⬅️ В меню", callback_data="home")]]))
    await c.answer()

@dp.callback_query(F.data == "add")
async def add_start(c: CallbackQuery, state: FSMContext):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    await state.set_state(AddProduct.title)
    await c.message.answer("Введите название товара:")
    await c.answer()

@dp.message(AddProduct.title)
async def add_title(m: Message, state: FSMContext):
    if not owner(m.from_user.id): await state.clear(); return
    await state.update_data(title=(m.text or "")[:100])
    await state.set_state(AddProduct.description)
    await m.answer("Введите описание:")

@dp.message(AddProduct.description)
async def add_description(m: Message, state: FSMContext):
    if not owner(m.from_user.id): await state.clear(); return
    await state.update_data(description=(m.text or "")[:1500])
    await state.set_state(AddProduct.price)
    await m.answer("Введите цену числом:")

@dp.message(AddProduct.price)
async def add_price(m: Message, state: FSMContext):
    if not owner(m.from_user.id): await state.clear(); return
    try: price = float((m.text or "").replace(",", "."))
    except ValueError:
        await m.answer("Введите корректное число."); return
    if price < 0:
        await m.answer("Цена не может быть отрицательной."); return
    d = await state.get_data()
    pid = db.add_product(d["title"], d["description"], price)
    await state.clear()
    await m.answer(f'✅ Товар «{d["title"]}» добавлен, ID {pid}.', reply_markup=admin_menu())

@dp.callback_query(F.data == "manage")
async def manage(c: CallbackQuery):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    products = db.conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    rows = [[InlineKeyboardButton(text=f'#{p["id"]} {p["title"]} {"🟢" if p["active"] else "🔴"}', callback_data=f"toggle:{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton(text="⬅️ В панель", callback_data="admin")])
    await c.message.edit_text("📦 Нажмите на товар, чтобы включить/выключить его:", reply_markup=kb(rows))
    await c.answer()

@dp.callback_query(F.data.startswith("toggle:"))
async def toggle(c: CallbackQuery):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    db.toggle_product(int(c.data.split(":")[1]))
    await c.answer("Статус товара изменён")
    products = db.conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    rows = [[InlineKeyboardButton(text=f'#{p["id"]} {p["title"]} {"🟢" if p["active"] else "🔴"}', callback_data=f"toggle:{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton(text="⬅️ В панель", callback_data="admin")])
    await c.message.edit_reply_markup(reply_markup=kb(rows))

@dp.callback_query(F.data == "orders")
async def orders(c: CallbackQuery):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    items = db.orders()
    text = "🧾 <b>Последние заказы</b>\n\n" + ("\n\n".join(f'#{o["id"]} · {o["title"]}\n{o["price"]:g} {CURRENCY} · {o["status"]}' for o in items[:15]) if items else "Заказов нет.")
    await c.message.edit_text(text, reply_markup=kb([[InlineKeyboardButton(text="⬅️ В панель", callback_data="admin")]]))
    await c.answer()

@dp.callback_query(F.data == "stats")
async def stats(c: CallbackQuery):
    if not owner(c.from_user.id):
        await c.answer("Доступ запрещён", show_alert=True); return
    s = db.stats()
    await c.message.edit_text(f"📊 <b>Статистика</b>\n\nАктивных товаров: {s[0]}\nЗаказов: {s[1]}\nЗавершено: {s[2]}\nВыручка: {s[3]:g} {CURRENCY}",
        reply_markup=kb([[InlineKeyboardButton(text="⬅️ В панель", callback_data="admin")]]))
    await c.answer()

async def main():
    if not TOKEN:
        raise RuntimeError("Установите BOT_TOKEN в переменных окружения.")
    external_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not external_url:
        raise RuntimeError("RENDER_EXTERNAL_URL не задан. Запустите сервис на Render.")
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    me = await bot.get_me()
    secret = secrets.token_urlsafe(32)
    await bot.set_webhook(f"{external_url}/telegram/webhook", secret_token=secret)
    logging.info("MURRLEY SHOP запущен как @%s; webhook установлен", me.username)

    async def health(_request):
        return web.Response(text="MURRLEY SHOP is running")

    async def telegram_webhook(request):
        if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != secret:
            return web.Response(status=403, text="Forbidden")
        payload = await request.json()
        update = Update.model_validate(payload, context={"bot": bot})
        await dp.feed_update(bot, update)
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_post("/telegram/webhook", telegram_webhook)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "10000")))
    await site.start()
    try:
        await asyncio.Event().wait()
    finally:
        await bot.delete_webhook()
        await runner.cleanup()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
