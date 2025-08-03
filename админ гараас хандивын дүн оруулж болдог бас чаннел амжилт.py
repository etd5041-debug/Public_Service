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
TOKEN = "7995239943:AAGAsLCL5XxbyCvAJntohJPr5f-ZbNYHwlE"
ADMIN_ID = 5051761049

CHANNEL_DONATION = "@Handiv_jagsaalt"
CHANNEL_WORKER = "@ajiltan_heregtei"
CHANNEL_COMPLETED = "@Hiigdsen_ajiluud"

DATA_FILE = "issues_db.json"

class IssueForm(StatesGroup):
    waiting_for_text = State()
    waiting_for_photo = State()
    waiting_for_donation_goal = State()       # Админд зориулсан: хандивын зорилго оруулах
    waiting_for_qr_photo = State()             # Админд зориулсан: QR зураг оруулах
    waiting_for_payment_info = State()         # Админд зориулсан: Төлбөрийн мэдээлэл оруулах

# --- JSON файл унших/хадгалах ---
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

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

    buttons = [
        [KeyboardButton(text="Асуудал нэмэх")],
        [KeyboardButton(text="Хандив хүлээж буй асуудлууд")],
        [KeyboardButton(text="Ажилтан хүлээж буй асуудлууд")],
        [KeyboardButton(text="Шийдэгдсэн асуудлууд")]
    ]

    keyboard = ReplyKeyboardMarkup(
        keyboard=buttons,
        resize_keyboard=True
    )

    await message.answer(text, reply_markup=keyboard)




# --- Асуудал нэмэх үе ---
async def ask_issue_text(message: types.Message, state: FSMContext):
    await state.set_state(IssueForm.waiting_for_text)
    await message.answer("📝 Та шийдвэрлэхийг хүсэж буй асуудлаа дэлгэрэнгүй бичнэ үү:")

async def receive_issue_text(message: types.Message, state: FSMContext):
    await state.update_data(issue_text=message.text)
    await state.set_state(IssueForm.waiting_for_photo)
    await message.answer("📷 Одоо тухайн асуудлын зураг илгээнэ үү:")

