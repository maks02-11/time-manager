from datetime import date, timedelta
from telegram import Update
from telegram.ext import ContextTypes

import database as db
import messages as msg
from config import MAX_DAY_HOURS


def tomorrow_str() -> str:
    return (date.today() + timedelta(days=1)).isoformat()


def today_str() -> str:
    return date.today().isoformat()


async def cmd_plan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    plan_date = tomorrow_str()

    db.clear_tasks(user_id, plan_date)
    db.set_state(user_id, "planning", "collecting")

    # Register user if not seen before
    db.update_last_checkin(user_id)

    await update.message.reply_text(msg.planning_start(), parse_mode="HTML")


async def handle_planning_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id
    state = db.get_state(user_id)

    if state.get("state") != "planning":
        return False

    text = update.message.text.strip()
    plan_date = tomorrow_str()

    if text.lower() in ("готово", "done", "/done"):
        tasks = db.get_tasks(user_id, plan_date)

        if not tasks:
            await update.message.reply_text("Ти не додав жодної задачі. Додай хоча б одну або набери /cancel")
            return True

        total = sum(t["estimated_minutes"] for t in tasks)
        db.clear_state(user_id)

        await update.message.reply_text(msg.planning_summary(tasks, total), parse_mode="HTML")

        if total > MAX_DAY_HOURS * 60:
            await update.message.reply_text(msg.planning_overload_warning(total, MAX_DAY_HOURS), parse_mode="HTML")

        return True

    # Parse "task name; minutes"
    if ";" in text:
        parts = text.split(";", 1)
        title = parts[0].strip()
        try:
            minutes = int(parts[1].strip())
            if minutes <= 0:
                raise ValueError
            task_id = db.add_task(user_id, title, minutes, plan_date)
            await update.message.reply_text(msg.planning_task_added(title, minutes), parse_mode="HTML")
            return True
        except ValueError:
            pass

    await update.message.reply_text(msg.planning_parse_error(), parse_mode="HTML")
    return True


async def cmd_today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    plan_date = today_str()
    tasks = db.get_tasks(user_id, plan_date)

    if not tasks:
        await update.message.reply_text(msg.no_plan_today(), parse_mode="HTML")
        return

    total = sum(t["estimated_minutes"] for t in tasks)
    await update.message.reply_text(msg.planning_summary(tasks, total), parse_mode="HTML")
    await update.message.reply_text(msg.task_status_menu(tasks), parse_mode="HTML")
