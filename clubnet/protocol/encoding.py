"""Message encoding and serialization"""

import json
from typing import Any

from .messages import ClubNetMessage


def encode_message(msg: ClubNetMessage) -> bytes:
    return json.dumps(msg.to_dict()).encode("utf-8")


def decode_message(data: bytes) -> ClubNetMessage:
    return ClubNetMessage.from_dict(json.loads(data.decode("utf-8")))


def encode_payload(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload).encode("utf-8")


def decode_payload(data: bytes) -> dict[str, Any]:
    return json.loads(data.decode("utf-8"))
