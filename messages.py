from datetime import date


def planning_start() -> str:
    return (
        "Час планувати завтра.\n\n"
        "Введи задачі у форматі:\n"
        "<b>Назва задачі; хвилини</b>\n\n"
        "Наприклад:\n"
        "Написати звіт; 90\n"
        "Зустріч з командою; 60\n\n"
        "Коли закінчиш — надішли <b>готово</b>"
    )


def planning_task_added(title: str, minutes: int) -> str:
    h, m = divmod(minutes, 60)
    time_str = f"{h}г {m}хв" if h else f"{m}хв"
    return f"✓ <b>{title}</b> — {time_str}"


def planning_parse_error() -> str:
    return (
        "Не розумію формат. Спробуй так:\n"
        "<b>Назва задачі; хвилини</b>\n\n"
        "Або надішли <b>готово</b> щоб завершити."
    )


def planning_summary(tasks: list, total_minutes: int) -> str:
    h, m = divmod(total_minutes, 60)
    time_str = f"{h}г {m}хв" if h else f"{m}хв"

    lines = ["<b>План на завтра:</b>\n"]
    for i, t in enumerate(tasks, 1):
        th, tm = divmod(t["estimated_minutes"], 60)
        t_str = f"{th}г {tm}хв" if th else f"{tm}хв"
        lines.append(f"{i}. {t['title']} — {t_str}")

    lines.append(f"\n⏱ Разом: <b>{time_str}</b>")
    return "\n".join(lines)


def planning_overload_warning(total_minutes: int, max_hours: int) -> str:
    h = total_minutes // 60
    return (
        f"⚠️ Твій план на завтра = <b>{h} годин</b>. "
        f"Це нереалістично.\n\n"
        f"Які 2 задачі можна перенести на інший день?"
    )


def morning_reminder(tasks: list, top3: list) -> str:
    lines = ["Доброго ранку. Ось твій план:\n"]
    for i, t in enumerate(tasks, 1):
        th, tm = divmod(t["estimated_minutes"], 60)
        t_str = f"{th}г {tm}хв" if th else f"{tm}хв"
        lines.append(f"{i}. {t['title']} — {t_str}")

    lines.append("\n<b>Топ-3 пріоритети сьогодні:</b>")
    for t in top3:
        lines.append(f"→ {t['title']}")

    lines.append("\nГарного дня.")
    return "\n".join(lines)


def checkin_prompt(tasks: list) -> str:
    active = [t for t in tasks if t["status"] in ("not_started", "in_progress")]
    if not active:
        return "Всі задачі виконані або відкладені. Що робиш зараз?"

    lines = ["Що зараз робиш?\n\nЗадачі зі списку:"]
    for t in active:
        status_icon = "🔄" if t["status"] == "in_progress" else "⬜"
        lines.append(f"{status_icon} {t['id']}. {t['title']}")

    lines.append("\nВідповідь: номер задачі або коментар")
    return "\n".join(lines)


def silence_pressure() -> str:
    return (
        "Ти вже 2+ години без оновлень.\n\n"
        "Це зазвичай означає, що день стоїть.\n\n"
        "Що зараз робиш з плану?"
    )


def task_overrun_pressure(task_title: str) -> str:
    return (
        f"Задача '<b>{task_title}</b>' вже триває довше ніж ти планував.\n\n"
        f"Проблема в складності чи ти відволікся?"
    )


def no_response_pressure() -> str:
    return (
        "Я не отримав статус.\n\n"
        "Це зазвичай означає, що задача не рухається.\n\n"
        "Продовжуємо чи переносимо?"
    )


def review_summary(tasks: list, total_estimated: int) -> str:
    done = [t for t in tasks if t["status"] == "done"]
    not_done = [t for t in tasks if t["status"] not in ("done", "postponed")]
    postponed = [t for t in tasks if t["status"] == "postponed"]

    done_minutes = sum(t["estimated_minutes"] for t in done)
    total_done_h, total_done_m = divmod(done_minutes, 60)
    total_est_h, total_est_m = divmod(total_estimated, 60)

    pct = round(len(done) / len(tasks) * 100) if tasks else 0

    lines = [f"<b>Підсумок дня</b>\n"]
    lines.append(f"Заплановано: {total_est_h}г {total_est_m}хв ({len(tasks)} задач)")
    lines.append(f"Виконано: {total_done_h}г {total_done_m}хв ({len(done)} задач) — {pct}%\n")

    if done:
        lines.append("✅ Виконано:")
        for t in done:
            lines.append(f"  • {t['title']}")

    if not_done:
        lines.append("\n❌ Не виконано:")
        for t in not_done:
            lines.append(f"  • {t['title']}")

    if postponed:
        lines.append("\n⏩ Відкладено:")
        for t in postponed:
            lines.append(f"  • {t['title']}")

    lines.append(f"\n<b>Виконано {len(done)}/{len(tasks)} задач.</b>")

    if pct < 50:
        lines.append("Основна проблема — нереалістичний план або відсутність фокусу.")
    elif pct < 80:
        lines.append("Непогано, але є куди рости.")
    else:
        lines.append("Продуктивний день.")

    return "\n".join(lines)


def task_status_menu(tasks: list) -> str:
    lines = ["Обери задачу для оновлення статусу:\n"]
    status_icons = {
        "not_started": "⬜",
        "in_progress": "🔄",
        "done": "✅",
        "postponed": "⏩"
    }
    for t in tasks:
        icon = status_icons.get(t["status"], "⬜")
        lines.append(f"{icon} /s{t['id']} {t['title']}")
    return "\n".join(lines)


def no_plan_today() -> str:
    return "На сьогодні плану немає. Заплануй задачі командою /plan"


def help_text() -> str:
    return (
        "<b>Команди:</b>\n\n"
        "/plan — почати планування дня\n"
        "/today — показати план на сьогодні\n"
        "/status — оновити статус задачі\n"
        "/review — підсумок дня\n"
        "/checkin — чекін (що зараз робиш)\n"
        "/help — ця довідка"
    )
