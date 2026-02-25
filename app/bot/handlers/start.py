from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.bot.keyboards.main_menu import main_menu_kb

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "👋 Вітаю! Це бот для відстеження VIN номерів.\n\n"
        "Оберіть дію в меню нижче:",
        reply_markup=main_menu_kb(),
    )
