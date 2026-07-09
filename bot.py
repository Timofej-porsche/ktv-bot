"""
KTV Store — бот-каталог.
Схема: копим прайсы (THLS PDF + Apple-опт текст) -> «Собрать каталог» ->
слияние по min-цене -> дерево категорий -> клиент листает кнопками в боте.
Канал = витрина-анонсы (постим отдельной командой).
"""
import asyncio
import logging
import os
import tempfile

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from aiogram.types import (Message, CallbackQuery,
                           InlineKeyboardMarkup, InlineKeyboardButton)

import config
import parsers
import catalog_store

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

logging.basicConfig(level=logging.INFO)
bot = Bot(BOT_TOKEN)
dp = Dispatcher()

builder = catalog_store.CatalogBuilder()
TREE = {}            # опубликованное дерево, которое листают клиенты
# короткие id для callback (у Telegram лимит 64 байта на callback_data)
NODE = {}            # id -> ("sec", section) / ("brand", sec, brand) / ("series", sec, brand, series)
_nid = {"n": 0}

SECTION_ORDER = ["Смартфоны", "Планшеты", "Компьютеры", "Умные часы", "Наушники",
                 "Колонки", "Приставки", "Dyson", "Камеры", "Проекторы", "Микрофоны",
                 "Яндекс Станции", "Умные очки", "Умные кольца", "Фитнес-браслеты",
                 "Кнопочные телефоны", "Аксессуары", "Прочее"]
SECTION_EMOJI = {"Смартфоны":"📱","Планшеты":"📲","Компьютеры":"💻","Умные часы":"⌚",
                 "Наушники":"🎧","Колонки":"🔊","Приставки":"🎮","Dyson":"🌀","Камеры":"📷",
                 "Проекторы":"📽","Микрофоны":"🎤","Яндекс Станции":"🔊","Умные очки":"🕶",
                 "Умные кольца":"💍","Фитнес-браслеты":"⌚","Кнопочные телефоны":"📞",
                 "Аксессуары":"🔌","Прочее":"📦"}


def is_admin(msg) -> bool:
    return ADMIN_ID and msg.from_user and msg.from_user.id == ADMIN_ID


def nid(payload):
    _nid["n"] += 1
    k = str(_nid["n"])
    NODE[k] = payload
    return k


def price_line(r):
    sell = config.apply_markup(r["category"], r["buy"])
    reg = config.region_label(r.get("region", "") + " " + r["title"])
    price = f"{sell:,}".replace(",", " ")
    reg_part = f"  {reg}" if reg else ""
    return f"• {r['title']} — <b>{price} ₽</b>{reg_part}"


# ===================== АДМИН: сбор каталога =====================
@dp.message(Command("start"))
async def cmd_start(msg: Message):
    if is_admin(msg):
        await msg.answer(
            "🛠 <b>Панель KTV Store</b>\n\n"
            "Пришли прайсы (можно оба, в любом порядке):\n"
            "• PDF THLS — документом\n"
            "• Apple-опт — текстом\n\n"
            "Команды:\n"
            "/status — что в корзине\n"
            "/build — собрать каталог из корзины\n"
            "/clear — очистить корзину\n"
            "/catalog — открыть каталог (как видит клиент)",
            parse_mode="HTML")
    else:
        await show_catalog_root(msg)


@dp.message(Command("status"))
async def cmd_status(msg: Message):
    if not is_admin(msg):
        return
    st = builder.status()
    if not st:
        return await msg.answer("Корзина пуста. Пришли прайс PDF или текстом.")
    lines = "\n".join(f"• {s}: {n} товаров" for s, n in st.items())
    await msg.answer(f"🧺 В корзине:\n{lines}\n\n/build — собрать каталог")


@dp.message(Command("clear"))
async def cmd_clear(msg: Message):
    if not is_admin(msg):
        return
    builder.clear()
    catalog_store.save_state(builder)
    await msg.answer("Корзина очищена.")


