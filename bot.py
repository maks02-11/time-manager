import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from config import BOT_TOKEN
import database as db
import messages as msg
from handlers.planning import cmd_plan, cmd_today, handle_planning_input
from handlers.checkin import cmd_checkin, cmd_status, handle_checkin_input, handle_status_command
from handlers.review import cmd_review
from scheduler import setup_scheduler

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db.update_last_checkin(user_id)
    await update.message.reply_text(
        "Привіт! Я твій коуч продуктивності.\n\n"
        "Я допоможу тобі планувати день реалістично і тримати фокус.\n\n"
        + msg.help_text(),
        parse_mode="HTML"
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(msg.help_text(), parse_mode="HTML")


async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db.clear_state(user_id)
    await update.message.reply_text("Скасовано.", parse_mode="HTML")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""

    # Handle /s{id} status shortcuts
    if text.startswith("/s") and len(text) > 2:
        handled = await handle_status_command(update, context)
        if handled:
            return

    # Route based on user state
    if await handle_planning_input(update, context):
        return

    if await handle_checkin_input(update, context):
        return

    # Unknown message — prompt for context
    user_id = update.effective_user.id
    db.update_last_checkin(user_id)
    await update.message.reply_text(
        "Не розумію. Використай /help щоб побачити команди.",
        parse_mode="HTML"
    )


def main():
    db.init_db()

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задано. Скопіюй .env.example → .env і вкажи токен.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("plan", cmd_plan))
    app.add_handler(CommandHandler("today", cmd_today))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("checkin", cmd_checkin))
    app.add_handler(CommandHandler("review", cmd_review))
    app.add_handler(CommandHandler("cancel", cmd_cancel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    # Catch /s{id} commands (not standard commands, but start with /)
    app.add_handler(MessageHandler(filters.Regex(r"^/s\d+"), handle_message))

    scheduler = setup_scheduler(app)
    scheduler.start()

    logger.info("Бот запущено.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
