from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.main_menu import (
    BTN_BACK,
    BTN_CANCEL,
    BTN_NOTIF,
    BTN_SET_EVENING,
    BTN_SET_MORNING,
    BTN_SETTINGS,
    cancel_kb,
    main_menu_kb,
    settings_kb,
)
from app.bot.states import MenuState, SettingsState
from app.database import crud
from app.database.session import async_session_maker
from app.scheduler.tasks import reschedule_chat

router = Router()


def _settings_text(s) -> str:
    notif = "✅ Увімкнено" if s.notifications_enabled else "❌ Вимкнено"
    return (
        f"⚙️ <b>Налаштування</b>\n\n"
        f"🔔 Сповіщення: {notif}\n"
        f"⏰ Ранковий час: {s.morning_hour:02d}:00\n"
        f"🌙 Вечірній час: {s.evening_hour:02d}:00"
    )


@router.message(F.text == BTN_SETTINGS)
async def settings_menu(message: Message, state: FSMContext) -> None:
    async with async_session_maker() as session:
        s = await crud.get_settings(session, message.chat.id)
    await state.set_state(MenuState.settings)
    await message.answer(_settings_text(s), parse_mode="HTML", reply_markup=settings_kb())


@router.message(MenuState.settings)
async def settings_button(message: Message, state: FSMContext) -> None:
    if message.text == BTN_BACK:
        await state.clear()
        await message.answer("Головне меню:", reply_markup=main_menu_kb())
        return

    if message.text == BTN_NOTIF:
        async with async_session_maker() as session:
            s = await crud.get_settings(session, message.chat.id)
            s = await crud.update_settings(
                session,
                message.chat.id,
                notifications_enabled=not s.notifications_enabled,
            )
        await message.answer(_settings_text(s), parse_mode="HTML", reply_markup=settings_kb())
        return

    if message.text == BTN_SET_MORNING:
        await state.set_state(SettingsState.waiting_morning_hour)
        await message.answer(
            "⏰ Введіть нову годину <b>ранкового</b> сповіщення (0–23):",
            parse_mode="HTML",
            reply_markup=cancel_kb(),
        )
        return

    if message.text == BTN_SET_EVENING:
        await state.set_state(SettingsState.waiting_evening_hour)
        await message.answer(
            "🌙 Введіть нову годину <b>вечірнього</b> сповіщення (0–23):",
            parse_mode="HTML",
            reply_markup=cancel_kb(),
        )
        return


@router.message(SettingsState.waiting_morning_hour)
async def set_morning_hour(message: Message, state: FSMContext) -> None:
    await _save_hour(message, state, field="morning")


@router.message(SettingsState.waiting_evening_hour)
async def set_evening_hour(message: Message, state: FSMContext) -> None:
    await _save_hour(message, state, field="evening")


async def _save_hour(message: Message, state: FSMContext, field: str) -> None:
    if message.text == BTN_CANCEL:
        await state.set_state(MenuState.settings)
        async with async_session_maker() as session:
            s = await crud.get_settings(session, message.chat.id)
        await message.answer(_settings_text(s), parse_mode="HTML", reply_markup=settings_kb())
        return

    text = (message.text or "").strip()
    if not text.isdigit() or not (0 <= int(text) <= 23):
        await message.answer("⚠️ Введіть число від 0 до 23:")
        return

    hour = int(text)
    async with async_session_maker() as session:
        kwargs = {"morning_hour": hour} if field == "morning" else {"evening_hour": hour}
        s = await crud.update_settings(session, message.chat.id, **kwargs)

    label = "ранкове" if field == "morning" else "вечірнє"
    await message.answer(
        f"✅ {label.capitalize()} сповіщення — <b>{hour:02d}:00</b>.",
        parse_mode="HTML",
    )
    await reschedule_chat(message.chat.id, s)

    await state.set_state(MenuState.settings)
    await message.answer(_settings_text(s), parse_mode="HTML", reply_markup=settings_kb())
