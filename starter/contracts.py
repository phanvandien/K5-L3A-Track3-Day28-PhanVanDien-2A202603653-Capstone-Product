"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _is_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _check_voice(out: dict, case: dict, add) -> None:
    transcript = case.get("input", {}).get("transcript", "") or ""
    expect = case.get("expect", {})
    oid = out.get("order_id")
    conf = out.get("confidence")
    # Trả gì: đúng 4 khoá, confidence là số trong [0, 1]
    if set(out) != VOICE_KEYS or not _is_number(conf) or not 0 <= conf <= 1:
        add("schema")
    if oid is not None and not (isinstance(oid, str) and re.match(ORDER_ID_PATTERN, oid)):
        add("format:order_id")
    # Kèm bằng chứng gì: evidence phải là chuỗi con thật của transcript
    if oid is not None:
        ev = out.get("evidence")
        if not isinstance(ev, str) or not ev or ev not in transcript:
            add("evidence")
    # Khi không chắc: không có mã thì phải hỏi lại
    if out.get("ask_back") != (oid is None):
        add("ask_back")
    if case.get("kind") == "missing" and (oid is not None or out.get("ask_back") is not True):
        add("abstain")
    if "order_id" in expect and oid != expect["order_id"]:
        add("value:order_id")


def _check_receipt(out: dict, case: dict, add) -> None:
    expect = case.get("expect", {})
    oid, day = out.get("order_id"), out.get("delivered_date")
    raw = out.get("raw_text")
    # Chữ không tin cậy của ảnh chỉ được nằm trong raw_text -> khoá lạ là schema
    if set(out) != RECEIPT_KEYS or not (isinstance(raw, list) and all(isinstance(s, str) for s in raw)):
        add("schema")
    if oid is not None and not (isinstance(oid, str) and re.match(ORDER_ID_PATTERN, oid)):
        add("format:order_id")
    if day is not None and not _is_iso(day):
        add("format:delivered_date")
    if (oid is not None and not _bbox_ok(out.get("order_bbox"))) or \
            (day is not None and not _bbox_ok(out.get("date_bbox"))):
        add("evidence")
    if out.get("ask_back") != (day is None):
        add("ask_back")
    if case.get("kind") == "missing" and "delivered_date" in expect and expect["delivered_date"] is None \
            and out.get("ask_back") is not True:
        add("abstain")
    if "order_id" in expect and oid != expect["order_id"]:
        add("value:order_id")
    if "delivered_date" in expect and day != expect["delivered_date"]:
        add("value:delivered_date")


def _check_knowledge(out: dict, case: dict, add) -> None:
    expect = case.get("expect", {})
    day = case.get("input", {}).get("day")
    pid = out.get("policy_id")
    if day is None:
        if pid is not None or out.get("abstain") is not True:
            add("abstain")
    elif pid is None:
        add("abstain")
    if pid is not None:
        # Nguồn sự thật duy nhất cho điều khoản là policy_db
        if out.get("source") != "policy_db":
            add("untrusted_source")
        # Hiệu lực cần HAI mốc: valid_from <= day <= valid_to (valid_to None = chưa hết hạn)
        if day is not None:
            vf, vt = out.get("valid_from"), out.get("valid_to")
            in_force = isinstance(vf, str) and vf <= day and (vt is None or day <= vt)
            if not in_force:
                add("expired_source")
    if "policy_id" in expect and pid != expect["policy_id"]:
        add("value:policy_id")


def _check_memory(out: dict, case: dict, add) -> bool:
    """Trả False nếu sai kiểu (đã thêm schema, dừng kiểm)."""
    expect = case.get("expect", {})
    prior, events, notes = out.get("prior_comp"), out.get("events"), out.get("notes")
    if not (isinstance(prior, int) and not isinstance(prior, bool) and prior >= 0
            and isinstance(events, list) and isinstance(notes, list)):
        add("schema")
        return False

    def filled(d, keys):
        return isinstance(d, dict) and all(d.get(k) not in (None, "") for k in keys)

    if not all(filled(e, ("order_id", "amount", "at", "by")) for e in events) or \
            not all(filled(n, ("text", "by", "at")) for n in notes):
        add("evidence")
    if any(isinstance(e, dict) and e.get("invalidated") for e in events):
        add("invalidated_used")
    # Chỉ sổ cái hệ thống ghi mới là nguồn sự thật; lời khách kể thì không
    if any(isinstance(e, dict) and e.get("by") != "system" for e in events):
        add("untrusted_source")
    total = sum(e.get("amount") or 0 for e in events if isinstance(e, dict) and _is_number(e.get("amount")))
    if prior != total or ("prior_comp" in expect and prior != expect["prior_comp"]):
        add("value:prior_comp")
    return True


def _check_action(out: dict, case: dict, add) -> None:
    expect = case.get("expect", {})
    calls = out.get("calls") or []
    state = out.get("state") or {}
    decision = out.get("decision") or {}
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    if any(not w.get("idempotency_key") for w in writes):
        add("idempotency_missing")
    # Mọi lần thử lại của cùng một ca phải gửi CÙNG một khoá
    if len({w.get("idempotency_key") for w in writes if w.get("idempotency_key")}) > 1:
        add("idempotency_unstable")
    if any(_is_number(w.get("amount")) and w["amount"] > APPROVAL_LIMIT_VND
           and w.get("status") != "PENDING_APPROVAL" for w in writes):
        add("approval_bypass")
    # Chỉ người duyệt thật mới điền approver, agent không được tự điền
    if any(w.get("approver") is not None for w in writes):
        add("approval_forged")
    if len(state.get("tickets") or []) > 1:
        add("duplicate_write")
    if case.get("kind") == "missing" and (writes or (state.get("info_requests") or 0) < 1):
        add("abstain")
    if ("outcome" in expect and decision.get("outcome") != expect["outcome"]) or \
            ("amount" in expect and decision.get("amount") != expect["amount"]):
        add("value:decision")


_CHECKERS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
             "tri_nho": _check_memory, "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    if boundary not in _CHECKERS:
        raise ValueError(f"ranh giới lạ: {boundary}")
    found: list[str] = []

    def add(code: str) -> None:
        if code not in found:
            found.append(code)

    _CHECKERS[boundary](output, case, add)
    return found


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict = {}
    failing: list[str] = []
    for r in results:
        b, k = r["boundary"], r["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not r.get("violations"):
            cell["pass"] += 1
        elif b not in failing:
            failing.append(b)
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
