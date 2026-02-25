from aiogram.fsm.state import State, StatesGroup


class MenuState(StatesGroup):
    vin_list = State()
    vin_detail = State()
    vin_delete_confirm = State()
    settings = State()


class AddVinState(StatesGroup):
    waiting_vin = State()
    confirming = State()


class EditVinState(StatesGroup):
    waiting_new_vin = State()
    confirming = State()


class SettingsState(StatesGroup):
    waiting_morning_hour = State()
    waiting_evening_hour = State()
