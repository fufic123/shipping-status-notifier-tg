from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

# ── Button texts (used as message text matchers in handlers) ──
BTN_ADD_VIN = "➕ Додати VIN"
BTN_ALL_VINS = "🚗 Всі VINи"
BTN_SETTINGS = "⚙️ Налаштування"
BTN_BACK = "🔙 Назад"
BTN_UPDATE = "🔄 Оновити статус"
BTN_DELETE = "🗑️ Видалити"
BTN_CONFIRM_DELETE = "✅ Так, видалити"
BTN_CANCEL = "❌ Скасувати"
BTN_CONFIRM_ADD = "✅ Підтвердити"
BTN_EDIT_VIN = "✏️ Змінити VIN"
BTN_NOTIF = "🔔 Сповіщення"
BTN_SET_MORNING = "⏰ Змінити час ранку"
BTN_SET_EVENING = "🌙 Змінити час вечора"
BTN_PAGE_PREV = "⬅️"
BTN_PAGE_NEXT = "➡️"


def _kb(*rows: list[str], **kwargs) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t) for t in row] for row in rows],
        resize_keyboard=True,
        **kwargs,
    )


def main_menu_kb() -> ReplyKeyboardMarkup:
    return _kb(
        [BTN_ADD_VIN, BTN_ALL_VINS],
        [BTN_SETTINGS],
    )


def vin_list_kb(
    names: list[str],
    show_prev: bool = False,
    show_next: bool = False,
) -> ReplyKeyboardMarkup:
    rows = [[name] for name in names]
    nav = []
    if show_prev:
        nav.append(BTN_PAGE_PREV)
    if show_next:
        nav.append(BTN_PAGE_NEXT)
    if nav:
        rows.append(nav)
    rows.append([BTN_BACK])
    return _kb(*rows)


def vin_detail_kb() -> ReplyKeyboardMarkup:
    return _kb(
        [BTN_UPDATE, BTN_EDIT_VIN],
        [BTN_DELETE],
        [BTN_BACK],
    )


def vin_delete_confirm_kb() -> ReplyKeyboardMarkup:
    return _kb(
        [BTN_CONFIRM_DELETE],
        [BTN_CANCEL],
    )


def add_vin_confirm_kb() -> ReplyKeyboardMarkup:
    return _kb([BTN_CONFIRM_ADD, BTN_CANCEL])


def cancel_kb() -> ReplyKeyboardMarkup:
    return _kb([BTN_CANCEL])


def settings_kb() -> ReplyKeyboardMarkup:
    return _kb(
        [BTN_NOTIF],
        [BTN_SET_MORNING, BTN_SET_EVENING],
        [BTN_BACK],
    )
