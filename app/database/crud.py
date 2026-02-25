from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import BotSettings, VinRecord


# ---------- VIN CRUD ----------

async def get_vin_by_id(session: AsyncSession, vin_id: int, chat_id: int) -> Optional[VinRecord]:
    result = await session.execute(
        select(VinRecord).where(VinRecord.id == vin_id, VinRecord.chat_id == chat_id)
    )
    return result.scalar_one_or_none()


async def get_vin_by_number(session: AsyncSession, vin: str, chat_id: int) -> Optional[VinRecord]:
    result = await session.execute(
        select(VinRecord).where(VinRecord.vin == vin.upper(), VinRecord.chat_id == chat_id)
    )
    return result.scalar_one_or_none()


async def get_all_vins(session: AsyncSession, chat_id: int) -> list[VinRecord]:
    result = await session.execute(
        select(VinRecord).where(VinRecord.chat_id == chat_id).order_by(VinRecord.created_at)
    )
    return list(result.scalars().all())


async def get_all_vins_all_chats(session: AsyncSession) -> list[VinRecord]:
    result = await session.execute(select(VinRecord).order_by(VinRecord.chat_id))
    return list(result.scalars().all())


async def create_vin(
    session: AsyncSession,
    chat_id: int,
    vin: str,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
    status: Optional[str] = None,
    status_date: Optional[str] = None,
) -> VinRecord:
    record = VinRecord(
        vin=vin.upper(),
        chat_id=chat_id,
        brand=brand,
        model=model,
        year=year,
        status=status,
        status_date=status_date,
        last_updated=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return record


async def update_vin_status(
    session: AsyncSession,
    vin_id: int,
    status: Optional[str],
    status_date: Optional[str],
    brand: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
) -> Optional[VinRecord]:
    result = await session.execute(select(VinRecord).where(VinRecord.id == vin_id))
    record = result.scalar_one_or_none()
    if not record:
        return None
    record.status = status
    record.status_date = status_date
    record.last_updated = datetime.now(UTC)
    if brand:
        record.brand = brand
    if model:
        record.model = model
    if year:
        record.year = year
    await session.commit()
    await session.refresh(record)
    return record


async def update_vin_number(
    session: AsyncSession,
    vin_id: int,
    chat_id: int,
    new_vin: str,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    year: Optional[int] = None,
    status: Optional[str] = None,
    status_date: Optional[str] = None,
) -> Optional[VinRecord]:
    result = await session.execute(
        select(VinRecord).where(VinRecord.id == vin_id, VinRecord.chat_id == chat_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        return None
    record.vin = new_vin.upper()
    record.brand = brand
    record.model = model
    record.year = year
    record.status = status
    record.status_date = status_date
    record.last_updated = datetime.now(UTC)
    await session.commit()
    await session.refresh(record)
    return record


async def delete_vin(session: AsyncSession, vin_id: int, chat_id: int) -> bool:
    result = await session.execute(
        select(VinRecord).where(VinRecord.id == vin_id, VinRecord.chat_id == chat_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        return False
    session.delete(record)
    await session.commit()
    return True


# ---------- Settings CRUD ----------

async def get_settings(session: AsyncSession, chat_id: int) -> BotSettings:
    result = await session.execute(
        select(BotSettings).where(BotSettings.chat_id == chat_id)
    )
    settings = result.scalar_one_or_none()
    if not settings:
        settings = BotSettings(chat_id=chat_id)
        session.add(settings)
        await session.commit()
        await session.refresh(settings)
    return settings


async def update_settings(
    session: AsyncSession,
    chat_id: int,
    morning_hour: Optional[int] = None,
    evening_hour: Optional[int] = None,
    notifications_enabled: Optional[bool] = None,
) -> BotSettings:
    s = await get_settings(session, chat_id)
    if morning_hour is not None:
        s.morning_hour = morning_hour
    if evening_hour is not None:
        s.evening_hour = evening_hour
    if notifications_enabled is not None:
        s.notifications_enabled = notifications_enabled
    await session.commit()
    await session.refresh(s)
    return s


async def get_all_settings(session: AsyncSession) -> list[BotSettings]:
    result = await session.execute(select(BotSettings))
    return list(result.scalars().all())
