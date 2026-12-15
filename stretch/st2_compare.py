"""ST2 · So có cặp bản trước ST2 và sau ST2 trên CÙNG manifest data/my_slice.

    python stretch/st2_compare.py --save-pre   # chạy product/ hiện tại (trước ST2), lưu trace mốc
    python stretch/st2_compare.py              # chạy product/ hiện tại (sau ST2), so với mốc đã lưu

Đầu ra: stretch/st2_traces_pre.jsonl, stretch/st2_traces_post.jsonl, stretch/st2_compare.json.
Dùng lại hàm của nhóm: summarize_runs, failure_table, compare_runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_slice  # noqa: E402
from starter.attribution import failure_table  # noqa: E402
from starter.compare import compare_runs  # noqa: E402
from starter.full_chain import summarize_runs  # noqa: E402

OUT = LAB / "stretch"
SLICE = LAB / "data" / "my_slice"


def sha() -> str:
    return (SLICE / "manifest.sha256").read_text(encoding="utf-8").strip()


def write(path: Path, traces: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for t in traces:
            f.write(json.dumps({**t, "manifest_sha256": sha()}, ensure_ascii=False, sort_keys=True) + "\n")


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save-pre", action="store_true")
    a = ap.parse_args()
    traces = run_slice(load_slice(SLICE), load_parts("product"))
    if a.save_pre:
        write(OUT / "st2_traces_pre.jsonl", traces)
        print(f"Đã lưu mốc trước ST2: {len(traces)} lượt, manifest {sha()[:8]}")
        return 0
    pre = read(OUT / "st2_traces_pre.jsonl")
    write(OUT / "st2_traces_post.jsonl", traces)
    s_pre, s_post = summarize_runs(pre), summarize_runs(traces)
    disagree = sum(1 for t in traces
                   if ((t["steps"].get("decision") or {}).get("proposal") or {}).get("model_disagrees"))
    out = {
        "manifest_sha256": sha(),
        "pre": {k: s_pre[k] for k in ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95", "total_cost_vnd",
                                      "cost_per_solved_vnd", "latency_p95_ms")},
        "post": {k: s_post[k] for k in ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95", "total_cost_vnd",
                                        "cost_per_solved_vnd", "latency_p95_ms")},
        "table_pre": failure_table(pre),
        "table_post": failure_table(traces),
        "compare": compare_runs(s_pre, s_post, pre[0]["manifest_sha256"], sha(), sha()),
        "model_disagreements_post": disagree,
    }
    (OUT / "st2_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
