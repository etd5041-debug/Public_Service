import os
import asyncio
import json

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
from aiogram.filters import Command

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

CHANNEL_DONATION = "@Handiv_jagsaalt"
CHANNEL_WORKER = "@ajiltan_heregtei"
CHANNEL_COMPLETED = "@Hiigdsen_ajiluud"

DATA_FILE = "issues_db.json"

PRESET_QR_FILE_ID = "AgACAgUAAxkBAAID-GiMv8acJ6Duvx588XAAAY1sgt9QGwACb9IxGyXoYVTEivAsuRu24AEAAwIAA3gAAzYE"
PRESET_PAYMENT_INFO = (
    "Хаан банк: <code>200005005019894467</code>\n"
    "ХХБ: <code>800004000428006363</code>"
)


class IssueForm(StatesGroup):
    waiting_for_text = State()
    waiting_for_photo = State()
    waiting_for_donation_goal = State()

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
    numeric_ids = [int(k) for k in data.keys() if k.isdigit()]
    if not numeric_ids:
        return "001"
    else:
        max_id = max(numeric_ids)
        return f"{max_id + 1:03d}"

# /start command handler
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
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Асуудал нэмэх", callback_data="add_issue")],
        [InlineKeyboardButton(text="💰 Хандив хүлээж буй асуудлууд", url=f"https://t.me/{CHANNEL_DONATION[1:]}")],
        [InlineKeyboardButton(text="🙋 Ажилтан хүлээж буй асуудлууд", url=f"https://t.me/{CHANNEL_WORKER[1:]}")],
        [InlineKeyboardButton(text="✅ Шийдэгдсэн асуудлууд", url=f"https://t.me/{CHANNEL_COMPLETED[1:]}")],
    ])

    await message.answer(text, reply_markup=keyboard)
    # Шууд reply keyboard арилгах
    await message.answer(" ", reply_markup=ReplyKeyboardRemove())

# Callback when user clicks "➕ Асуудал нэмэх"
async def add_issue_callback(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📝 Та шийдвэрлэхийг хүсэж буй асуудлаа дэлгэрэнгүй, тодорхой бичнэ үү.\n\n"
        "❗ Байршил, тоо хэмжээ, хийх ажлыг тодорхой бичих тусам таны асуудал илүү хурдан шийдэгдэх боломжтой.\n\n"
        "Жишээ нь:  10 хороололд 100 ширхэг тамхины иш түүх"
    )
    await state.set_state(IssueForm.waiting_for_text)
    await callback.answer()

# Receive issue text
async def receive_issue_text(message: types.Message, state: FSMContext):
    await state.update_data(issue_text=message.text)
    await state.set_state(IssueForm.waiting_for_photo)
    await message.answer("📷 Одоо тухайн асуудлын зураг илгээнэ үү:")

# Receive issue photo
async def receive_issue_photo(message: types.Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    issue_text = data.get("issue_text")
    photo_id = message.photo[-1].file_id

    db = load_data()
    temp_id = f"temp_{int(message.date.timestamp())}"

    db[temp_id] = {
        "text": issue_text,
        "photo_id": photo_id,
        "status": "pending",
        "donation_goal": 0,
        "donation_current": 0,
        "worker_paid": 0,
        "creator": {
            "user_id": message.from_user.id,
            "username": message.from_user.username,
            "full_name": message.from_user.full_name,
        },
        "channel_message_id": None,
    }
    save_data(db)

    approve_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Баталгаажуулах (Хандив авах)", callback_data=f"approve|{temp_id}")],
        [InlineKeyboardButton(text="❌ Болих", callback_data=f"reject|{temp_id}")]
    ])

    await bot.send_message(
        ADMIN_ID,
        f"📢 Шинэ асуудал ирлээ (ID: #{temp_id}):\n\n📝 {issue_text}\n\n"
        f"👤 Илгээсэн: {message.from_user.full_name} (@{message.from_user.username})"
    )
    await bot.send_photo(ADMIN_ID, photo=photo_id, reply_markup=approve_keyboard)

    await message.answer(
    "✅ Таны асуудлыг амжилттай хүлээн авлаа.\n"
    "Админ зөвшөөрсний дараа хандив хүлээж буй жагсаалтад орно.\n"
    "🔗 Хандивын жагсаалтыг дараах холбоосоор хянаарай:\n"
    "➡️ @Handiv_jagsaalt"
)
    await state.clear()


