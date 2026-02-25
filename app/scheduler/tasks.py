import logging
from datetime import datetime

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.database import crud
from app.database.session import async_session_maker
from app.parser.shipping import fetch_vehicle_info

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None
_bot = None  # set by main.py

TZ = pytz.timezone(settings.TIMEZONE)


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler(timezone=TZ)
    return _scheduler


def set_bot(bot) -> None:
    global _bot
    _bot = bot


# ─────────────────────── Core check task ───────────────────────

async def check_vin_updates_for_chat(chat_id: int) -> None:
    """Fetch status for all VINs of a chat and send notifications on change."""
    if _bot is None:
        logger.error("Bot instance not set in scheduler.")
        return

    async with async_session_maker() as session:
        s = await crud.get_settings(session, chat_id)
        if not s.notifications_enabled:
            return

        vins = await crud.get_all_vins(session, chat_id)
        if not vins:
            return

    for record in vins:
        try:
            info = await fetch_vehicle_info(record.vin)
        except Exception as exc:
            logger.warning("Failed to fetch VIN %s: %s", record.vin, exc)
            continue

        if not info:
            continue

        old_status = record.status

        notify = False
        title = ""
        vin_code = record.vin

        async with async_session_maker() as session:
            updated = await crud.update_vin_status(
                session,
                record.id,
                status=info["status"],
                status_date=info["status_date"],
                brand=info.get("brand"),
                model=info.get("model"),
                year=info.get("year"),
            )
            if updated and (old_status != info["status"] or old_status is None):
                notify = True
                title = updated.display_name
                vin_code = updated.vin

        if notify:
            msg = (
                f"🔔 <b>Зміна статусу!</b>\n\n"
                f"🚗 <b>{title}</b>\n"
                f"VIN: <code>{vin_code}</code>\n\n"
                f"📦 {info['status']}\n"
                f"📅 {info.get('status_date', '—')}"
            )
            try:
                await _bot.send_message(chat_id, msg, parse_mode="HTML")
            except Exception as exc:
                logger.warning("Failed to notify chat %s: %s", chat_id, exc)


async def run_all_chats() -> None:
    """Run status check for all chats with notifications enabled."""
    async with async_session_maker() as session:
        all_settings = await crud.get_all_settings(session)

    for s in all_settings:
        if s.notifications_enabled:
            await check_vin_updates_for_chat(s.chat_id)


# ─────────────────────── Scheduler management ───────────────────────

def _job_id(chat_id: int, period: str) -> str:
    return f"{period}_{chat_id}"


def _schedule_chat_jobs(chat_id: int, morning_hour: int, evening_hour: int) -> None:
    scheduler = get_scheduler()

    for period, hour in (("morning", morning_hour), ("evening", evening_hour)):
        job_id = _job_id(chat_id, period)
        trigger = CronTrigger(hour=hour, minute=0, timezone=TZ)
        scheduler.add_job(
            check_vin_updates_for_chat,
            trigger=trigger,
            kwargs={"chat_id": chat_id},
            id=job_id,
            replace_existing=True,
            name=f"{period} check for chat {chat_id}",
        )
        logger.info("Scheduled %s job for chat %s at %02d:00", period, chat_id, hour)


async def reschedule_chat(chat_id: int, bot_settings) -> None:
    """Reschedule jobs for a single chat (called after settings change)."""
    _schedule_chat_jobs(chat_id, bot_settings.morning_hour, bot_settings.evening_hour)


async def setup_scheduler(bot) -> AsyncIOScheduler:
    """Initialize and start the scheduler, loading all existing chat schedules."""
    set_bot(bot)
    scheduler = get_scheduler()

    async with async_session_maker() as session:
        all_settings = await crud.get_all_settings(session)

    for s in all_settings:
        _schedule_chat_jobs(s.chat_id, s.morning_hour, s.evening_hour)

    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started. Jobs: %d", len(scheduler.get_jobs()))

    return scheduler
