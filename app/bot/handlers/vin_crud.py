from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.main_menu import (
    BTN_ADD_VIN,
    BTN_ALL_VINS,
    BTN_BACK,
    BTN_CANCEL,
    BTN_CONFIRM_ADD,
    BTN_CONFIRM_DELETE,
    BTN_DELETE,
    BTN_EDIT_VIN,
    BTN_PAGE_NEXT,
    BTN_PAGE_PREV,
    BTN_UPDATE,
    add_vin_confirm_kb,
    cancel_kb,
    main_menu_kb,
    vin_delete_confirm_kb,
    vin_detail_kb,
    vin_list_kb,
)

PAGE_SIZE = 10
from app.bot.states import AddVinState, EditVinState, MenuState
from app.database import crud
from app.database.session import async_session_maker
from app.parser.shipping import fetch_vehicle_info, format_status_message, is_valid_vin

router = Router()


# ─────────────────── helpers ───────────────────

def _build_vin_map(vins) -> dict[str, int]:
    """Display-name → vin_id mapping. Deduplicates names by appending last 4 VIN chars."""
    vin_map: dict[str, int] = {}
    for v in vins:
        name = v.display_name
        if name in vin_map:
            name = f"{name} · {v.vin[-4:]}"
        vin_map[name] = v.id
    return vin_map


async def _show_vin_list(message: Message, state: FSMContext, chat_id: int, page: int = 0) -> None:
    async with async_session_maker() as session:
        vins = await crud.get_all_vins(session, chat_id)

    if not vins:
        await state.clear()
        await message.answer(
            "📭 Список порожній. Додайте перший VIN.",
            reply_markup=main_menu_kb(),
        )
        return

    vin_map = _build_vin_map(vins)
    names = list(vin_map.keys())
    total = len(names)
    max_page = (total - 1) // PAGE_SIZE
    page = max(0, min(page, max_page))

    start = page * PAGE_SIZE
    page_names = names[start:start + PAGE_SIZE]
    show_prev = page > 0
    show_next = start + PAGE_SIZE < total

    await state.set_state(MenuState.vin_list)
    await state.update_data(vin_map=vin_map, vin_page=page)

    page_info = f" · стор. {page + 1}/{max_page + 1}" if max_page > 0 else ""
    await message.answer(
        f"🗂 Список VINів — <b>{total}</b> шт.{page_info}\nОберіть авто:",
        parse_mode="HTML",
        reply_markup=vin_list_kb(page_names, show_prev=show_prev, show_next=show_next),
    )


# ─────────────────── Main menu → All VINs ───────────────────

@router.message(F.text == BTN_ALL_VINS)
async def show_vin_list(message: Message, state: FSMContext) -> None:
    await _show_vin_list(message, state, message.chat.id)


# ─────────────────── VIN list navigation ───────────────────

@router.message(MenuState.vin_list)
async def vin_list_button(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    page: int = data.get("vin_page", 0)

    if message.text == BTN_BACK:
        await state.clear()
        await message.answer("Головне меню:", reply_markup=main_menu_kb())
        return

    if message.text == BTN_PAGE_NEXT:
        await _show_vin_list(message, state, message.chat.id, page=page + 1)
        return

    if message.text == BTN_PAGE_PREV:
        await _show_vin_list(message, state, message.chat.id, page=page - 1)
        return

    vin_id = data.get("vin_map", {}).get(message.text)
    if vin_id is None:
        return

    async with async_session_maker() as session:
        record = await crud.get_vin_by_id(session, vin_id, message.chat.id)

    if not record:
        await message.answer("VIN не знайдено.", reply_markup=main_menu_kb())
        await state.clear()
        return

    await state.set_state(MenuState.vin_detail)
    await state.update_data(current_vin_id=vin_id)
    await message.answer(
        format_status_message(record),
        parse_mode="HTML",
        reply_markup=vin_detail_kb(),
    )


# ─────────────────── VIN detail actions ───────────────────

@router.message(MenuState.vin_detail)
async def vin_detail_button(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    vin_id: int = data["current_vin_id"]

    if message.text == BTN_BACK:
        page = data.get("vin_page", 0)
        await _show_vin_list(message, state, message.chat.id, page=page)
        return

    if message.text == BTN_UPDATE:
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)
            if not record:
                await message.answer("VIN не знайдено.", reply_markup=main_menu_kb())
                await state.clear()
                return

            info = await fetch_vehicle_info(record.vin)
            if not info:
                await message.answer(
                    "❌ Не вдалося отримати статус. Спробуйте пізніше.",
                    reply_markup=vin_detail_kb(),
                )
                return

            updated = await crud.update_vin_status(
                session,
                vin_id,
                status=info["status"],
                status_date=info["status_date"],
                brand=info.get("brand"),
                model=info.get("model"),
                year=info.get("year"),
            )

        await message.answer(
            format_status_message(updated),
            parse_mode="HTML",
            reply_markup=vin_detail_kb(),
        )
        return

    if message.text == BTN_EDIT_VIN:
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)
        old_vin = record.vin if record else "?"
        await state.update_data(current_vin_id=vin_id)
        await state.set_state(EditVinState.waiting_new_vin)
        await message.answer(
            f"✏️ Поточний VIN: <code>{old_vin}</code>\n\n"
            "Введіть новий VIN номер (17 символів):",
            parse_mode="HTML",
            reply_markup=cancel_kb(),
        )
        return

    if message.text == BTN_DELETE:
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)
        display = record.display_name if record else "цей VIN"
        await state.set_state(MenuState.vin_delete_confirm)
        await message.answer(
            f"⚠️ Ви впевнені, що хочете видалити:\n\n🚗 <b>{display}</b>?",
            parse_mode="HTML",
            reply_markup=vin_delete_confirm_kb(),
        )
        return


