import logging
import sqlite3
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, filters,
    CallbackQueryHandler, ContextTypes, ConversationHandler
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ASK_DESCRIPTION, ASK_PHOTO = range(2)
ADMIN_ID = 5051761049  # Таны Telegram ID-г оруулна уу
DATABASE = "issues.db"

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            issue_id INTEGER,
            description TEXT,
            photo_file_id TEXT,
            status TEXT,
            donation_goal INTEGER,
            donation_received INTEGER
        )''')
        conn.commit()

def get_next_issue_id():
    with sqlite3.connect(DATABASE) as conn:
        c = conn.cursor()
        c.execute("SELECT MAX(issue_id) FROM issues")
        max_id = c.fetchone()[0]
        return (max_id or 0) + 1

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("➕ Асуудал нэмэх", callback_data="add_issue")],
        [InlineKeyboardButton("💸 Хандив хэрэгтэй", callback_data="view_donations")],
        [InlineKeyboardButton("🧑‍🔧 Ажилтан хэрэгтэй", callback_data="view_workers")],
        [InlineKeyboardButton("✅ Дууссан асуудлууд", callback_data="view_done")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🤝 <b>Нийгмийн Хамтын Бот</b>\n\n"
        "Та нийгмийн асуудал мэдээлэх, хандив өгөх, ажил гүйцэтгэх зэргээр оролцож болно.",
        reply_markup=reply_markup, parse_mode='HTML'
    )

async def add_issue_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("✏️ Асуудлын тайлбарыг бичнэ үү:", reply_markup=ReplyKeyboardRemove())
    return ASK_DESCRIPTION

async def ask_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Тайлбар хадгалах
    context.user_data['description'] = update.message.text

    # Зураг илгээх эсвэл алгасах товчлуурыг ReplyKeyboard ашиглаж харуулна
    keyboard = [[KeyboardButton("⏭ Алгасах")]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

    await update.message.reply_text(
        "📷 Хэрвээ зураг байвал clip icon дээр дарж илгээнэ үү. Эсвэл '⏭ Алгасах'-г дарна уу.",
        reply_markup=reply_markup
    )
    return ASK_PHOTO

async def save_issue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo_file_id = None
    # update.message ирсэн эсэхийг шалгана. CallbackQuery байх үед message байхгүй тул ялгаж авч байна.
    if update.message and update.message.photo:
        photo_file_id = update.message.photo[-1].file_id
    elif update.callback_query:
        # Алгасах товч дарахад callback_query ирнэ. Message байхгүй.
        await update.callback_query.answer()

    # Багцад байгаа тайлбар олдсон эсэхийг шалгана
    description = context.user_data.get('description')
    if not description:
        await update.message.reply_text("❌ Асуудлын тайлбар олдсонгүй. Дахин эхлүүлнэ үү.")
        return ConversationHandler.END

    issue_id = get_next_issue_id()
    # Мэдээллийг DB-д оруулна
    with sqlite3.connect(DATABASE) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO issues (issue_id, description, photo_file_id, status, donation_goal, donation_received) VALUES (?, ?, ?, ?, ?, ?)",
                  (issue_id, description, photo_file_id, 'pending', 0, 0))
        conn.commit()

    # Админ руу мэдээлэл илгээх
    message = f"📥 <b>Шинэ асуудал ирлээ:</b>\n\n" \
              f"Дугаар: #{issue_id}\n\n" \
              f"Тайлбар:\n{description}"

    if photo_file_id:
        await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo_file_id, caption=message, parse_mode='HTML')
    else:
        await context.bot.send_message(chat_id=ADMIN_ID, text=message, parse_mode='HTML')

    # Хэрэглэгчид хариу өгөх
    if update.message:
        await update.message.reply_text("✅ Асуудлыг амжилттай хүлээн авлаа. Админ шалгана.", reply_markup=ReplyKeyboardRemove())
    elif update.callback_query:
        await update.callback_query.message.reply_text("✅ Асуудлыг амжилттай хүлээн авлаа. Админ шалгана.", reply_markup=ReplyKeyboardRemove())

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Үйлдэл цуцлагдлаа.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

def main():
    init_db()
    app = ApplicationBuilder().token("7995239943:AAGAsLCL5XxbyCvAJntohJPr5f-ZbNYHwlE").build()

    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_issue_start, pattern="add_issue")],
        states={
            ASK_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_photo)],
            ASK_PHOTO: [
                MessageHandler(filters.PHOTO, save_issue),
                MessageHandler(filters.Regex("^⏭ Алгасах$"), save_issue)
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv_handler)

    app.run_polling()

if __name__ == '__main__':
    main()
