from __future__ import annotations

import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from .config import Settings, load_settings
from .filenames import build_image_filename
from .storage import Storage


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


class CollectorBot:
    def __init__(self, settings: Settings, storage: Storage) -> None:
        self.settings = settings
        self.storage = storage

    async def start(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        if not update.message or not user:
            return

        self.storage.upsert_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
        )

        text = (
            "Welcome. Thank you for your willingness to contribute to this research project.\n\n"
            "Please submit your photographs to be included in the <b>contributors dataset</b>.\n"
            "All contributors will be duly acknowledged in the <b>acknowledgments</b> section of the work."
        )
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        if not update.message or not update.message.photo or not user:
            return

        photo = update.message.photo[-1]
        self.settings.images_dir.mkdir(parents=True, exist_ok=True)

        filename = build_image_filename(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            file_id=photo.file_id,
            timezone_name=self.settings.timezone_name,
        )
        file_path = self.settings.images_dir / filename

        new_file = await context.bot.get_file(photo.file_id)
        await new_file.download_to_drive(str(file_path))

        self.storage.upsert_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
        )
        self.storage.insert_image(
            user_id=user.id,
            file_id=photo.file_id,
            file_path=str(file_path.relative_to(self.settings.project_root)),
            file_size=photo.file_size,
            width=photo.width,
            height=photo.height,
        )
        count = self.storage.count_user_images(user.id)

        contributor_name = user.first_name or user.username or "contributor"
        text = (
            "Your photograph has been received and stored successfully.\n\n"
            f"Thank you &lt;3, <b>{contributor_name}</b>, for your valuable contribution. "
            f"You have submitted a total of <b>{count}</b> photograph(s) to the dataset."
        )
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)

    async def ready_message(self, update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.message:
            return

        text = (
            "The system is operational and ready to receive submissions.\n\n"
            "Please submit your photographs to be included in the <b>contributors dataset</b>.\n"
            "All contributors will be duly acknowledged in the <b>acknowledgments</b> section of the work."
        )
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)

    def build_application(self) -> Application:
        token = self.settings.bot_token
        if not token:
            raise RuntimeError("BOT_TOKEN is not set. Configure it in .env or environment variables.")

        app = Application.builder().token(token).build()
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))
        app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), self.ready_message))
        return app

    def run(self) -> None:
        self.storage.initialize()
        app = self.build_application()
        app.run_polling(allowed_updates=Update.ALL_TYPES)


def main() -> None:
    settings = load_settings(require_bot_token=True)
    storage = Storage(settings.db_path, settings.schema_path)
    CollectorBot(settings, storage).run()


if __name__ == "__main__":
    main()
