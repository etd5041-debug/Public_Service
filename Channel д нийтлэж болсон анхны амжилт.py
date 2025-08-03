import asyncio
import json
from typing import Optional

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# --- Токен, админ, channel ---
TOKEN = "ТАНЫ_БОТНЫ_ТОКЕН"
ADMIN_ID = 5051761049

CHANNEL_DONATION = "@Handiv_jagsaalt"
CHANNEL_WORKER = "@ajiltan_heregtei"
CHANNEL_COMPLETED = "@Hiigdsen_ajiluud"

# --- Файлд хадгалах JSON нэр ---
DATA_FILE = "issues_db.json"

# --- FSM статусууд ---
class IssueForm(StatesGroup):
    waiting_for_text = State()
    waiting_for_photo = State()

# --- Туслах функцүүд: JSON унших/бичих ---
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# --- ID үүсгэх ---
def get_next_id(data: dict) -> str:
    if not data:
        return "001"
    else:
        max_id = max(int(k) for k in data.keys())
        return f"{max_id + 1:03d}"

# --- START команд ---
async def cmd_start(message: types.Message):
    text = (
        "👋 Сайн байна уу!\n\n"
        "🤖 Та 'Нийгмийн Хамтын Бот'-д тавтай морил.\n\n"
        "💡 Үндсэн санаа: Бид заавал төр засгаас асуудал шийдэхийг хүлээх биш,\n"
        "өөрсдийн болон нийгмийн тулгамдсан асуудлаа энд нийтэлж,\n"
        "🤝 Ижил асуудалтай хүмүүс хандив өргөж,\n"
        "🎓 Оюутан, сурагчид сайн дураараа очиж шийдээд\n"
        "💵 Багахан урамшуулал авах боломжийг бүрдүүлнэ.\n\n"
        "⬇️ Доорх үйлдлүүдээс сонгоно уу:"
    )

    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    buttons = [
        [KeyboardButton(text="Асуудал нэмэх")],
        [KeyboardButton(text="Хандив хүлээж буй асуудлууд")],
        [KeyboardButton(text="Ажилтан хүлээж буй асуудлууд")],
        [KeyboardButton(text="Шийдэгдсэн асуудлууд")]
    ]
    keyboard.keyboard = buttons
    await message.answer(text, reply_markup=keyboard)

# --- "Асуудал нэмэх" эхлэх ---
async def ask_issue_text(message: types.Message, state: FSMContext):
    await state.set_state(IssueForm.waiting_for_text)
    await message.answer("📝 Та шийдвэрлэхийг хүсэж буй асуудлаа дэлгэрэнгүй бичнэ үү:")

# --- Текст авах ---
async def receive_issue_text(message: types.Message, state: FSMContext):
    await state.update_data(issue_text=message.text)
    await state.set_state(IssueForm.waiting_for_photo)
    await message.answer("📷 Одоо тухайн асуудлын зураг илгээнэ үү:")

# --- Зураг авах ---
async def receive_issue_photo(message: types.Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    issue_text = data.get("issue_text")
    photo_id = message.photo[-1].file_id

    # JSON-аас дата унших
    db = load_data()

    # Шинэ ID авах
    issue_id = get_next_id(db)

    # Шинэ асуудал нэмэх
    db[issue_id] = {
        "text": issue_text,
        "photo_id": photo_id,
        "status": "pending",  # pending = админ баталгаажуулаагүй
        "donation_goal": 0,
        "donation_current": 0,
        "worker_paid": 0,
        "creator": {
            "user_id": message.from_user.id,
            "username": message.from_user.username,
            "full_name": message.from_user.full_name,
        }
    }
    save_data(db)

    # Админд илгээх Inline товчтой
    approve_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Баталгаажуулах (Хандив авах)", callback_data=f"approve|{issue_id}|donation")],
        [InlineKeyboardButton(text="👷 Баталгаажуулах (Ажилтан авах)", callback_data=f"approve|{issue_id}|worker")],
        [InlineKeyboardButton(text="❌ Болих", callback_data=f"reject|{issue_id}")]
    ])

    await bot.send_message(
        ADMIN_ID,
        f"📢 Шинэ асуудал ирлээ (ID: #{issue_id}):\n\n📝 {issue_text}\n\n"
        f"👤 Илгээсэн: {message.from_user.full_name} (@{message.from_user.username})"
    )
    await bot.send_photo(ADMIN_ID, photo=photo_id, reply_markup=approve_keyboard)

    await message.answer(f"✅ Таны асуудлыг хүлээн авлаа. Админ баталгаажуулах хүртэл түр хүлээнэ үү.\n"
                         f"Асуудлын ID: #{issue_id}")
    await state.clear()

# --- Зураг биш юм илгээвэл ---
async def not_photo_warning(message: types.Message):
    await message.answer("❗ Зураг илгээнэ үү.")

