"""ربات تلگرام «زبان» — مربی هوشمند انگلیسی (نسخهٔ نمونه‌کار).

درس روزانه، آزمون چهارگزینه‌ای، دفتر لغات و آمار پیشرفت با استریک.
اجرا: python main.py  (متغیرهای BOT_TOKEN و اختیاری PROXY_URL)
"""

from __future__ import annotations

import asyncio
import logging
import os
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

import words as W

BASE = Path(__file__).resolve().parent
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("zaban")


def load_env() -> None:
    path = BASE / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
PROXY = os.getenv("PROXY_URL", "").strip() or None
DB_PATH = Path(os.getenv("DB_PATH", str(BASE / "zaban.db")))

# ---------------------------------------------------------------- database
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.row_factory = sqlite3.Row
db.executescript(
    """
    CREATE TABLE IF NOT EXISTS users(
        uid INTEGER PRIMARY KEY, name TEXT DEFAULT '', level TEXT DEFAULT 'b',
        streak INTEGER DEFAULT 0, last_day TEXT DEFAULT '', lessons INTEGER DEFAULT 0,
        correct INTEGER DEFAULT 0, total INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS vocab(
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER NOT NULL,
        word TEXT NOT NULL, fa TEXT NOT NULL DEFAULT '', created TEXT DEFAULT ''
    );
    """
)
db.commit()


def user_row(uid: int) -> sqlite3.Row:
    row = db.execute("SELECT * FROM users WHERE uid=?", (uid,)).fetchone()
    if row is None:
        db.execute("INSERT INTO users(uid, last_day) VALUES(?, ?)", (uid, date.today().isoformat()))
        db.commit()
        row = db.execute("SELECT * FROM users WHERE uid=?", (uid,)).fetchone()
    return row


def bump_streak(uid: int) -> None:
    row = user_row(uid)
    today = date.today()
    last = row["last_day"] or ""
    if last == today.isoformat():
        if not row["streak"]:
            db.execute("UPDATE users SET streak=1 WHERE uid=?", (uid,))
            db.commit()
        return
    streak = row["streak"] or 0
    if last and last == (today - timedelta(days=1)).isoformat():
        streak += 1
    else:
        streak = 1
    db.execute("UPDATE users SET streak=?, last_day=? WHERE uid=?", (streak, today.isoformat(), uid))
    db.commit()


def add_result(uid: int, correct: int, total: int, lesson: bool) -> None:
    db.execute(
        "UPDATE users SET correct=correct+?, total=total+?, lessons=lessons+? WHERE uid=?",
        (correct, total, 1 if lesson else 0, uid),
    )
    db.commit()


