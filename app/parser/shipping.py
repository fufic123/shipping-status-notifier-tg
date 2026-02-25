import re
from datetime import datetime
from typing import Optional

import aiohttp

BASE_URL = "https://shipping.lubeavto.com.ua/api/Data/Get"

# Status map based on vehicleInRoadStatus enum from API
STATUS_MAP: dict[int, str] = {
    0: "Created",
    1: "Picked up from USA",
    2: "At warehouse",
    3: "In container",
    4: "Delivered",
}


def is_valid_vin(vin: str) -> bool:
    """VIN: 17 chars, no I/O/Q."""
    return bool(re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", vin.upper()))


def _parse_date(raw: Optional[str]) -> Optional[str]:
    """Parse ISO datetime string → DD.MM.YYYY."""
    if not raw:
        return None
    try:
        # Strip fractional seconds if present
        clean = raw.split(".")[0].rstrip("Z")
        dt = datetime.fromisoformat(clean)
        return dt.strftime("%d.%m.%Y")
    except (ValueError, AttributeError):
        return None


def _resolve_status(data: dict) -> tuple[str, Optional[str]]:
    """Return (status_text, status_date) from API response."""
    history = data.get("statusHistory") or []
    if history:
        latest = max(history, key=lambda h: h.get("id", 0))
        code = latest.get("status", 0)
        date_str = _parse_date(latest.get("createdAt"))
    else:
        code = data.get("vehicleInRoadStatus", 0)
        date_str = _parse_date(data.get("pickupDate"))

    status_text = STATUS_MAP.get(code, f"Status {code}")
    return status_text, date_str


async def fetch_vehicle_info(vin: str) -> Optional[dict]:
    """
    Fetch vehicle info from lubeavto API.

    Returns dict with keys:
        vin, brand, model, year, status, status_date
    or None if the vehicle is not found / network error.
    """
    url = f"{BASE_URL}/{vin.upper()}"
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15)
        ) as session:
            async with session.get(url) as resp:
                if resp.status == 404:
                    return None
                if resp.status != 200:
                    return None
                data: dict = await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError):
        return None

    if not data or not isinstance(data, dict):
        return None

    status_text, status_date = _resolve_status(data)

    return {
        "vin": data.get("vin") or vin.upper(),
        "brand": (data.get("mark") or "").upper() or None,
        "model": data.get("model") or None,
        "year": data.get("year") or None,
        "status": status_text,
        "status_date": status_date,
    }


def format_status_message(record, *, show_vin: bool = True) -> str:
    """Format a VIN status message for Telegram (MarkdownV2-safe HTML)."""
    lines: list[str] = []
    title = record.display_name if hasattr(record, "display_name") else record.get("vin", "")
    lines.append(f"🚗 <b>{title}</b>")
    if show_vin:
        lines.append(f"VIN: <code>{record.vin if hasattr(record, 'vin') else record.get('vin', '')}</code>")

    status = record.status if hasattr(record, "status") else record.get("status")
    status_date = record.status_date if hasattr(record, "status_date") else record.get("status_date")

    if status:
        lines.append(f"\n📦 {status}")
    if status_date:
        lines.append(f"📅 {status_date}")

    last_updated = record.last_updated if hasattr(record, "last_updated") else None
    if last_updated:
        ts = last_updated.strftime("%d.%m.%Y %H:%M")
        lines.append(f"\n🕐 Checked: {ts} UTC")

    return "\n".join(lines)
