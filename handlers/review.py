from datetime import date
from telegram import Update
from telegram.ext import ContextTypes

import database as db
import messages as msg


def today_str() -> str:
    return date.today().isoformat()


async def cmd_review(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await send_review(context.bot, user_id, update.message)


async def send_review(bot, user_id: int, message=None):
    tasks = db.get_tasks(user_id, today_str())

    if not tasks:
        text = msg.no_plan_today()
    else:
        total_estimated = sum(t["estimated_minutes"] for t in tasks)
        text = msg.review_summary(tasks, total_estimated)

    if message:
        await message.reply_text(text, parse_mode="HTML")
    else:
        await bot.send_message(chat_id=user_id, text=text, parse_mode="HTML")
