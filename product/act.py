"""Lõi → tool: ghi phiếu qua MCP, chống trùng, chờ duyệt (Ngày 24)."""
from __future__ import annotations

from logix.tools import ToolTimeout

# Mạng có thể đứt TRƯỚC hoặc SAU khi máy chủ ghi; client không phân biệt được.
# Thử lại an toàn nhờ khoá chống trùng cố định, nên được phép thử nhiều hơn một lần.
MAX_ATTEMPTS = 3


def idempotency_key(case_id: str, decision: dict) -> str:
    """Khoá chống trùng: tất định theo ca + nội dung phiếu, GIỐNG NHAU ở mọi lần thử lại."""
    return f"{case_id}:{decision['order_id']}:{decision['amount']}:{decision['outcome']}"


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi quyết định. Trả danh sách request đã gửi (để ghi trace)."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    req = {"case_id": case_id, "order_id": decision["order_id"], "amount": decision["amount"],
           "status": outcome, "approver": None,          # chỉ người duyệt thật mới điền approver
           "idempotency_key": idempotency_key(case_id, decision)}
    for _ in range(MAX_ATTEMPTS):
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            break
        except ToolTimeout:
            # Không biết máy chủ đã ghi hay chưa: gửi lại CÙNG khoá. Nếu đã ghi, máy chủ trả phiếu cũ
            # (deduplicated); nếu chưa ghi, lần này mới ghi. Cách nào cũng đúng một phiếu.
            continue
    return sent
