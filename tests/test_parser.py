import json

import pytest
from aioresponses import aioresponses

from app.parser.shipping import (
    _parse_date,
    _resolve_status,
    fetch_vehicle_info,
    is_valid_vin,
)
from tests.conftest import SAMPLE_API_RESPONSE


# ──────────────────────── VIN validation ────────────────────────

@pytest.mark.parametrize("vin,expected", [
    ("3VV3B7AXXLM019458", True),
    ("1HGBH41JXMN109186", True),
    ("WBAFA51080LH05345", True),
    ("3VV3B7AXXLM01945",  False),   # 16 chars
    ("3VV3B7AXXLM019458X", False),  # 18 chars
    ("3VV3B7AXXLM01945O", False),   # contains O
    ("3VV3B7AXXLM01945I", False),   # contains I
    ("3VV3B7AXXLM01945Q", False),   # contains Q
    ("",                  False),
])
def test_is_valid_vin(vin, expected):
    assert is_valid_vin(vin) == expected


# ──────────────────────── Date parsing ────────────────────────

@pytest.mark.parametrize("raw,expected", [
    ("2026-01-15T16:56:57.1847349", "15.01.2026"),
    ("2026-01-08T00:08:28.570831",  "08.01.2026"),
    ("2026-01-06T17:25:43",          "06.01.2026"),
    (None,                            None),
    ("",                              None),
    ("garbage",                       None),
])
def test_parse_date(raw, expected):
    assert _parse_date(raw) == expected


# ──────────────────────── Status resolution ────────────────────────

def test_resolve_status_uses_latest_history():
    data = {
        "vehicleInRoadStatus": 0,
        "statusHistory": [
            {"id": 1, "status": 0, "createdAt": "2026-01-06T17:25:43"},
            {"id": 4, "status": 3, "createdAt": "2026-01-15T16:56:57.1847349"},
            {"id": 2, "status": 1, "createdAt": "2026-01-08T00:08:28"},
        ],
    }
    status, date = _resolve_status(data)
    assert status == "In container"
    assert date == "15.01.2026"


def test_resolve_status_fallback_to_field():
    data = {"vehicleInRoadStatus": 4, "pickupDate": "2026-01-08T00:08:28", "statusHistory": []}
    status, date = _resolve_status(data)
    assert status == "Delivered"
    assert date == "08.01.2026"


def test_resolve_status_unknown_code():
    data = {"vehicleInRoadStatus": 99, "statusHistory": []}
    status, _ = _resolve_status(data)
    assert "99" in status


# ──────────────────────── fetch_vehicle_info ────────────────────────

@pytest.mark.asyncio
async def test_fetch_vehicle_info_success():
    with aioresponses() as mock:
        mock.get(
            "https://shipping.lubeavto.com.ua/api/Data/Get/3VV3B7AXXLM019458",
            payload=SAMPLE_API_RESPONSE,
        )
        result = await fetch_vehicle_info("3VV3B7AXXLM019458")

    assert result is not None
    assert result["vin"] == "3VV3B7AXXLM019458"
    assert result["brand"] == "VOLKSWAGEN"
    assert result["model"] == "TIGUAN"
    assert result["year"] == 2020
    assert result["status"] == "In container"
    assert result["status_date"] == "15.01.2026"


@pytest.mark.asyncio
async def test_fetch_vehicle_info_lowercase_vin():
    """VIN should be uppercased before querying."""
    with aioresponses() as mock:
        mock.get(
            "https://shipping.lubeavto.com.ua/api/Data/Get/3VV3B7AXXLM019458",
            payload=SAMPLE_API_RESPONSE,
        )
        result = await fetch_vehicle_info("3vv3b7axxlm019458")

    assert result is not None


@pytest.mark.asyncio
async def test_fetch_vehicle_info_404():
    with aioresponses() as mock:
        mock.get(
            "https://shipping.lubeavto.com.ua/api/Data/Get/NOTEXISTINGVIN17",
            status=404,
        )
        result = await fetch_vehicle_info("NOTEXISTINGVIN17")

    assert result is None


@pytest.mark.asyncio
async def test_fetch_vehicle_info_server_error():
    with aioresponses() as mock:
        mock.get(
            "https://shipping.lubeavto.com.ua/api/Data/Get/3VV3B7AXXLM019458",
            status=500,
        )
        result = await fetch_vehicle_info("3VV3B7AXXLM019458")

    assert result is None


@pytest.mark.asyncio
async def test_fetch_vehicle_info_empty_history():
    data = dict(SAMPLE_API_RESPONSE)
    data["statusHistory"] = []
    data["vehicleInRoadStatus"] = 1

    with aioresponses() as mock:
        mock.get(
            "https://shipping.lubeavto.com.ua/api/Data/Get/3VV3B7AXXLM019458",
            payload=data,
        )
        result = await fetch_vehicle_info("3VV3B7AXXLM019458")

    assert result is not None
    assert result["status"] == "Picked up from USA"