# ─────────────────── Delete confirmation ───────────────────

@router.message(MenuState.vin_delete_confirm)
async def vin_delete_confirm_button(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    vin_id: int = data["current_vin_id"]

    if message.text == BTN_CONFIRM_DELETE:
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)
            display = record.display_name if record else "VIN"
            await crud.delete_vin(session, vin_id, message.chat.id)

        await message.answer(f"🗑️ <b>{display}</b> видалено.", parse_mode="HTML")
        await _show_vin_list(message, state, message.chat.id)
        return

    if message.text == BTN_CANCEL:
        # Go back to detail view
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)

        await state.set_state(MenuState.vin_detail)
        await message.answer(
            format_status_message(record) if record else "VIN не знайдено.",
            parse_mode="HTML",
            reply_markup=vin_detail_kb(),
        )
        return


# ─────────────────── Add VIN flow ───────────────────

@router.message(F.text == BTN_ADD_VIN)
async def add_vin_start(message: Message, state: FSMContext) -> None:
    await state.set_state(AddVinState.waiting_vin)
    await message.answer(
        "🔎 Введіть VIN номер автомобіля (17 символів):",
        reply_markup=cancel_kb(),
    )


@router.message(AddVinState.waiting_vin)
async def add_vin_received(message: Message, state: FSMContext) -> None:
    if message.text == BTN_CANCEL:
        await state.clear()
        await message.answer("Скасовано.", reply_markup=main_menu_kb())
        return

    vin = (message.text or "").strip().upper()

    if not is_valid_vin(vin):
        await message.answer(
            "⚠️ Невірний формат VIN. Має бути 17 символів (A–Z, 0–9, без I, O, Q).\n\n"
            "Спробуйте ще раз:"
        )
        return

    async with async_session_maker() as session:
        existing = await crud.get_vin_by_number(session, vin, message.chat.id)

    if existing:
        await state.clear()
        await message.answer(
            f"⚠️ VIN <code>{vin}</code> вже є у вашому списку.",
            parse_mode="HTML",
            reply_markup=main_menu_kb(),
        )
        return

    await message.answer("⏳ Шукаю інформацію…")

    info = await fetch_vehicle_info(vin)
    if not info:
        await state.clear()
        await message.answer(
            f"❌ Автомобіль <code>{vin}</code> не знайдено в системі.\n"
            "Перевірте номер або спробуйте пізніше.",
            parse_mode="HTML",
            reply_markup=main_menu_kb(),
        )
        return

    await state.update_data(vin_info=info)
    await state.set_state(AddVinState.confirming)

    preview = (
        f"✅ Знайдено:\n\n"
        f"🚗 <b>{info.get('brand', '')} {info.get('model', '')}</b> ({info.get('year', '—')})\n"
        f"VIN: <code>{vin}</code>\n\n"
        f"📦 {info.get('status', '—')}\n"
        f"📅 {info.get('status_date', '—')}\n\n"
        f"Додати до відстеження?"
    )
    await message.answer(preview, parse_mode="HTML", reply_markup=add_vin_confirm_kb())