# ---------------------------------------------------------------- keyboards
def kb(rows: list[list[tuple[str, str]]]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for row in rows:
        b.row(*[InlineKeyboardButton(text=t, callback_data=d) for t, d in row])
    return b.as_markup()


def levels_kb() -> InlineKeyboardMarkup:
    return kb([[("🟢 مبتدی", "lvl:b"), ("🟡 متوسط", "lvl:i"), ("🔴 پیشرفته", "lvl:a")]])


def menu_kb() -> InlineKeyboardMarkup:
    return kb(
        [
            [("📘 درس امروز", "lesson")],
            [("🧠 آزمون", "quiz"), ("📒 دفتر لغات", "vocab")],
            [("📈 پیشرفت", "stats"), ("🎚 تغییر سطح", "level")],
        ]
    )


def back_kb() -> InlineKeyboardMarkup:
    return kb([[("🏠 منو", "menu")]])


# ---------------------------------------------------------------- questions
def q_count() -> int:
    return 5


def build_questions(level: str, count: int = 5, seed_word: dict | None = None) -> list[dict]:
    bank = W.pool(level)
    chosen: list[dict] = [seed_word] if seed_word else []
    rest = [x for x in bank if x not in chosen]
    random.shuffle(rest)
    chosen += rest[: max(0, count - len(chosen))]

    items: list[dict] = []
    for i, word in enumerate(chosen):
        others = [x for x in bank if x["en"] != word["en"]]
        kind = i % 3
        if kind == 0:
            options = [word["fa"]] + random.sample([x["fa"] for x in others], 3)
            items.append({"text": f"معنی «{word['en']}» چیست؟", "options": options, "answer": word["fa"]})
        elif kind == 1:
            options = [word["en"]] + random.sample([x["en"] for x in others], 3)
            items.append({"text": f"کدام واژه یعنی «{word['fa']}»؟", "options": options, "answer": word["en"]})
        else:
            blank = word["ex"].replace(word["en"], "____")
            options = [word["en"]] + random.sample([x["en"] for x in others], 3)
            items.append({"text": f"جای خالی: {blank}\n\n«{word['ex_fa']}»", "options": options, "answer": word["en"]})

    for item in items:
        random.shuffle(item["options"])
        item["correct"] = item["options"].index(item["answer"])
    return items


STATE: dict[int, dict] = {}


def state(uid: int) -> dict:
    return STATE.setdefault(uid, {"quiz": None, "await_word": False, "await_fa": ""})


def question_text(q: dict, idx: int, total: int) -> str:
    return f"سؤال {idx + 1} از {total}\n\n{q['text']}"


def question_kb(q: dict) -> InlineKeyboardMarkup:
    rows = [[(opt, f"ans:{i}")] for i, opt in enumerate(q["options"])]
    return kb(rows)


# ---------------------------------------------------------------- handlers
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    uid = message.from_user.id
    user_row(uid)
    bump_streak(uid)
    STATE[uid] = {"quiz": None, "await_word": False, "await_fa": ""}
    await message.answer(
        "سلام! 🌹 من ربات «زبان» هستم؛ مربی انگلیسی نمونه‌کار.\n\n"
        "یکی از این کارها را انتخاب کن:\n"
        "• درس امروز: یک واژه + سه سؤال\n"
        "• آزمون: پنج سؤال چهارگزینه‌ای\n"
        "• دفتر لغات: واژه‌ها را ذخیره و مرور کن\n\n"
        "سطحت را انتخاب کن:",
        reply_markup=levels_kb(),
    )


@dp.message(Command("menu"))
async def menu_cmd(message: Message) -> None:
    await message.answer("منوی اصلی 👇", reply_markup=menu_kb())


@dp.callback_query(F.data.startswith("lvl:"))
async def set_level(call: CallbackQuery) -> None:
    level = call.data.split(":", 1)[1]
    if level not in W.LEVELS:
        await call.answer("سطح نامعتبر", show_alert=True)
        return
    db.execute("UPDATE users SET level=? WHERE uid=?", (level, call.from_user.id))
    db.commit()
    await call.message.edit_text(
        f"سطح روی «{W.LEVELS[level]}» تنظیم شد. ✅\n\nمنوی اصلی 👇", reply_markup=menu_kb()
    )
    await call.answer()


@dp.callback_query(F.data == "menu")
async def menu(call: CallbackQuery) -> None:
    STATE[call.from_user.id]["quiz"] = None
    await call.message.edit_text("منوی اصلی 👇", reply_markup=menu_kb())
    await call.answer()


@dp.callback_query(F.data == "level")
async def choose_level(call: CallbackQuery) -> None:
    await call.message.edit_text("سطحت را انتخاب کن:", reply_markup=levels_kb())
    await call.answer()


@dp.callback_query(F.data == "lesson")
async def lesson(call: CallbackQuery) -> None:
    uid = call.from_user.id
    bump_streak(uid)
    row = user_row(uid)
    level = row["level"] or "b"
    bank = W.pool(level)
    word = bank[row["lessons"] % len(bank)]
    items = build_questions(level, count=3, seed_word=word)
    STATE[uid]["quiz"] = {"items": items, "i": 0, "score": 0, "lesson": True}
    card = (
        f"📘 درس امروز — {W.LEVELS[level]}\n\n"
        f"واژه: {word['en']}  ({word['fa']})\n"
        f"مثال: {word['ex']}\n"
        f"ترجمه: {word['ex_fa']}\n\n"
        f"حالا سه سؤال کوتاه:"
    )
    await call.message.edit_text(card)
    await asyncio.sleep(1)
    q = items[0]
    await call.message.answer(question_text(q, 0, len(items)), reply_markup=question_kb(q))
    await call.answer()


@dp.callback_query(F.data == "quiz")
async def quiz(call: CallbackQuery) -> None:
    uid = call.from_user.id
    bump_streak(uid)
    level = user_row(uid)["level"] or "b"
    items = build_questions(level, count=q_count())
    STATE[uid]["quiz"] = {"items": items, "i": 0, "score": 0, "lesson": False}
    q = items[0]
    await call.message.edit_text("🧠 آزمون شروع شد.")
    await call.message.answer(question_text(q, 0, len(items)), reply_markup=question_kb(q))
    await call.answer()


@dp.callback_query(F.data.startswith("ans:"))
async def answer(call: CallbackQuery) -> None:
    uid = call.from_user.id
    qz = STATE.get(uid, {}).get("quiz")
    if not qz:
        await call.answer("این آزمون تمام شده. از منو یکی را انتخاب کن.", show_alert=True)
        return
    q = qz["items"][qz["i"]]
    pick = int(call.data.split(":", 1)[1])
    ok = pick == q["correct"]
    if ok:
        qz["score"] += 1
    result = "✅ درست!" if ok else f"❌ نادرست. پاسخ درست: {q['answer']}"
    await call.message.edit_text(f"{q['text']}\n\n{result}")
    if qz["i"] + 1 < len(qz["items"]):
        await call.message.answer("ادامه بده 👇", reply_markup=kb([[("سؤال بعدی ➡️", "next")]]))
    else:
        total = len(qz["items"])
        add_result(uid, qz["score"], total, qz["lesson"])
        STATE[uid]["quiz"] = None
        title = "درس امروز" if qz["lesson"] else "آزمون"
        await call.message.answer(
            f"🏁 {title} تمام شد.\n\nنمره: {qz['score']} از {total}\n"
            f"استریک روزانه‌ات: {user_row(uid)['streak']} روز 🔥",
            reply_markup=kb([[("🔁 دوباره", "lesson" if qz["lesson"] else "quiz")], [("🏠 منو", "menu")]]),
        )
    await call.answer()


@dp.callback_query(F.data == "next")
async def next_q(call: CallbackQuery) -> None:
    uid = call.from_user.id
    qz = STATE.get(uid, {}).get("quiz")
    if not qz:
        await call.answer("آزمون فعال نیست.", show_alert=True)
        return
    qz["i"] += 1
    q = qz["items"][qz["i"]]
    await call.message.edit_text(question_text(q, qz["i"], len(qz["items"])), reply_markup=question_kb(q))
    await call.answer()


@dp.callback_query(F.data == "vocab")
async def vocab(call: CallbackQuery) -> None:
    uid = call.from_user.id
    rows = db.execute("SELECT * FROM vocab WHERE uid=? ORDER BY id DESC LIMIT 20", (uid,)).fetchall()
    if not rows:
        text = "دفتر لغات خالی است. واژه‌ای که می‌خواهی ذخیره کنی را بفرست."
    else:
        text = "📒 دفتر لغات:\n\n" + "\n".join(
            f"• {r['word']} — {r['fa'] or 'بدون معنی'}" for r in rows
        )
    kb_rows = [[("➕ افزودن واژه", "addword")]]
    if rows:
        kb_rows.append([("🗑 پاک کردن همه", "clear_vocab")])
    kb_rows.append([("🏠 منو", "menu")])
    await call.message.edit_text(text, reply_markup=kb(kb_rows))
    await call.answer()


@dp.callback_query(F.data == "addword")
async def add_word(call: CallbackQuery) -> None:
    STATE[call.from_user.id]["await_word"] = True
    await call.message.edit_text(
        "واژهٔ انگلیسی را بنویس (مثلاً: market). اگر در بانک باشد معنی‌اش خودکار ثبت می‌شود.",
        reply_markup=back_kb(),
    )
    await call.answer()


@dp.callback_query(F.data == "clear_vocab")
async def clear_vocab(call: CallbackQuery) -> None:
    db.execute("DELETE FROM vocab WHERE uid=?", (call.from_user.id,))
    db.commit()
    await call.message.edit_text("دفتر لغات پاک شد.", reply_markup=back_kb())
    await call.answer()


@dp.callback_query(F.data == "stats")
async def stats(call: CallbackQuery) -> None:
    row = user_row(call.from_user.id)
    total = row["total"] or 0
    acc = round(row["correct"] * 100 / total) if total else 0
    vocab_count = db.execute("SELECT COUNT(*) c FROM vocab WHERE uid=?", (call.from_user.id,)).fetchone()["c"]
    text = (
        "📈 پیشرفت تو\n\n"
        f"سطح: {W.LEVELS.get(row['level'], 'مبتدی')}\n"
        f"درس‌های انجام‌شده: {row['lessons']}\n"
        f"پاسخ درست: {row['correct']} از {total} ({acc}٪)\n"
        f"واژه‌های ذخیره‌شده: {vocab_count}\n"
        f"استریک: {row['streak']} روز 🔥"
    )
    await call.message.edit_text(text, reply_markup=back_kb())
    await call.answer()


@dp.message(F.text)
async def text(message: Message) -> None:
    uid = message.from_user.id
    st = state(uid)
    if st.get("await_fa"):
        word = st["await_fa"]
        db.execute(
            "INSERT INTO vocab(uid, word, fa, created) VALUES(?,?,?,?)",
            (uid, word, message.text.strip(), date.today().isoformat()),
        )
        db.commit()
        st["await_fa"] = ""
        await message.answer(f"ثبت شد: {word} — {message.text.strip()}", reply_markup=menu_kb())
        return
    if st.get("await_word"):
        st["await_word"] = False
        word = message.text.strip().lower()
        found = W.find(word)
        if found:
            db.execute(
                "INSERT INTO vocab(uid, word, fa, created) VALUES(?,?,?,?)",
                (uid, found["en"], found["fa"], date.today().isoformat()),
            )
            db.commit()
            await message.answer(f"به دفتر لغات اضافه شد: {found['en']} — {found['fa']}", reply_markup=menu_kb())
        else:
            st["await_fa"] = word
            await message.answer("این واژه در بانک نبود. معنی فارسی‌اش را بنویس:")
        return
    await message.answer(
        "برای شروع /start را بزن یا از منو انتخاب کن.", reply_markup=menu_kb()
    )


async def main() -> None:
    if not TOKEN:
        raise SystemExit("BOT_TOKEN تنظیم نشده است. در فایل .env بگذار.")
    session = AiohttpSession(proxy=PROXY) if PROXY else None
    bot = Bot(TOKEN, session=session) if session else Bot(TOKEN)
    me = await bot.get_me()
    log.info("ربات @%s با موفقیت راه‌اندازی شد.", me.username)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
