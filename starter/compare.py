"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    out = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for cid in before.keys() & after.keys():
        b, a = bool(before[cid]), bool(after[cid])
        out["both_pass" if b and a else "both_fail" if not b and not a else "fixed" if a else "broken"] += 1
    return out


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n = fixed + broken
    if n == 0:
        return 1.0
    k = min(fixed, broken)
    tail = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    clean = [str(s or "").strip().lower() for s in (sha_before, sha_after, frozen_sha)]
    return bool(clean[2]) and clean[0] == clean[1] == clean[2]


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    cb, ca = before["case_pass_hat_k"], after["case_pass_hat_k"]
    paired = paired_table(cb, ca)
    common = sorted(cb.keys() & ca.keys())
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": round(mcnemar_exact_p(paired["fixed"], paired["broken"]), 6),
        "pass_hat_k_before": before["pass_hat_k"],
        "pass_hat_k_after": after["pass_hat_k"],
        "delta_pass_hat_k": round(after["pass_hat_k"] - before["pass_hat_k"], 4),
        "pass_hat_k_ci95_before": before.get("pass_hat_k_ci95"),
        "pass_hat_k_ci95_after": after.get("pass_hat_k_ci95"),
        "fixed_cases": [c for c in common if not cb[c] and ca[c]],
        "regressed_cases": [c for c in common if cb[c] and not ca[c]],
    }
