from __future__ import annotations

from collections.abc import Callable
from typing import Any


def decode_waist(payload: bytes, decoder: Callable[[bytes], Any] | None = None) -> dict:
    if decoder is None:
        return {"decode_status": "unavailable", "reason": "official a2_aimdk decoder not loaded"}
    try:
        value = decoder(payload)
    except Exception as exc:
        return {"decode_status": "failed", "error": str(exc)}
    return {"decode_status": "decoded", "value": value}