async def not_photo_warning(message: types.Message):
    await message.answer("❗ Зураг илгээнэ үү.")

# Approve or reject callback (admin)
async def approve_callback(callback: types.CallbackQuery, bot: Bot, state: FSMContext):
    data = callback.data.split("|")
    action = data[0]
    issue_id = data[1]

    db = load_data()

    if issue_id not in db:
        await callback.answer("❌ Асуудал олдсонгүй.")
        return

    if action == "approve":
        temp_id = issue_id
        if temp_id not in db:
            await callback.answer("❌ Түр ID олдсонгүй.")
            return
        new_id = get_next_id(db)
        db[new_id] = db.pop(temp_id)
        await state.update_data(approve_issue_id=new_id)
        save_data(db)

        await callback.message.answer(
            f"📝 Асуудал #{new_id}-ийн хандивын зорилго (төгрөгөөр) оруулна уу:"
        )
        await state.set_state(IssueForm.waiting_for_donation_goal)
        await callback.answer()

    elif action == "reject":
        if issue_id in db:
            del db[issue_id]
            save_data(db)
            await callback.message.answer(f"❌ Асуудал ID #{issue_id} устгагдлаа.")
            await callback.answer()
        else:
            await callback.answer("❌ Асуудал олдсонгүй.")

# Admin sets donation goal
async def admin_set_donation_goal(message: types.Message, state: FSMContext, bot: Bot):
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
    db[issue_id]["qr_photo_id"] = PRESET_QR_FILE_ID
    db[issue_id]["payment_info"] = PRESET_PAYMENT_INFO
    db[issue_id]["status"] = "donation"
    save_data(db)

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

# Donate button callback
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
    "Хандивыг дээрх дансанд эсвэл QR кодыг уншуулан шилжүүлнэ үү.\n"
    "🙏 Бид 500₮, 1000₮ болон таны хүссэн бусад дүнгээр хандив хүлээн авна.\n"
    "📌 Гүйлгээний утга дээр асуудлын дугаарыг заавал бичнэ үү."
    )
    sent_message = await callback.message.answer(text, parse_mode="HTML")
    qr_photo_id = issue.get("qr_photo_id", None)
    sent_qr = None
    if qr_photo_id:
        sent_qr = await callback.message.answer_photo(qr_photo_id)

    # Шинэ inline button бүхий message илгээх
    donate_done_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Хандив шилжүүлсэн", callback_data=f"donation_done|{issue_id}")]
    ])

    sent_button_msg = await callback.message.answer(
        "Хэрэв хандив шилжүүлсэн бол доорх товчийг дарна уу.",
        reply_markup=donate_done_kb
    )

    await callback.answer()

    await asyncio.sleep(300)
    try:
        await sent_message.delete()
        if sent_qr:
            await sent_qr.delete()
        await sent_button_msg.delete()
    except Exception as e:
        print(f"Message устгахад алдаа гарлаа: {e}")


# Admin manually add donation amount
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

    if db[issue_id]["donation_current"] >= db[issue_id]["donation_goal"]:
        db[issue_id]["status"] = "worker"
        await message.answer(f"🎉 Асуудлын #{issue_id} хандив бүрдлээ, одоо ажилтан хайж эхэлнэ.")

        caption_worker = (
            f"👷 Ажилтан хэрэгтэй асуудал\n\n"
            f"📌 ID: #{issue_id}\n"
            f"📝 {db[issue_id]['text']}\n"
            f"💵 Ажилтанд өгөх урамшуулал: {int(db[issue_id].get('donation_goal', 0) * 0.8)}₮"
        )

        keyboard_worker = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="👷 Ажил хийх", callback_data=f"worker_apply|{issue_id}")]
        ])

        await bot.send_photo(
            CHANNEL_WORKER,
            photo=db[issue_id]["photo_id"],
            caption=caption_worker,
            reply_markup=keyboard_worker
        )

    else:
        await message.answer(
            f"💰 Хандив нэмэгдлээ. Одоогоор: "
            f"{db[issue_id]['donation_current']}₮ / {db[issue_id]['donation_goal']}₮"
        )

    save_data(db)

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

