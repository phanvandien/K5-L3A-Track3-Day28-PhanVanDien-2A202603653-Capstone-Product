"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}   # từ đệm. "không" KHÔNG ở đây: sau "đê hát" nó là số 0
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN = "đê hát"


def _spoken_mentions(transcript: str) -> list[tuple[int, str | None, str]]:
    """Mỗi lần khách đọc "đê hát ..." -> (vị trí, mã hoặc None nếu đọc dở, đoạn bằng chứng)."""
    low = transcript.lower()
    found = []
    pos = low.find(_SPOKEN)
    while pos >= 0:
        start = pos + len(_SPOKEN)
        digits: list[str] = []
        end = start
        for m in re.finditer(r"[^\s,.!?]+", low[start:]):
            tok = m.group(0)
            if tok in WORD2DIGIT:              # xét CHỮ SỐ trước từ đệm: "không" ở đây là 0
                digits.append(WORD2DIGIT[tok])
            elif tok in FILLERS:
                pass
            else:
                break
            end = start + m.end()
            if len(digits) == 3:
                break
        oid = "DH-" + "".join(digits) if len(digits) == 3 else None   # thiếu số: không tự điền
        found.append((pos, oid, transcript[pos:end]))
        pos = low.find(_SPOKEN, start)
    return found


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Khách có thể tự sửa trong cùng câu ("DH-459, à không phải, là DH407"): lấy mã nói SAU CÙNG.
    Lần nhắc sau cùng mà đọc dở thì không đoán, hỏi lại.
    """
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    mentions = [(m.start(), f"DH-{m.group(2)}", m.group(0), 0.95) for m in _WRITTEN.finditer(transcript)]
    mentions += [(p, oid, ev, 0.8) for p, oid, ev in _spoken_mentions(transcript)]
    if not mentions:
        return out
    _, oid, evidence, conf = max(mentions, key=lambda x: x[0])
    if oid is None:
        return out
    out.update(order_id=oid, confidence=conf, evidence=evidence, ask_back=False)
    return out
