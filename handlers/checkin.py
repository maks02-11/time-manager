from datetime import date
from telegram import Update
from telegram.ext import ContextTypes

import database as db
import messages as msg


def today_str() -> str:
    return date.today().isoformat()


async def cmd_checkin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await send_checkin(context.bot, user_id, update.message)


async def send_checkin(bot, user_id: int, message=None):
    tasks = db.get_tasks(user_id, today_str())

    if not tasks:
        text = msg.no_plan_today()
    else:
        db.set_state(user_id, "checkin")
        text = msg.checkin_prompt(tasks)

    db.update_last_checkin(user_id)

    if message:
        await message.reply_text(text, parse_mode="HTML")
    else:
        await bot.send_message(chat_id=user_id, text=text, parse_mode="HTML")


async def handle_checkin_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id
    state = db.get_state(user_id)

    if state.get("state") != "checkin":
        return False

    text = update.message.text.strip()
    tasks = db.get_tasks(user_id, today_str())

    # Try to parse task number
    try:
        task_num = int(text)
        matching = [t for t in tasks if t["id"] == task_num]
        if matching:
            task = matching[0]
            db.update_task_status(task["id"], "in_progress")
            db.clear_state(user_id)
            db.update_last_checkin(user_id)
            await update.message.reply_text(
                f"Зрозуміло. '<b>{task['title']}</b>' — в роботі. Вперед!",
                parse_mode="HTML"
            )
            return True
    except ValueError:
        pass

    # Accept any text as a valid response
    db.clear_state(user_id)
    db.update_last_checkin(user_id)
    await update.message.reply_text("Зрозуміло. Продовжуй.", parse_mode="HTML")
    return True


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id, today_str())

    if not tasks:
        await update.message.reply_text(msg.no_plan_today(), parse_mode="HTML")
        return

    await update.message.reply_text(msg.task_status_menu(tasks), parse_mode="HTML")


async def handle_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Handles /s{id} commands for quick status update."""
    text = update.message.text
    if not text.startswith("/s"):
        return False

    user_id = update.effective_user.id

    try:
        task_id = int(text[2:].split()[0])
    except (ValueError, IndexError):
        return False

    tasks = db.get_tasks(user_id, today_str())
    matching = [t for t in tasks if t["id"] == task_id]

    if not matching:
        await update.message.reply_text("Задачу не знайдено.", parse_mode="HTML")
        return True

    task = matching[0]

    # Cycle through statuses
    cycle = ["not_started", "in_progress", "done", "postponed"]
    current_idx = cycle.index(task["status"]) if task["status"] in cycle else 0
    next_status = cycle[(current_idx + 1) % len(cycle)]

    status_labels = {
        "not_started": "⬜ Не розпочато",
        "in_progress": "🔄 В роботі",
        "done": "✅ Виконано",
        "postponed": "⏩ Відкладено"
    }

    db.update_task_status(task_id, next_status)
    db.update_last_checkin(user_id)

    await update.message.reply_text(
        f"<b>{task['title']}</b>\n{status_labels[next_status]}",
        parse_mode="HTML"
    )
    return True