# Worker apply callback
async def worker_apply_callback(callback: types.CallbackQuery, bot: Bot):
    data = callback.data.split("|")
    if len(data) != 2:
        await callback.answer("❌ Алдаатай өгөгдөл.")
        return
    issue_id = data[1]

    db = load_data()
    if issue_id not in db:
        await callback.answer("❌ Асуудал олдсонгүй.")
        return

    user = callback.from_user

    text = (
        f"👷 <b>Ажилтан хийх хүсэлт ирлээ</b>\n\n"
        f"📌 Асуудлын ID: #{issue_id}\n"
        f"📝 {db[issue_id]['text']}\n"
        f"🙋‍♂️ Ажиллахыг хүссэн хүн:\n"
        f"🆔: {user.id}\n"
        f"👤: {user.full_name} (@{user.username})"
    )
    await bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    await callback.answer("✅ Таны хүсэлтийг админ хүлээн авлаа. Холбогдоно.", show_alert=True)

# Mark issue as completed (admin command)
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
        f"📝 {db[issue_id]['text']}\n"
        f"👷 Ажил амжилттай хийгдсэн."
    )

    # Админ зураг оруулах боломжтой байвал энд нэмэх

    await bot.send_photo(CHANNEL_COMPLETED, photo=db[issue_id]["photo_id"], caption=caption, parse_mode="HTML")
    await message.reply(f"Асуудал #{issue_id} амжилттай шийдэгдсэн боллоо.")

# --- JSON Reset команд (зөвхөн админд) ---
async def cmd_reset(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Энэ команд зөвхөн админд нээлттэй!")
        return

    # JSON файл хоослох
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        f.write("{}")

    await message.answer("✅ Бүх дата reset хийгдлээ. Одоо цэвэр шинэ датагаар эхэлнэ.")
async def donation_done_callback(callback: types.CallbackQuery, bot: Bot):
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
        f"📢 Хандив шилжүүлсэн мэдэгдэл ирлээ.\n"
        f"Асуудал: {issue['text']}\n"
        f"ID: {issue_id}\n"
        f"Хандивын одоогийн дүн: {issue['donation_current']}₮\n"
        f"Хандивлагч хандив шилжүүлсэн байна."
    )

    await bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    await callback.answer("✅ Таны хандивын мэдэгдэл хүлээн авлаа.\nБаярлалаа!", show_alert=True)
# --- Main setup ---
async def main():
    bot = Bot(token=TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.register(cmd_start, Command(commands=["start"]))
    dp.callback_query.register(add_issue_callback, F.data == "add_issue")
    dp.message.register(receive_issue_text, IssueForm.waiting_for_text)
    dp.message.register(receive_issue_photo, IssueForm.waiting_for_photo, F.photo)
    dp.message.register(not_photo_warning, IssueForm.waiting_for_photo, ~F.photo)
    dp.callback_query.register(approve_callback, F.data.startswith("approve") | F.data.startswith("reject"))
    dp.message.register(admin_set_donation_goal, IssueForm.waiting_for_donation_goal)
    dp.callback_query.register(donate_button_callback, F.data.startswith("donate|"))
    dp.callback_query.register(donation_done_callback, F.data.startswith("donation_done|"))
    dp.message.register(cmd_donate, Command(commands=["donate"]), F.from_user.id == ADMIN_ID)
    dp.callback_query.register(worker_apply_callback, F.data.startswith("worker_apply|"))
    dp.message.register(cmd_complete, Command(commands=["complete"]), F.from_user.id == ADMIN_ID)
    dp.message.register(cmd_reset, F.text == "/reset")
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
