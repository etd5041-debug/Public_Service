import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove

# --- Тохиргоо ---
TOKEN = "7995239943:AAGAsLCL5XxbyCvAJntohJPr5f-ZbNYHwlE"
CHANNEL_DONATION = "@Handiv_jagsaalt"
CHANNEL_WORKER = "@ajiltan_heregtei"
CHANNEL_COMPLETED = "@Hiigdsen_ajiluud"

# --- /start команд ---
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

    # Inline товч илгээх
    await message.answer(text, reply_markup=keyboard)

    # Reply Keyboard устгах (чат талбарын дээрх товчнуудыг арилгах)
    await message.answer(" ", reply_markup=ReplyKeyboardRemove())
# --- Main ---
async def main():
    bot = Bot(token=TOKEN)
    dp = Dispatcher()

    dp.message.register(cmd_start, Command(commands=["start"]))

    print("Bot is running...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
