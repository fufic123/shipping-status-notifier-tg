import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import crud
from app.database.models import VinRecord


@pytest.mark.asyncio
async def test_create_and_get_vin(db_session: AsyncSession):
    record = await crud.create_vin(
        db_session,
        chat_id=123,
        vin="3VV3B7AXXLM019458",
        brand="VOLKSWAGEN",
        model="TIGUAN",
        year=2020,
        status="In container",
        status_date="15.01.2026",
    )
    assert record.id is not None
    assert record.vin == "3VV3B7AXXLM019458"
    assert record.brand == "VOLKSWAGEN"

    fetched = await crud.get_vin_by_id(db_session, record.id, chat_id=123)
    assert fetched is not None
    assert fetched.vin == "3VV3B7AXXLM019458"


@pytest.mark.asyncio
async def test_get_vin_by_number(db_session: AsyncSession):
    await crud.create_vin(db_session, chat_id=42, vin="3VV3B7AXXLM019458", brand="VW", model="Golf")

    found = await crud.get_vin_by_number(db_session, "3vv3b7axxlm019458", chat_id=42)
    assert found is not None
    assert found.vin == "3VV3B7AXXLM019458"

    not_found = await crud.get_vin_by_number(db_session, "3VV3B7AXXLM019458", chat_id=99)
    assert not_found is None


@pytest.mark.asyncio
async def test_get_all_vins(db_session: AsyncSession):
    await crud.create_vin(db_session, chat_id=1, vin="3VV3B7AXXLM019458")
    await crud.create_vin(db_session, chat_id=1, vin="1HGBH41JXMN109186")
    await crud.create_vin(db_session, chat_id=2, vin="WBAFA51080LH05345")

    vins_chat1 = await crud.get_all_vins(db_session, chat_id=1)
    assert len(vins_chat1) == 2

    vins_chat2 = await crud.get_all_vins(db_session, chat_id=2)
    assert len(vins_chat2) == 1


@pytest.mark.asyncio
async def test_update_vin_status(db_session: AsyncSession):
    record = await crud.create_vin(
        db_session, chat_id=1, vin="3VV3B7AXXLM019458", status="Created"
    )

    updated = await crud.update_vin_status(
        db_session,
        record.id,
        status="In container",
        status_date="15.01.2026",
    )
    assert updated.status == "In container"
    assert updated.status_date == "15.01.2026"
    assert updated.last_updated is not None


@pytest.mark.asyncio
async def test_delete_vin(db_session: AsyncSession):
    record = await crud.create_vin(db_session, chat_id=1, vin="3VV3B7AXXLM019458")

    deleted = await crud.delete_vin(db_session, record.id, chat_id=1)
    assert deleted is True

    remaining = await crud.get_all_vins(db_session, chat_id=1)
    assert len(remaining) == 0

    # Delete non-existing
    deleted_again = await crud.delete_vin(db_session, record.id, chat_id=1)
    assert deleted_again is False


@pytest.mark.asyncio
async def test_delete_vin_wrong_chat(db_session: AsyncSession):
    record = await crud.create_vin(db_session, chat_id=1, vin="3VV3B7AXXLM019458")
    deleted = await crud.delete_vin(db_session, record.id, chat_id=999)
    assert deleted is False


@pytest.mark.asyncio
async def test_get_settings_creates_defaults(db_session: AsyncSession):
    s = await crud.get_settings(db_session, chat_id=777)
    assert s.morning_hour == 8
    assert s.evening_hour == 20
    assert s.notifications_enabled is True

    # Calling again returns same record
    s2 = await crud.get_settings(db_session, chat_id=777)
    assert s2.id == s.id


@pytest.mark.asyncio
async def test_update_settings(db_session: AsyncSession):
    await crud.get_settings(db_session, chat_id=1)
    s = await crud.update_settings(
        db_session, chat_id=1, morning_hour=9, evening_hour=21, notifications_enabled=False
    )
    assert s.morning_hour == 9
    assert s.evening_hour == 21
    assert s.notifications_enabled is False


@pytest.mark.asyncio
async def test_vin_display_name():
    record = VinRecord(vin="3VV3B7AXXLM019458", brand="VOLKSWAGEN", model="TIGUAN", year=2020)
    assert record.display_name == "VOLKSWAGEN TIGUAN (2020)"

    record_no_year = VinRecord(vin="3VV3B7AXXLM019458", brand="VOLKSWAGEN", model="TIGUAN")
    assert record_no_year.display_name == "VOLKSWAGEN TIGUAN"

    record_minimal = VinRecord(vin="3VV3B7AXXLM019458")
    assert record_minimal.display_name == "3VV3B7AXXLM019458"
