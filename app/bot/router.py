from aiogram import Router

from app.bot.handlers import settings, start, vin_crud

main_router = Router()
main_router.include_router(start.router)
main_router.include_router(vin_crud.router)
main_router.include_router(settings.router)
