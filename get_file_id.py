import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

# Өөрийн ботын токен оруулна
TOKEN = "7995239943:AAGAsLCL5XxbyCvAJntohJPr5f-ZbNYHwlE"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

async def get_file_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Зураг ирсэн бол
    if update.message.photo:
        file_id = update.message.photo[-1].file_id
        await update.message.reply_text(f"📷 Photo file_id:\n{file_id}")

    # Баримт ирсэн бол
    elif update.message.document:
        file_id = update.message.document.file_id
        await update.message.reply_text(f"📄 Document file_id:\n{file_id}")

    # Видео ирсэн бол
    elif update.message.video:
        file_id = update.message.video.file_id
        await update.message.reply_text(f"🎥 Video file_id:\n{file_id}")

    else:
        await update.message.reply_text("Зураг, файл эсвэл видео илгээнэ үү.")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    # Зөвхөн зураг, файл, видео хүлээн авах
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.ALL | filters.VIDEO, get_file_id))

    print("✅ Bot started. Send a file or photo to get file_id.")
    app.run_polling()