@dp.message(Command("build"))
async def cmd_build(msg: Message):
    if not is_admin(msg):
        return
    if not builder.status():
        return await msg.answer("Корзина пуста — сначала пришли прайсы.")
    global TREE
    TREE, total = builder.build()
    NODE.clear(); _nid["n"] = 0
    secs = [s for s in SECTION_ORDER if s in TREE]
    await msg.answer(
        f"✅ Каталог собран: <b>{total}</b> товаров, {len(secs)} разделов.\n"
        f"Проверь: /catalog\n\n"
        f"Опубликовать витрину-анонс в канал: /announce",
        parse_mode="HTML")


@dp.message(F.document)
async def on_document(msg: Message):
    if not is_admin(msg):
        return
    doc = msg.document
    if not doc.file_name.lower().endswith(".pdf"):
        return await msg.answer("Пришли PDF (THLS) или текст (Apple-опт).")
    tmp = os.path.join(tempfile.gettempdir(), doc.file_name)
    await bot.download(doc, destination=tmp)
    try:
        rows = parsers.REGISTRY["THLS"](tmp)
    except Exception as e:
        return await msg.answer(f"Не разобрал PDF: {e}")
    builder.add("THLS", rows)
    catalog_store.save_state(builder)
    await msg.answer(f"✅ Принял THLS: {len(rows)} товаров в корзину.\n"
                     f"Пришли ещё прайс или /build.")


@dp.message(F.text & ~F.text.startswith("/"))
async def on_text(msg: Message):
    if not is_admin(msg) or len(msg.text) < 40:
        return
    rows = parsers.REGISTRY["Apple-опт"](msg.text)
    if not rows:
        return await msg.answer("Не распознал текстовый прайс.")
    builder.add("Apple-опт", rows)
    catalog_store.save_state(builder)
    await msg.answer(f"✅ Принял Apple-опт: {len(rows)} товаров в корзину.\n"
                     f"Пришли ещё или /build.")


# ===================== АНОНС В КАНАЛ =====================
@dp.message(Command("announce"))
async def cmd_announce(msg: Message):
    if not is_admin(msg):
        return
    if not TREE:
        return await msg.answer("Сначала собери каталог: /build")
    me = await bot.get_me()
    text = ("🆕 <b>KTV Store — каталог обновлён!</b>\n\n"
            "Смартфоны, планшеты, ноутбуки, часы, наушники, Dyson, приставки и аксессуары "
            "— всё с ценами в нашем боте-каталоге. Листайте по категориям и выбирайте 👇")
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🛒 Открыть каталог", url=f"https://t.me/{me.username}?start=catalog")
    ]])
    try:
        await bot.send_message(CHANNEL_ID, text, parse_mode="HTML", reply_markup=kb)
        await msg.answer("Анонс опубликован в канал ✅")
    except Exception as e:
        await msg.answer(f"Ошибка публикации анонса: {e}")


# ===================== КЛИЕНТ: навигация по каталогу =====================
@dp.message(Command("catalog"))
async def cmd_catalog(msg: Message):
    await show_catalog_root(msg)


async def show_catalog_root(target):
    if not TREE:
        txt = "Каталог обновляется, загляните чуть позже 🙌"
        if isinstance(target, Message):
            return await target.answer(txt)
        return await target.message.edit_text(txt)
    kb = []
    row = []
    for sec in SECTION_ORDER:
        if sec not in TREE:
            continue
        emoji = SECTION_EMOJI.get(sec, "•")
        row.append(InlineKeyboardButton(text=f"{emoji} {sec}",
                                        callback_data=f"n:{nid(('sec', sec))}"))
        if len(row) == 2:
            kb.append(row); row = []
    if row:
        kb.append(row)
    markup = InlineKeyboardMarkup(inline_keyboard=kb)
    txt = "🛒 <b>Каталог KTV Store</b>\nВыберите категорию:"
    if isinstance(target, Message):
        await target.answer(txt, reply_markup=markup, parse_mode="HTML")
    else:
        await target.message.edit_text(txt, reply_markup=markup, parse_mode="HTML")


