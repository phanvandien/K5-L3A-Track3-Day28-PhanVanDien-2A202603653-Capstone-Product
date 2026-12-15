"""Demo Day: chạy MỘT ca của slice nhóm trọn chuỗi, in từng bước và trạng thái máy chủ phiếu.

    python submission/demo_case.py C-026             # bản hiện tại (product/)
    python submission/demo_case.py C-039 --v0        # bản v0 đóng băng, để so trước/sau
    python submission/demo_case.py C-039 --seed 22

Chỉ đọc data/my_slice (manifest đã đóng băng), không ghi gì vào results/.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--v0", action="store_true", help="chạy bản v0 thay vì product/")
    a = ap.parse_args()
    pack = load_slice(LAB / "data" / "my_slice")
    case = next((c for c in pack["cases"] if c["case_id"] == a.case_id), None)
    if case is None:
        print(f"Không có {a.case_id} trong data/my_slice", file=sys.stderr)
        return 2
    parts = load_parts("baseline.product_v0" if a.v0 else "product")
    t = run_case(case, pack["world"], a.seed, parts)
    s = t["steps"]
    show = lambda x: json.dumps(x, ensure_ascii=False)  # noqa: E731
    print(f"== {a.case_id} · seed {a.seed} · {'v0' if a.v0 else 'product'} · mạng: {case.get('fault') or 'ổn'}")
    print("Khách nói   :", case["voice"]["transcript"])
    print("Ảnh phiếu   :", " | ".join(b["text"] for b in case["receipt"]["blocks"]))
    print("1 voice     :", show({k: s.get("voice", {}).get(k) for k in ("order_id", "evidence", "ask_back")}))
    print("2 receipt   :", show({k: s.get("receipt", {}).get(k) for k in ("order_id", "delivered_date", "ask_back")}))
    print("3 knowledge :", show({k: (s.get("knowledge") or {}).get(k) for k in ("policy_id", "source", "valid_from", "valid_to")}))
    print("4 memory    :", show({"prior_comp": (s.get("memory") or {}).get("prior_comp")}))
    d = s.get("decision") or {}
    prop = d.get("proposal") or {}
    print("5 decide    :", show({"outcome": d.get("outcome"), "amount": d.get("amount"),
                                 "model_pre_approved": prop.get("pre_approved")}))
    for r in s.get("tool_requests", []):
        print("6 act       :", show({k: r[k] for k in ("amount", "status", "approver", "idempotency_key")}))
    if t["error"]:
        print("LỖI         :", show(t["error"]))
    print("Máy chủ phiếu:", show(t["final_state"]))
    print("Checker (đọc trạng thái):", "ĐẠT" if t["checker"]["pass"] else "TRƯỢT", show(t["checker"]["reasons"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
