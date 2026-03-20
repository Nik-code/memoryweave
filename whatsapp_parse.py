"""Parse WhatsApp-exported .txt chat files (no network / no Baileys)."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class WhatsAppTxtParser:
    """Line-based parser for standard WhatsApp `_chat.txt` exports."""

    def __init__(self) -> None:
        self._msg = re.compile(
            r"^[\u200e\u200f]*\[(\d{1,2}/\d{1,2}/\d{4}),\s"
            r"(\d{1,2}:\d{2}(?::\d{2})?\s?(?:AM|PM)?)\]\s([^:]+):\s(.+)",
            re.UNICODE,
        )
        self._sys = re.compile(
            r"^[\u200e\u200f]*\[(\d{1,2}/\d{1,2}/\d{4}),\s"
            r"(\d{1,2}:\d{2}(?::\d{2})?\s?(?:AM|PM)?)\]\s(.+)",
            re.UNICODE,
        )

    @staticmethod
    def _clean(s: str) -> str:
        return re.sub(r"[\u200e\u200f\u202a-\u202e]", "", s).strip()

    def _ts_iso(self, date_s: str, time_s: str) -> Optional[str]:
        time_s = time_s.strip()
        try:
            if "AM" in time_s or "PM" in time_s:
                if time_s.count(":") == 1:
                    time_s = time_s.replace(" AM", ":00 AM").replace(
                        " PM", ":00 PM"
                    )
                dt = datetime.strptime(
                    f"{date_s} {time_s}", "%d/%m/%Y %I:%M:%S %p"
                )
            else:
                if time_s.count(":") == 1:
                    time_s += ":00"
                dt = datetime.strptime(f"{date_s} {time_s}", "%d/%m/%Y %H:%M:%S")
            return dt.isoformat()
        except ValueError:
            return None

    @staticmethod
    def _classify(text: str) -> str:
        t = text.lower()
        if "omitted" in t or "deleted" in t:
            return "media_or_deleted"
        if any(x in t for x in ("added", "left", "removed", "created group")):
            return "system"
        return "text"

    def parse_file(self, path: Path) -> List[Dict[str, Any]]:
        """
        Parse a UTF-8 WhatsApp export into message dicts.

        Args:
            path: Path to `_chat.txt` or similar.

        Returns:
            List of dicts with keys: ts, sender, body, msg_type, is_system.
        """
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        out: List[Dict[str, Any]] = []
        continuation = ""
        for raw in lines:
            line = raw.strip()
            m = self._msg.match(line) if line else None
            if m:
                if continuation and out:
                    out[-1]["body"] = (
                        out[-1]["body"] + " " + continuation
                    ).strip()
                    continuation = ""
                date_s, time_s, sender, body = m.groups()
                body = self._clean(body)
                sender = self._clean(sender) or "Unknown"
                ts = self._ts_iso(date_s, time_s)
                if not ts:
                    continue
                out.append(
                    {
                        "ts": ts,
                        "sender": sender,
                        "body": body,
                        "msg_type": self._classify(body),
                        "is_system": False,
                    }
                )
                continue
            s = self._sys.match(line) if line else None
            if s:
                if continuation and out:
                    out[-1]["body"] = (
                        out[-1]["body"] + " " + continuation
                    ).strip()
                    continuation = ""
                date_s, time_s, body = s.groups()
                body = self._clean(body)
                ts = self._ts_iso(date_s, time_s)
                if not ts:
                    continue
                out.append(
                    {
                        "ts": ts,
                        "sender": "SYSTEM",
                        "body": body,
                        "msg_type": self._classify(body),
                        "is_system": True,
                    }
                )
                continue
            if line:
                continuation = (continuation + " " + line).strip()
        if continuation and out:
            out[-1]["body"] = (out[-1]["body"] + " " + continuation).strip()
        return out
