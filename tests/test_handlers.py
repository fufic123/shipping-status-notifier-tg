"""
Handler-level tests using in-memory DB + mocked Telegram objects.
"""
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import crud
from app.database.models import VinRecord
from app.parser.shipping import format_status_message


# ──────────────── Stubs ────────────────

def _make_message(chat_id: int = 1, text: str = "") -> MagicMock:
    msg = MagicMock()
    msg.chat.id = chat_id
    msg.text = text
    msg.answer = AsyncMock()
    return msg


# ──────────────── format_status_message ────────────────

def test_format_status_message_full():
    record = VinRecord(
        vin="3VV3B7AXXLM019458",
        brand="VOLKSWAGEN",
        model="TIGUAN",
        year=2020,
        status="In container",
        status_date="15.01.2026",
        last_updated=datetime(2026, 2, 24, 8, 0),
        chat_id=1,
    )
    text = format_status_message(record)
    assert "VOLKSWAGEN TIGUAN (2020)" in text
    assert "3VV3B7AXXLM019458" in text
    assert "In container" in text
    assert "15.01.2026" in text


def test_format_status_message_no_status():
    record = VinRecord(vin="3VV3B7AXXLM019458", chat_id=1)
    text = format_status_message(record)
    assert "3VV3B7AXXLM019458" in text


# ──────────────── CRUD integration ────────────────

@pytest.mark.asyncio
async def test_add_and_list_vin(db_session: AsyncSession):
    record = await crud.create_vin(
        db_session,
        chat_id=100,
        vin="3VV3B7AXXLM019458",
        brand="VOLKSWAGEN",
        model="TIGUAN",
        year=2020,
        status="In container",
        status_date="15.01.2026",
    )
    assert record.id is not None

    all_vins = await crud.get_all_vins(db_session, chat_id=100)
    assert len(all_vins) == 1
    assert all_vins[0].vin == "3VV3B7AXXLM019458"


@pytest.mark.asyncio
async def test_settings_toggle(db_session: AsyncSession):
    s = await crud.get_settings(db_session, chat_id=200)
    assert s.notifications_enabled is True

    s = await crud.update_settings(db_session, chat_id=200, notifications_enabled=False)
    assert s.notifications_enabled is False

    s = await crud.update_settings(db_session, chat_id=200, notifications_enabled=True)
    assert s.notifications_enabled is True


# ──────────────── Handler: add_vin_received ────────────────

@pytest.mark.asyncio
async def test_add_vin_invalid_format():
    """Handler must reject VINs that are not 17 valid chars."""
    from aiogram.fsm.context import FSMContext

    msg = _make_message(chat_id=1, text="BADVIN")
    state = AsyncMock(spec=FSMContext)
    state.get_data = AsyncMock(return_value={})

    from app.bot.handlers.vin_crud import add_vin_received
    await add_vin_received(msg, state)

    msg.answer.assert_called_once()
    assert "Невірний" in msg.answer.call_args[0][0]


@pytest.mark.asyncio
@patch("app.bot.handlers.vin_crud.fetch_vehicle_info", return_value=None)
@patch("app.bot.handlers.vin_crud.crud.get_vin_by_number", return_value=None)
@patch("app.bot.handlers.vin_crud.async_session_maker")
async def test_add_vin_not_found_in_api(mock_session_maker, _mock_crud, _mock_fetch):
    """Handler must inform user when VIN not found in shipping API."""
    from aiogram.fsm.context import FSMContext

    mock_ctx = AsyncMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    mock_session_maker.return_value = mock_ctx

    msg = _make_message(chat_id=1, text="3VV3B7AXXLM019458")
    state = AsyncMock(spec=FSMContext)
    state.get_data = AsyncMock(return_value={})

    from app.bot.handlers.vin_crud import add_vin_received
    await add_vin_received(msg, state)

    calls_text = " ".join(str(c) for c in msg.answer.call_args_list)
    assert "не знайдено" in calls_text or "Шукаю" in calls_text


@pytest.mark.asyncio
async def test_add_vin_cancel():
    """Sending cancel button text clears state and returns to main menu."""
    from aiogram.fsm.context import FSMContext
    from app.bot.keyboards.main_menu import BTN_CANCEL

    msg = _make_message(chat_id=1, text=BTN_CANCEL)
    state = AsyncMock(spec=FSMContext)

    from app.bot.handlers.vin_crud import add_vin_received
    await add_vin_received(msg, state)

    state.clear.assert_called_once()
    msg.answer.assert_called_once()
    assert "Скасовано" in msg.answer.call_args[0][0]


# ──────────────── Handler: vin_list navigation ────────────────

@pytest.mark.asyncio
@patch("app.bot.handlers.vin_crud.async_session_maker")
async def test_vin_list_back_button(mock_session_maker):
    """Back button in vin_list state clears state and shows main menu."""
    from aiogram.fsm.context import FSMContext
    from app.bot.keyboards.main_menu import BTN_BACK

    msg = _make_message(chat_id=1, text=BTN_BACK)
    state = AsyncMock(spec=FSMContext)

    from app.bot.handlers.vin_crud import vin_list_button
    await vin_list_button(msg, state)

    state.clear.assert_called_once()
    msg.answer.assert_called_once()


# ──────────────── Keyboards ────────────────

def test_vin_list_keyboard_has_back():
    from app.bot.keyboards.main_menu import BTN_BACK, vin_list_kb

    kb = vin_list_kb(["VW TIGUAN (2020)", "TOYOTA CAMRY (2021)"])
    all_texts = [btn.text for row in kb.keyboard for btn in row]
    assert BTN_BACK in all_texts
    assert "VW TIGUAN (2020)" in all_texts
    assert "TOYOTA CAMRY (2021)" in all_texts


def test_main_menu_keyboard_has_all_buttons():
    from app.bot.keyboards.main_menu import (
        BTN_ADD_VIN,
        BTN_ALL_VINS,
        BTN_SETTINGS,
        main_menu_kb,
    )

    kb = main_menu_kb()
    all_texts = [btn.text for row in kb.keyboard for btn in row]
    assert BTN_ADD_VIN in all_texts
    assert BTN_ALL_VINS in all_texts
    assert BTN_SETTINGS in all_texts
