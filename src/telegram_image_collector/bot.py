import logging
import os

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.constants import ParseMode

from .database import DATA_DIR, PROJECT_ROOT, get_connection, init_db

load_dotenv(PROJECT_ROOT / ".env")
TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not update.message or not user:
        return

    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
            (user.id, user.username, user.first_name),
        )
        conn.commit()

    text = (
        "Welcome. Thank you for your willingness to contribute to this research project.\n\n"
        "Please submit your photographs to be included in the <b>contributors dataset</b>.\n"
        "All contributors will be duly acknowledged in the <b>acknowledgments</b> section of the work."
    )
    
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not update.message or not update.message.photo or not user:
        return

    photo = update.message.photo[-1]

    save_dir = DATA_DIR / "images" / str(user.id)
    save_dir.mkdir(parents=True, exist_ok=True)

    file_path = save_dir / f"{photo.file_id}.jpg"

    new_file = await context.bot.get_file(photo.file_id)
    await new_file.download_to_drive(str(file_path))

    stored_path = str(file_path.relative_to(PROJECT_ROOT))
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO images 
            (user_id, file_id, file_path, file_size, width, height) 
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                user.id,
                photo.file_id,
                stored_path,
                photo.file_size,
                photo.width,
                photo.height,
            ),
        )
        conn.commit()

    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM images WHERE user_id = ?", (user.id,)
        )
        count = cursor.fetchone()[0]

    text = (
        f"Your photograph has been received and stored successfully.\n\n"
        f"Thank you &lt;3, <b>{user.first_name}</b>, for your valuable contribution. "
        f"You have submitted a total of <b>{count}</b> photograph(s) to the dataset."
    )

    await update.message.reply_text(text, parse_mode=ParseMode.HTML)
       
async def ready_message(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return

    text = (
        "The system is operational and ready to receive submissions.\n\n"
        "Please submit your photographs to be included in the <b>contributors dataset</b>.\n"
        "All contributors will be duly acknowledged in the <b>acknowledgments</b> section of the work."
    )

    await update.message.reply_text(text, parse_mode=ParseMode.HTML)

def main() -> None:
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is not set. Configure it in .env or environment variables.")

    init_db()

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), ready_message))

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
