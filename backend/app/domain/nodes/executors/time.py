from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.execution.context import NodeExecutionContext
from app.domain.nodes.base import BaseNodeExecutor


_TIMEZONE_MAP = {
    "UTC": "UTC",
    "EST": "America/New_York",
    "PST": "America/Los_Angeles",
    "CST": "America/Chicago",
    "MST": "America/Denver",
    "GMT": "Etc/GMT",
    "CET": "Europe/Paris",
    "JST": "Asia/Tokyo",
    "IST": "Asia/Kolkata",
}


def _resolve_tz(tz_key: str) -> ZoneInfo:
    tz_name = _TIMEZONE_MAP.get(tz_key, tz_key)
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return timezone.utc  # type: ignore[return-value]


def _format_dt(dt: datetime, fmt: str) -> str:
    if fmt == "MM/DD/YYYY":
        return dt.strftime("%m/%d/%Y")
    if fmt == "DD/MM/YYYY":
        return dt.strftime("%d/%m/%Y")
    if fmt == "YYYY-MM-DD":
        return dt.strftime("%Y-%m-%d")
    if fmt == "timestamp":
        return str(int(dt.timestamp()))
    if fmt == "human":
        return dt.strftime("%B %d, %Y %I:%M %p %Z")
    return dt.isoformat()  # ISO (default)


def _parse_manual_time(time_str: str, tz: Any) -> datetime:
    """
    Parse a user-supplied date/time string and attach the given timezone.

    Tries ISO 8601 first (handles 2024-01-15, 2024-01-15T14:30:00,
    2024-01-15 14:30:00, and timezone-aware variants), then falls back
    to MM/DD/YYYY and DD/MM/YYYY.

    Raises ValueError with a human-readable message on failure.
    """
    s = time_str.strip()

    # datetime.fromisoformat covers most ISO 8601 cases (Python 3.7+)
    try:
        dt = datetime.fromisoformat(s)
        return dt.replace(tzinfo=tz) if dt.tzinfo is None else dt.astimezone(tz)
    except ValueError:
        pass

    for fmt in ("%m/%d/%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=tz)
        except ValueError:
            continue

    raise ValueError(
        f"Cannot parse '{s}' as a date/time. "
        "Accepted formats: ISO 8601 (e.g. 2024-01-15T14:30:00), MM/DD/YYYY, DD/MM/YYYY."
    )


class TimeExecutor(BaseNodeExecutor):
    """
    Returns time formatted according to the node's config.

    mode="now"    (default / backward-compatible): current time in the given timezone.
    mode="manual": parses manualTime, applies timezone and format.
    """

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        tz_key = ctx.resolved_inputs.get("timezone", "UTC")
        fmt    = ctx.resolved_inputs.get("format", "ISO")
        mode   = ctx.resolved_inputs.get("mode") or "now"

        tz = _resolve_tz(tz_key)

        if mode == "manual":
            manual_str = (ctx.resolved_inputs.get("manualTime") or "").strip()
            if not manual_str:
                raise ValueError(
                    "Time node: 'manualTime' is required when mode is 'manual'."
                )
            dt = _parse_manual_time(manual_str, tz)
        elif mode == "now":
            dt = datetime.now(tz)
        else:
            raise ValueError(
                f"Time node: unknown mode '{mode}'. Valid values: 'now', 'manual'."
            )

        return {"now": _format_dt(dt, fmt)}