# --- Админ баталгаажуулах callback ---
async def approve_callback(callback: types.CallbackQuery, bot: Bot):
    data = callback.data.split("|")
    action = data[0]
    issue_id = data[1]

    db = load_data()
    if issue_id not in db:
        await callback.answer("❌ Асуудал олдсонгүй.")
        return

    if action == "approve":
        target_status = data[2]  # donation, worker
        if db[issue_id]["status"] != "pending":
            await callback.answer("❗ Энэ асуудал аль хэдийн батлагдсан байна.")
            return

        db[issue_id]["status"] = target_status
        if target_status == "donation":
            # Хандивын зорилго эхэндээ 0
            db[issue_id]["donation_goal"] = 0
            db[issue_id]["donation_current"] = 0
            # Постлох channel
            text_post = (
                f"📢 Хандив хүлээж буй асуудал\n\n"
                f"📌 Асуудлын ID: #{issue_id}\n"
                f"📝 {db[issue_id]['text']}\n"
                f"💰 Хандивын зорилго: {db[issue_id]['donation_goal']}₮\n"
                f"💵 Одоогийн хандив: {db[issue_id]['donation_current']}₮"
            )
            await bot.send_photo(CHANNEL_DONATION, photo=db[issue_id]["photo_id"], caption=text_post)
            await callback.message.answer("✅ Хандив хүлээж буй channel руу нийтэллээ.")

        elif target_status == "worker":
            # Ажилтан руу шууд оруулж болохгүй, эхлээд хандив бүрдсэн байх ёстой
            await callback.message.answer("❗ 'Ажилтан авах' статусыг шууд тохируулж болохгүй, эхлээд хандив бүрдүүлнэ үү.")
            return

        save_data(db)
        await callback.answer()

    elif action == "reject":
        # Болих гэдэгт асуудал устгана (эсвэл статус өөрчилнө)
        if issue_id in db:
            del db[issue_id]
            save_data(db)
            await callback.message.answer(f"❌ Асуудал ID #{issue_id} устгагдлаа.")
            await callback.answer()
        else:
            await callback.answer("❌ Асуудал олдсонгүй.")

# --- Хандив нэмэх командаар (админ хэрэглэнэ) ---
async def cmd_donate(message: types.Message):
    # Формат: /donate 001 50000
    args = message.text.split()
    if len(args) != 3:
        await message.reply("Формат буруу! Жишээ: /donate 001 50000")
        return
    issue_id = args[1]
    try:
        amount = int(args[2])
    except ValueError:
        await message.reply("Мөнгөн дүн тоо байх ёстой!")
        return

    db = load_data()
    if issue_id not in db:
        await message.reply("Асуудал олдсонгүй!")
        return

    if db[issue_id]["status"] != "donation":
        await message.reply("Энэ асуудал хандив хүлээж буй статустай биш байна.")
        return

    # Хандив нэмэх
    db[issue_id]["donation_current"] += amount

    # Хандивын зорилгоо хэрхэн оруулах вэ гэдэгт хараахан тохиролцсон код байхгүй, одоогоор 0 хэвээр

    # Хэрвээ хандив бүрдсэн бол статус өөрчлөх
    # Жишээ зорилго 500000 гэж үзвэл:
    donation_goal = db[issue_id].get("donation_goal", 500000)
    if db[issue_id]["donation_goal"] == 0:
        db[issue_id]["donation_goal"] = donation_goal

    if db[issue_id]["donation_current"] >= db[issue_id]["donation_goal"]:
        db[issue_id]["status"] = "worker"
        await message.answer(f"🎉 Асуудлын #{issue_id} хандив бүрдлээ, одоо ажилтан хайж эхэлнэ.")
        # worker channel руу постлох
        text_post = (
            f"👷 Ажилтан хэрэгтэй асуудал\n\n"
            f"📌 Асуудлын ID: #{issue_id}\n"
            f"📝 {db[issue_id]['text']}\n"
            f"💵 Ажилтанд өгөх урамшуулал: {db[issue_id].get('worker_paid', 0)}₮"
        )
        await bot.send_photo(CHANNEL_WORKER, photo=db[issue_id]["photo_id"], caption=text_post)

    else:
        await message.answer(f"💰 Хандив нэмэгдлээ. Одоогоор: {db[issue_id]['donation_current']}₮ / {db[issue_id]['donation_goal']}₮")

    save_data(db)

# --- Ажилтан авсан гэж тэмдэглэх (админ) ---
async def cmd_complete(message: types.Message):
    # Формат: /complete 001
    args = message.text.split()
    if len(args) != 2:
        await message.reply("Формат буруу! Жишээ: /complete 001")
        return
    issue_id = args[1]

    db = load_data()
    if issue_id not in db:
        await message.reply("Асуудал олдсонгүй!")
        return

    if db[issue_id]["status"] != "worker":
        await message.reply("Энэ асуудал ажилтан хайж буй статустай биш байна.")
        return

    # Статусыг completed болгоно
    db[issue_id]["status"] = "completed"
    save_data(db)

    text_post = (
        f"✅ Шийдэгдсэн асуудал\n\n"
        f"📌 Асуудлын ID: #{issue_id}\n"
        f"📝 {db[issue_id]['text']}"
    )
    await bot.send_photo(CHANNEL_COMPLETED, photo=db[issue_id]["photo_id"], caption=text_post)
    await message.answer(f"✅ Асуудал #{issue_id} шийдэгдсэн статуст шилжлээ.")

# --- Main ---
async def main():
    bot = Bot(token=TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Коммандууд
    dp.message.register(cmd_start, F.text == "/start")
    dp.message.register(ask_issue_text, StateFilter(None), F.text == "Асуудал нэмэх")
    dp.message.register(receive_issue_text, StateFilter(IssueForm.waiting_for_text), F.text)
    dp.message.register(receive_issue_photo, StateFilter(IssueForm.waiting_for_photo), F.photo)
    dp.message.register(not_photo_warning, StateFilter(IssueForm.waiting_for_photo))

    dp.callback_query.register(approve_callback)

    dp.message.register(cmd_donate, F.text.startswith("/donate"))
    dp.message.register(cmd_complete, F.text.startswith("/complete"))

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