@dp.callback_query(F.data == "root")
async def cb_root(cb: CallbackQuery):
    await show_catalog_root(cb)
    await cb.answer()


@dp.callback_query(F.data.startswith("n:"))
async def cb_node(cb: CallbackQuery):
    key = cb.data[2:]
    node = NODE.get(key)
    if not node:
        return await cb.answer("Раздел устарел, откройте /catalog", show_alert=True)
    kind = node[0]

    if kind == "sec":
        _, sec = node
        brands = TREE.get(sec, {})
        # если бренд один и без серий -> сразу список
        real_brands = [b for b in brands if b is not None]
        if len(real_brands) == 0 or (len(real_brands) == 1 and list(brands.get(real_brands[0], {}).keys()) == [None]):
            return await show_items(cb, sec, real_brands[0] if real_brands else None, None,
                                    [r for br in brands.values() for s in br.values() for r in s])
        kb = []; row = []
        for br in brands:
            label = br if br else "Прочее"
            row.append(InlineKeyboardButton(text=label, callback_data=f"n:{nid(('brand', sec, br))}"))
            if len(row) == 2: kb.append(row); row = []
        if row: kb.append(row)
        kb.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="root")])
        await cb.message.edit_text(f"{SECTION_EMOJI.get(sec,'')} <b>{sec}</b>\nВыберите бренд:",
                                   reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")

    elif kind == "brand":
        _, sec, br = node
        series = TREE[sec][br]
        if list(series.keys()) == [None]:
            return await show_items(cb, sec, br, None, series[None])
        kb = []; row = []
        for ser in series:
            label = ser if ser else "Все"
            row.append(InlineKeyboardButton(text=label, callback_data=f"n:{nid(('series', sec, br, ser))}"))
            if len(row) == 2: kb.append(row); row = []
        if row: kb.append(row)
        kb.append([InlineKeyboardButton(text="⬅️ Назад", callback_data=f"n:{nid(('sec', sec))}")])
        await cb.message.edit_text(f"<b>{br}</b>\nВыберите серию:",
                                   reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")

    elif kind == "series":
        _, sec, br, ser = node
        await show_items(cb, sec, br, ser, TREE[sec][br][ser])
    await cb.answer()


async def show_items(cb, sec, br, ser, items):
    items = sorted(items, key=lambda r: config.apply_markup(r["category"], r["buy"]))
    title = " / ".join(x for x in [sec, br, ser] if x)
    chunks, cur, ln = [], [], 0
    header = f"{SECTION_EMOJI.get(sec,'')} <b>{title}</b>\n\n"
    for r in items:
        line = price_line(r) + "\n"
        if ln + len(line) > 3500:
            chunks.append("".join(cur)); cur, ln = [], 0
        cur.append(line); ln += len(line)
    chunks.append("".join(cur))
    back = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="⬅️ В каталог", callback_data="root")]])
    await cb.message.edit_text(header + chunks[0] + "\n💬 Заказ — @Timofey058",
                               reply_markup=back, parse_mode="HTML")
    for extra in chunks[1:]:
        await cb.message.answer(extra + "\n💬 Заказ — @Timofey058", parse_mode="HTML")


async def main():
    if not BOT_TOKEN or not CHANNEL_ID:
        raise SystemExit("Заполни .env (BOT_TOKEN, CHANNEL_ID, ADMIN_ID).")
    # восстановить каталог с диска после перезапуска
    global TREE
    if catalog_store.load_state(builder) and builder.status():
        try:
            TREE, total = builder.build()
            logging.info(f"Каталог восстановлен с диска: {total} товаров")
        except Exception as e:
            logging.warning(f"Не удалось восстановить каталог: {e}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