async def receive_issue_photo(message: types.Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    issue_text = data.get("issue_text")
    photo_id = message.photo[-1].file_id

    db = load_data()
    issue_id = get_next_id(db)

    db[issue_id] = {
        "text": issue_text,
        "photo_id": photo_id,
        "status": "pending",  # баталгаажуулагдаагүй
        "donation_goal": 0,
        "donation_current": 0,
        "worker_paid": 0,
        "creator": {
            "user_id": message.from_user.id,
            "username": message.from_user.username,
            "full_name": message.from_user.full_name,
        },
        "channel_message_id": None,  # Channel-д нийтлэгдсэн message_id-г хадгалах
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

    await message.answer(f"✅ Таны асуудлыг хүлээн авлаа. Админ баталгаажуулах хүртэл түр хүлээнэ үү.\nАсуудлын ID: #{issue_id}")
    await state.clear()

async def not_photo_warning(message: types.Message):
    await message.answer("❗ Зураг илгээнэ үү.")

# --- Админ баталгаажуулах callback ---

async def approve_callback(callback: types.CallbackQuery, bot: Bot, state: FSMContext):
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

        # Хандив авах бол эхлээд хандивын зорилгоо асуух FSM рүү орох
        if target_status == "donation":
            await callback.message.answer(f"📝 Асуудлын ID #{issue_id}-ийн хандивын зорилго (төгрөгөөр) оруулна уу:")
            await state.update_data(approve_issue_id=issue_id, approve_status=target_status)
            await state.set_state(IssueForm.waiting_for_donation_goal)
            await callback.answer()
            return
        elif target_status == "worker":
            # Шууд ажилтан авах статус өгөхийг хориглоно, эхлээд хандив бүрдүүлэх шаардлагатай
            await callback.answer("❗ 'Ажилтан авах' статусыг шууд тохируулж болохгүй, эхлээд хандив бүрдүүлнэ үү.")
            return

    elif action == "reject":
        if issue_id in db:
            del db[issue_id]
            save_data(db)
            await callback.message.answer(f"❌ Асуудал ID #{issue_id} устгагдлаа.")
            await callback.answer()
        else:
            await callback.answer("❌ Асуудал олдсонгүй.")

# --- Админ хандивын зорилго оруулах хэсэг ---

async def admin_set_donation_goal(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("❗ Зөвхөн тоон дүн оруулна уу.")
        return

    donation_goal = int(message.text)
    data = await state.get_data()
    issue_id = data.get("approve_issue_id")

    db = load_data()
    if issue_id not in db:
        await message.answer("❌ Асуудал олдсонгүй.")
        await state.clear()
        return

    db[issue_id]["donation_goal"] = donation_goal
    save_data(db)

    await message.answer(f"🎯 Хандивын зорилго {donation_goal}₮ гэж бүртгэгдлээ.\n📷 QR зураг илгээж upload хийнэ үү (зураг илгээх эсвэл 'алга' гэж бичнэ):")
    await state.update_data()
    await state.set_state(IssueForm.waiting_for_qr_photo)

# --- Админ QR зураг авах ---

async def admin_receive_qr_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    issue_id = data.get("approve_issue_id")

    db = load_data()
    if issue_id not in db:
        await message.answer("❌ Асуудал олдсонгүй.")
        await state.clear()
        return

    if message.photo:
        qr_photo_id = message.photo[-1].file_id
    elif message.text.lower() == "алга":
        qr_photo_id = None
    else:
        await message.answer("❗ Зураг эсвэл 'алга' гэж бичнэ үү.")
        return

    db[issue_id]["qr_photo_id"] = qr_photo_id
    save_data(db)

    await message.answer("💳 Төлбөрийн мэдээлэл (банкны данс эсвэл бусад мэдээлэл) бичнэ үү:")
    await state.set_state(IssueForm.waiting_for_payment_info)

# --- Админ төлбөрийн мэдээлэл авах ---

async def admin_receive_payment_info(message: types.Message, state: FSMContext, bot: Bot):
    payment_info = message.text
    data = await state.get_data()
    issue_id = data.get("approve_issue_id")

    db = load_data()
    if issue_id not in db:
        await message.answer("❌ Асуудал олдсонгүй.")
        await state.clear()
        return

    # Админ баталгаажуулж, статусыг donation болгоно
    db[issue_id]["payment_info"] = payment_info
    db[issue_id]["status"] = "donation"
    save_data(db)

    # Channel-д нийтлэх text
    caption = (
        f"📢 <b>Хандив хүлээж буй асуудал</b>\n\n"
        f"📌 ID: #{issue_id}\n"
        f"📝 {db[issue_id]['text']}\n"
        f"🎯 Зорилтот хандив: {db[issue_id]['donation_goal']}₮\n"
        f"💵 Одоогийн хандив: {db[issue_id]['donation_current']}₮\n\n"
        f"👉 Хандив өгөх: Доорх товч дээр дарна уу."
    )

    # InlineButton - Хандив өгөх
    inline_btn = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Хандив өгөх", callback_data=f"donate|{issue_id}")]
    ])

    # Channel-д зурагтай нийтлэл хийх, message_id-г хадгалах
    if "qr_photo_id" in db[issue_id] and db[issue_id]["qr_photo_id"]:
        sent_msg = await bot.send_photo(
            chat_id=CHANNEL_DONATION,
            photo=db[issue_id]["photo_id"],
            caption=caption,
            parse_mode="HTML",
            reply_markup=inline_btn
        )
        # QR зураг тусдаа нийтлэх
        await bot.send_photo(
            chat_id=CHANNEL_DONATION,
            photo=db[issue_id]["qr_photo_id"],
            caption="📷 Хандивын QR код"
        )
    else:
        sent_msg = await bot.send_photo(
            chat_id=CHANNEL_DONATION,
            photo=db[issue_id]["photo_id"],
            caption=caption,
            parse_mode="HTML",
            reply_markup=inline_btn
        )

    db[issue_id]["channel_message_id"] = sent_msg.message_id
    save_data(db)

    await message.answer("✅ Асуудлыг баталж, channel-д нийтлэлээ.")
    await state.clear()

# --- Хандив өгөх товчны callback ---

async def donate_button_callback(callback: types.CallbackQuery, bot: Bot):
    data = callback.data.split("|")
    if len(data) != 2:
        await callback.answer("❌ Алдаатай өгөгдөл.")
        return
    issue_id = data[1]
    db = load_data()

    if issue_id not in db:
        await callback.answer("❌ Асуудал олдсонгүй.")
        return

    issue = db[issue_id]

    text = (
        f"📝 <b>{issue['text']}</b>\n"
        f"🎯 Зорилтот хандив: {issue['donation_goal']}₮\n"
        f"💵 Одоогийн хандив: {issue['donation_current']}₮\n\n"
        f"Төлбөрийн мэдээлэл:\n{issue.get('payment_info', 'Мэдээлэл байхгүй')}\n\n"
        f"Хандив хийхдээ доорх дансанд шилжүүлж, хандивынхаа дүнг админд мэдэгдэнэ үү."
    )

    await callback.message.answer(text, parse_mode="HTML")

    # QR зураг байвал илгээх
    if "qr_photo_id" in issue and issue["qr_photo_id"]:
        await callback.message.answer_photo(issue["qr_photo_id"])

    await callback.answer()

# --- Админ гараар хандив нэмэх команд ---

async def cmd_donate(message: types.Message, bot: Bot):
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

    db[issue_id]["donation_current"] += amount

    # Хандивын зорилго тодорхойлогдоогүй бол таарах утгатайгаар оруулна
    if db[issue_id]["donation_goal"] == 0:
        db[issue_id]["donation_goal"] = max(db[issue_id]["donation_goal"], amount)

    # Хандив бүрдсэн бол статусыг worker болгоно
    if db[issue_id]["donation_current"] >= db[issue_id]["donation_goal"]:
        db[issue_id]["status"] = "worker"
        await message.answer(f"🎉 Асуудлын #{issue_id} хандив бүрдлээ, одоо ажилтан хайж эхэлнэ.")

        # Worker channel-д нийтлэх
        caption_worker = (
            f"👷 Ажилтан хэрэгтэй асуудал\n\n"
            f"📌 ID: #{issue_id}\n"
            f"📝 {db[issue_id]['text']}\n"
            f"💵 Ажилтанд өгөх урамшуулал: {db[issue_id].get('worker_paid', 0)}₮"
        )
        await bot.send_photo(CHANNEL_WORKER, photo=db[issue_id]["photo_id"], caption=caption_worker)

    else:
        await message.answer(f"💰 Хандив нэмэгдлээ. Одоогоор: {db[issue_id]['donation_current']}₮ / {db[issue_id]['donation_goal']}₮")

    # Channel-д нийтлэлийг шинэчлэх
    try:
        msg_id = db[issue_id].get("channel_message_id")
        if msg_id:
            caption = (
                f"📢 <b>Хандив хүлээж буй асуудал</b>\n\n"
                f"📌 ID: #{issue_id}\n"
                f"📝 {db[issue_id]['text']}\n"
                f"🎯 Зорилтот хандив: {db[issue_id]['donation_goal']}₮\n"
                f"💵 Одоогийн хандив: {db[issue_id]['donation_current']}₮\n\n"
                f"👉 Хандив өгөх: Доорх товч дээр дарна уу."
            )
            inline_btn = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💰 Хандив өгөх", callback_data=f"donate|{issue_id}")]
            ])
            await bot.edit_message_caption(
                chat_id=CHANNEL_DONATION,
                message_id=msg_id,
                caption=caption,
                parse_mode="HTML",
                reply_markup=inline_btn
            )
    except Exception as e:
        print(f"Channel post update алдаа: {e}")

    save_data(db)

