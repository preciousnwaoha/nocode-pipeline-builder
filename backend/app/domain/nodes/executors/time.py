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


class TimeExecutor(BaseNodeExecutor):
    """Returns the current time formatted according to the node's config."""

    async def execute(self, ctx: NodeExecutionContext) -> Dict[str, Any]:
        tz_key = ctx.resolved_inputs.get("timezone", "UTC")
        fmt = ctx.resolved_inputs.get("format", "ISO")

        tz_name = _TIMEZONE_MAP.get(tz_key, tz_key)
        try:
            tz = ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            tz = timezone.utc

        now = datetime.now(tz)

        if fmt == "MM/DD/YYYY":
            formatted = now.strftime("%m/%d/%Y")
        elif fmt == "DD/MM/YYYY":
            formatted = now.strftime("%d/%m/%Y")
        elif fmt == "YYYY-MM-DD":
            formatted = now.strftime("%Y-%m-%d")
        elif fmt == "timestamp":
            formatted = str(int(now.timestamp()))
        elif fmt == "human":
            formatted = now.strftime("%B %d, %Y %I:%M %p %Z")
        else:  # ISO (default)
            formatted = now.isoformat()

        return {"now": formatted}
