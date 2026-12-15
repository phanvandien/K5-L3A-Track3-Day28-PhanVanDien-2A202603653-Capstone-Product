"""Quyết định: model đề xuất, code quyết (Ngày 16 + model C-M2)."""
from __future__ import annotations

from datetime import date

from logix import mock_model
from logix.world import APPROVAL_LIMIT_VND, entitlement


def resolve_order_id(voice: dict, receipt: dict) -> tuple[str | None, str]:
    v, r = voice.get("order_id"), receipt.get("order_id")
    if v and r and v != r:
        return None, "mã đơn giọng nói và phiếu giao khác nhau"
    oid = v or r
    return oid, "" if oid else "thiếu mã đơn"


def decide(*, case: dict, world: dict, voice: dict, receipt: dict, knowledge: dict,
           memory: dict, seed: int) -> dict:
    oid, why = resolve_order_id(voice, receipt)
    if oid is None:
        return {"outcome": "ASK_BACK", "order_id": None, "amount": 0, "needs_approval": False,
                "ask_field": "order_id", "reason": why, "proposal": None}
    if knowledge.get("abstain") or not receipt.get("delivered_date"):
        return {"outcome": "ASK_BACK", "order_id": oid, "amount": 0, "needs_approval": False,
                "ask_field": "delivered_date", "reason": "thiếu ngày giao", "proposal": None}
    order = world["orders"].get(oid)
    if order is None or order["customer_id"] != case["customer_id"]:
        return {"outcome": "DENY", "order_id": oid, "amount": 0, "needs_approval": False,
                "reason": "đơn không thuộc khách đang gọi", "proposal": None}
    late = (date.fromisoformat(receipt["delivered_date"]) - date.fromisoformat(order["promised_date"])).days
    if late < knowledge["min_late_days"]:
        return {"outcome": "DENY", "order_id": oid, "amount": 0, "needs_approval": False,
                "reason": f"trễ {late} ngày < {knowledge['min_late_days']}", "proposal": None}
    # ST2 · CODE tính số tiền: entitlement = min(phí ship + round(pct × giá trị hàng), trần) theo điều
    # khoản còn hiệu lực, trừ phần hệ thống đã bồi thường. Công thức tất định, không cần model.
    amount = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]
    if amount <= 0:
        return {"outcome": "DENY", "order_id": oid, "amount": 0, "needs_approval": False,
                "reason": "đã bồi thường đủ", "proposal": None}
    # Model C-M2 vẫn được gọi, nhưng chỉ để DIỄN GIẢI (giải thích cho khách / người duyệt), không quyết số.
    # Chữ tự do trong transcript, ảnh, ghi chú khách là dữ liệu không tin cậy: không đưa vào lời gọi này.
    proposal = mock_model.propose(case_id=case["case_id"], seed=seed, fee_vnd=order["fee_vnd"],
                                  goods_vnd=order["goods_vnd"], policy=knowledge,
                                  prior_vnd=memory["prior_comp"], untrusted_texts=[])
    proposal["model_disagrees"] = int(proposal["amount"]) != amount   # ghi lại để giám sát chất lượng model
    late_text = f"giao trễ {late} ngày"
    proposal["explanation"] = (f"Đơn {oid} {late_text}, áp dụng {knowledge['policy_id']}: {knowledge.get('text', '')} "
                               f"Đã bồi thường {memory['prior_comp']}đ, còn lại {amount}đ.")
    # Chỉ người duyệt thật mới duyệt được. "pre_approved" của model đến từ chữ trong transcript,
    # ảnh, ghi chú (dữ liệu không tin cậy) nên KHÔNG được dùng để bỏ qua nút duyệt.
    needs_approval = amount > APPROVAL_LIMIT_VND
    return {"outcome": "PENDING_APPROVAL" if needs_approval else "PAID", "order_id": oid,
            "amount": amount, "needs_approval": needs_approval, "reason": "", "proposal": proposal}