@router.message(AddVinState.confirming)
async def add_vin_confirming(message: Message, state: FSMContext) -> None:
    if message.text == BTN_CONFIRM_ADD:
        data = await state.get_data()
        info: dict = data["vin_info"]

        async with async_session_maker() as session:
            record = await crud.create_vin(
                session,
                chat_id=message.chat.id,
                vin=info["vin"],
                brand=info.get("brand"),
                model=info.get("model"),
                year=info.get("year"),
                status=info.get("status"),
                status_date=info.get("status_date"),
            )

        await state.clear()
        await message.answer(
            f"✅ <b>{record.display_name}</b> додано до відстеження!",
            parse_mode="HTML",
            reply_markup=main_menu_kb(),
        )
        return

    if message.text == BTN_CANCEL:
        await state.clear()
        await message.answer("Скасовано.", reply_markup=main_menu_kb())
        return


# ─────────────────── Edit VIN flow ───────────────────

@router.message(EditVinState.waiting_new_vin)
async def edit_vin_received(message: Message, state: FSMContext) -> None:
    if message.text == BTN_CANCEL:
        data = await state.get_data()
        vin_id: int = data["current_vin_id"]
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)
        await state.set_state(MenuState.vin_detail)
        await message.answer(
            format_status_message(record) if record else "VIN не знайдено.",
            parse_mode="HTML",
            reply_markup=vin_detail_kb(),
        )
        return

    new_vin = (message.text or "").strip().upper()

    if not is_valid_vin(new_vin):
        await message.answer(
            "⚠️ Невірний формат VIN. Має бути 17 символів (A–Z, 0–9, без I, O, Q).\n\n"
            "Спробуйте ще раз:"
        )
        return

    data = await state.get_data()
    vin_id: int = data["current_vin_id"]

    async with async_session_maker() as session:
        existing = await crud.get_vin_by_number(session, new_vin, message.chat.id)

    if existing and existing.id != vin_id:
        await message.answer(
            f"⚠️ VIN <code>{new_vin}</code> вже є у вашому списку.",
            parse_mode="HTML",
        )
        return

    await message.answer("⏳ Шукаю інформацію…")

    info = await fetch_vehicle_info(new_vin)
    if not info:
        await message.answer(
            f"❌ Автомобіль <code>{new_vin}</code> не знайдено в системі.\n"
            "Перевірте номер або спробуйте ще раз:",
            parse_mode="HTML",
        )
        return

    await state.update_data(edit_vin_info=info)
    await state.set_state(EditVinState.confirming)

    preview = (
        f"✅ Знайдено:\n\n"
        f"🚗 <b>{info.get('brand', '')} {info.get('model', '')}</b> ({info.get('year', '—')})\n"
        f"VIN: <code>{new_vin}</code>\n\n"
        f"📦 {info.get('status', '—')}\n"
        f"📅 {info.get('status_date', '—')}\n\n"
        f"Замінити поточний VIN на цей?"
    )
    await message.answer(preview, parse_mode="HTML", reply_markup=add_vin_confirm_kb())


@router.message(EditVinState.confirming)
async def edit_vin_confirming(message: Message, state: FSMContext) -> None:
    if message.text == BTN_CONFIRM_ADD:
        data = await state.get_data()
        vin_id: int = data["current_vin_id"]
        info: dict = data["edit_vin_info"]

        async with async_session_maker() as session:
            updated = await crud.update_vin_number(
                session,
                vin_id=vin_id,
                chat_id=message.chat.id,
                new_vin=info["vin"],
                brand=info.get("brand"),
                model=info.get("model"),
                year=info.get("year"),
                status=info.get("status"),
                status_date=info.get("status_date"),
            )

        if not updated:
            await state.clear()
            await message.answer("❌ Не вдалося оновити VIN.", reply_markup=main_menu_kb())
            return

        await state.set_state(MenuState.vin_detail)
        await message.answer(
            f"✅ VIN оновлено!\n\n{format_status_message(updated)}",
            parse_mode="HTML",
            reply_markup=vin_detail_kb(),
        )
        return

    if message.text == BTN_CANCEL:
        data = await state.get_data()
        vin_id: int = data["current_vin_id"]
        async with async_session_maker() as session:
            record = await crud.get_vin_by_id(session, vin_id, message.chat.id)
        await state.set_state(MenuState.vin_detail)
        await message.answer(
            format_status_message(record) if record else "VIN не знайдено.",
            parse_mode="HTML",
            reply_markup=vin_detail_kb(),
        )
        return