# --- Ажилтан авсан гэж тэмдэглэх команд ---

async def cmd_complete(message: types.Message, bot: Bot):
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

    db[issue_id]["status"] = "completed"
    save_data(db)

    caption = (
        f"✅ <b>Шийдэгдсэн асуудал</b>\n\n"
        f"📌 ID: #{issue_id}\n"
        f"📝 {db[issue_id]['text']}"
    )
    await bot.send_photo(CHANNEL_COMPLETED, photo=db[issue_id]["photo_id"], caption=caption, parse_mode="HTML")
    await message.answer(f"✅ Асуудал #{issue_id} шийдэгдсэн статуст шилжлээ.")

# --- Start цэснээс channel руу шилжүүлэх ---

async def show_channel_link(message: types.Message):
    text_map = {
        "Хандив хүлээж буй асуудлууд": CHANNEL_DONATION,
        "Ажилтан хүлээж буй асуудлууд": CHANNEL_WORKER,
        "Шийдэгдсэн асуудлууд": CHANNEL_COMPLETED
    }
    target = text_map.get(message.text)
    if target:
        await message.answer(f"⬇️ Энд орно уу:\n{target}")

# --- Main ---

async def main():
    bot = Bot(token=TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.register(cmd_start, F.text == "/start")
    dp.message.register(ask_issue_text, StateFilter(None), F.text == "Асуудал нэмэх")
    dp.message.register(receive_issue_text, StateFilter(IssueForm.waiting_for_text), F.text)
    dp.message.register(receive_issue_photo, StateFilter(IssueForm.waiting_for_photo), F.photo)
    dp.message.register(not_photo_warning, StateFilter(IssueForm.waiting_for_photo))
    dp.message.register(show_channel_link, F.text.in_({"Хандив хүлээж буй асуудлууд", "Ажилтан хүлээж буй асуудлууд", "Шийдэгдсэн асуудлууд"}))

    dp.callback_query.register(approve_callback, F.data.startswith("approve") | F.data.startswith("reject"))
    dp.callback_query.register(donate_button_callback, F.data.startswith("donate|"))

    dp.message.register(admin_set_donation_goal, StateFilter(IssueForm.waiting_for_donation_goal))
    dp.message.register(admin_receive_qr_photo, StateFilter(IssueForm.waiting_for_qr_photo))
    dp.message.register(admin_receive_payment_info, StateFilter(IssueForm.waiting_for_payment_info))

    dp.message.register(cmd_donate, F.text.startswith("/donate"))
    dp.message.register(cmd_complete, F.text.startswith("/complete"))

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
