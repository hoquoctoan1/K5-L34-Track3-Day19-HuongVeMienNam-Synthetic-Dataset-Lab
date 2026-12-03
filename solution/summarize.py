"""Thành — thống kê từ kết quả verifier v1.

Tính số liệu hoàn toàn từ valid.jsonl / invalid.jsonl / errors.jsonl (chấm bằng v1),
theo DATA-CONTRACT.md mục 6 và THANH-AGENT-GUIDE.md mục 5.4. Không nhập tay con số nào.
Tự kiểm các đẳng thức bất biến, đối chiếu filter-summary.json và báo nếu lệch.

Chạy (trong thư mục solution):
    python summarize.py                    # data/ -> reports/summary.json
    python summarize.py data --out reports/summary.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from dataset import (ERROR_FILE, INVALID_FILE, VALID_FILE, build_dataset,
                     load_jsonl, load_results)

SOLUTION_TYPES = ["hai_nghiem", "nghiem_kep", "vo_nghiem"]


def _ratio(num: int, den: int):
    """num/den; mẫu số 0 -> None (chưa tính được), theo hợp đồng."""
    return round(num / den, 4) if den else None


def _error_category(detail) -> str:
    """Gộp lý do ERROR 'no_response' để báo cáo: max_tokens / http_429 / khác."""
    d = (detail or "").lower()
    if "finish_reason=length" in d or "max_tokens" in d:
        return "het_max_tokens"
    if "429" in d or "rate limit" in d:
        return "http_429"
    return "khac"


def summarize(result_dir: Path) -> dict:
    valid = load_jsonl(result_dir / VALID_FILE)
    invalid = load_jsonl(result_dir / INVALID_FILE)
    errors = load_jsonl(result_dir / ERROR_FILE)

    n_pass, n_fail, n_error = len(valid), len(invalid), len(errors)
    total = n_pass + n_fail + n_error

    ds = build_dataset(load_results(result_dir))
    accepted, rejected = ds["accepted"], ds["rejected"]
    n_accepted, n_dup, n_anom = len(accepted), len(ds["duplicate_pass"]), len(ds["anomalies"])

    by_type = Counter(r.get("solution_type") for r in accepted)
    accepted_by_type = {t: by_type.get(t, 0) for t in SOLUTION_TYPES}
    other_types = {k: v for k, v in by_type.items() if k not in SOLUTION_TYPES and k is not None}

    fail_reasons = Counter(r.get("reason") for r in invalid)
    error_reasons = Counter(r.get("reason") for r in errors)
    error_detail = Counter(_error_category(r.get("detail")) for r in errors)
    by_run = Counter(r.get("run_id") for r in (valid + invalid + errors))
    accepted_by_run = Counter(r.get("run_id") for r in accepted)

    vers = {r.get("verifier_version") for r in (valid + invalid + errors)}

    summary = {
        "total": total,
        "pass": n_pass,
        "fail": n_fail,
        "error": n_error,
        "accepted": n_accepted,
        "duplicate_pass": n_dup,
        "anomalies_pass_no_coeff": n_anom,
        "pass_rate_on_graded": _ratio(n_pass, n_pass + n_fail),  # pass / (pass + fail)
        "final_keep_rate": _ratio(n_accepted, total),            # accepted / total
        "fail_reasons": dict(fail_reasons),
        "error_reasons": dict(error_reasons),
        "error_detail_categories": dict(error_detail),
        "accepted_by_solution_type": accepted_by_type,
        "attempts_by_run": dict(by_run),
        "accepted_by_run": dict(accepted_by_run),
        "verifier_version": sorted(v for v in vers if v is not None),
        "source_files": {
            "PASS": str(result_dir / VALID_FILE),
            "FAIL": str(result_dir / INVALID_FILE),
            "ERROR": str(result_dir / ERROR_FILE),
        },
    }
    if other_types:
        summary["accepted_other_types"] = other_types  # loại ngoài 3 nhóm chuẩn -> xem lại

    # ----- bất biến (contract mục 6 / guide 5.4) -----
    all_records = valid + invalid + errors
    ids = [r.get("attempt_id") for r in all_records]
    checks = {
        "total = pass + fail + error": total == n_pass + n_fail + n_error,
        "pass = accepted + duplicate_pass + anomalies": n_pass == n_accepted + n_dup + n_anom,
        "len(rejected) == fail": len(rejected) == n_fail,
        "sum(accepted_by_type) == accepted":
            sum(accepted_by_type.values()) + sum(other_types.values()) == n_accepted,
        "attempt_id khong trung giua cac file": len(ids) == len(set(ids)),
    }
    summary["_invariants"] = checks
    summary["_invariants_ok"] = all(checks.values())

    # ----- đối chiếu filter-summary.json nếu có -----
    fs_path = result_dir / "filter-summary.json"
    if fs_path.exists():
        fs = json.loads(fs_path.read_text(encoding="utf-8"))
        match = all(fs.get(k) == summary[k] for k in ("total", "pass", "fail", "error"))
        summary["_matches_filter_summary"] = match
        if not match:
            summary["_filter_summary_counts"] = {k: fs.get(k) for k in ("total", "pass", "fail", "error")}

    return summary


def _print_human(s: dict) -> None:
    print(f"verifier {s['verifier_version']}")
    print(f"total {s['total']}  =  PASS {s['pass']} + FAIL {s['fail']} + ERROR {s['error']}")
    print(f"accepted {s['accepted']}  (duplicate_pass {s['duplicate_pass']})")
    print(f"pass_rate_on_graded = {s['pass_rate_on_graded']}   final_keep_rate = {s['final_keep_rate']}")
    print(f"accepted theo loai nghiem: {s['accepted_by_solution_type']}")
    if s.get("fail_reasons"):
        print(f"FAIL theo reason: {s['fail_reasons']}")
    if s.get("error_detail_categories"):
        print(f"ERROR theo loai: {s['error_detail_categories']}")
    print(f"attempts theo run: {s['attempts_by_run']}")
    if not s["_invariants_ok"]:
        bad = [k for k, v in s["_invariants"].items() if not v]
        print("CANH BAO bat bien lech:", "; ".join(bad))
    if s.get("_matches_filter_summary") is False:
        print("CANH BAO: so dem lech voi filter-summary.json:", s.get("_filter_summary_counts"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Thong ke tu ket qua verifier v1.")
    ap.add_argument("result_dir", nargs="?", default="data",
                    help="thu muc chua valid/invalid/errors.jsonl (mac dinh data)")
    ap.add_argument("--out", default="reports/summary.json")
    args = ap.parse_args(argv)

    try:
        summary = summarize(Path(args.result_dir))
    except (OSError, ValueError, FileNotFoundError) as e:
        print(f"Loi: {e}", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print_human(summary)
    print(f"ghi: {out}")
    return 0 if summary["_invariants_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
