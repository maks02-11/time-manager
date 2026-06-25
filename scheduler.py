import random
from datetime import date, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from config import (
    PLANNING_HOUR, PLANNING_MINUTE,
    MORNING_HOUR, MORNING_MINUTE,
    REVIEW_HOUR, REVIEW_MINUTE,
    CHECKIN_MIN_INTERVAL, CHECKIN_MAX_INTERVAL,
    SILENCE_THRESHOLD_MINUTES,
)
import database as db
import messages as msg


def setup_scheduler(app) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()

    scheduler.add_job(
        evening_planning_broadcast,
        CronTrigger(hour=PLANNING_HOUR, minute=PLANNING_MINUTE),
        args=[app],
        id="evening_planning",
    )

    scheduler.add_job(
        morning_reminder_broadcast,
        CronTrigger(hour=MORNING_HOUR, minute=MORNING_MINUTE),
        args=[app],
        id="morning_reminder",
    )

    scheduler.add_job(
        evening_review_broadcast,
        CronTrigger(hour=REVIEW_HOUR, minute=REVIEW_MINUTE),
        args=[app],
        id="evening_review",
    )

    scheduler.add_job(
        random_checkin_broadcast,
        IntervalTrigger(minutes=CHECKIN_MIN_INTERVAL),
        args=[app],
        id="random_checkin",
    )

    scheduler.add_job(
        silence_pressure_broadcast,
        IntervalTrigger(minutes=30),
        args=[app],
        id="silence_check",
    )

    return scheduler


async def evening_planning_broadcast(app):
    bot = app.bot
    for user_id in db.get_all_user_ids():
        try:
            db.set_state(user_id, "planning", "collecting")
            plan_date = (date.today() + timedelta(days=1)).isoformat()
            db.clear_tasks(user_id, plan_date)
            await bot.send_message(chat_id=user_id, text=msg.planning_start(), parse_mode="HTML")
        except Exception:
            pass


async def morning_reminder_broadcast(app):
    bot = app.bot
    today = date.today().isoformat()
    for user_id in db.get_all_user_ids():
        try:
            tasks = db.get_tasks(user_id, today)
            if not tasks:
                continue
            top3 = tasks[:3]
            await bot.send_message(
                chat_id=user_id,
                text=msg.morning_reminder(tasks, top3),
                parse_mode="HTML"
            )
            db.update_last_checkin(user_id)
        except Exception:
            pass


async def evening_review_broadcast(app):
    from handlers.review import send_review
    bot = app.bot
    for user_id in db.get_all_user_ids():
        try:
            await send_review(bot, user_id)
        except Exception:
            pass


async def random_checkin_broadcast(app):
    from handlers.checkin import send_checkin
    bot = app.bot
    today = date.today().isoformat()

    # Only checkin during working hours (9:00–19:00)
    from datetime import datetime
    now_hour = datetime.now().hour
    if not (9 <= now_hour < 19):
        return

    for user_id in db.get_all_user_ids():
        try:
            state = db.get_state(user_id)
            # Skip if user is mid-conversation
            if state.get("state") in ("planning", "checkin"):
                continue
            tasks = db.get_tasks(user_id, today)
            if not tasks:
                continue
            # Only ping if there are active tasks
            active = [t for t in tasks if t["status"] in ("not_started", "in_progress")]
            if not active:
                continue
            await send_checkin(bot, user_id)
        except Exception:
            pass


async def silence_pressure_broadcast(app):
    bot = app.bot
    for user_id in db.get_silent_users(SILENCE_THRESHOLD_MINUTES):
        try:
            state = db.get_state(user_id)
            if state.get("state") in ("planning",):
                continue
            today = date.today().isoformat()
            tasks = db.get_tasks(user_id, today)
            if not tasks:
                continue
            await bot.send_message(
                chat_id=user_id,
                text=msg.silence_pressure(),
                parse_mode="HTML"
            )
            # Set checkin state so next response is handled
            db.set_state(user_id, "checkin")
        except Exception:
            pass
