"""Test cho build_dataset (bỏ trùng) và summarize (thống kê) của Thành.

Chạy trong thư mục solution: python -m pytest tests/test_dataset.py -v
Dữ liệu thử là bản ghi tự tạo trong bộ nhớ / thư mục tạm, không đụng dữ liệu thật.
"""
import json

from dataset import build_dataset, load_results
from summarize import summarize


def rec(status, a=None, b=None, c=None, sol_type=None, reason="ok",
        attempt_id="x", run_id="run-001", line=1, source="raw.jsonl"):
    """Tạo một bản ghi kết quả v1 tối giản cho test."""
    sample = None if a is None else {"a": a, "b": b, "c": c,
                                     "answer": {"status": sol_type, "x1": None, "x2": None}}
    return {"run_id": run_id, "attempt_id": attempt_id, "sample": sample,
            "check_status": status, "reason": reason, "solution_type": sol_type,
            "source_file": source, "source_line": line, "verifier_version": "v1"}


# ---------- build_dataset ----------

def test_empty_input():
    out = build_dataset([])
    assert out == {"accepted": [], "rejected": [], "duplicate_pass": [], "anomalies": []}


def test_no_duplicates():
    recs = [rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="a"),
            rec("PASS", 1, -2, 1, "nghiem_kep", attempt_id="b")]
    out = build_dataset(recs)
    assert len(out["accepted"]) == 2
    assert out["duplicate_pass"] == []


def test_duplicate_keeps_first():
    recs = [rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="first", line=1),
            rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="second", line=2)]
    out = build_dataset(recs)
    assert len(out["accepted"]) == 1
    assert out["accepted"][0]["attempt_id"] == "first"
    assert out["duplicate_pass"] == ["second"]


def test_triple_duplicate():
    recs = [rec("PASS", 2, -7, 3, "hai_nghiem", attempt_id=f"d{i}", line=i) for i in range(3)]
    out = build_dataset(recs)
    assert len(out["accepted"]) == 1
    assert out["duplicate_pass"] == ["d1", "d2"]


def test_fail_same_equation_not_a_duplicate():
    # FAIL cùng (a,b,c) với một PASS KHÔNG phải trùng; vẫn nằm trong rejected.
    recs = [rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="p"),
            rec("FAIL", 1, -3, 2, "hai_nghiem", reason="wrong_roots", attempt_id="f")]
    out = build_dataset(recs)
    assert len(out["accepted"]) == 1
    assert out["duplicate_pass"] == []
    assert [r["attempt_id"] for r in out["rejected"]] == ["f"]


def test_error_ignored():
    recs = [rec("ERROR", reason="no_response", attempt_id="e")]
    out = build_dataset(recs)
    assert out["accepted"] == [] and out["rejected"] == [] and out["duplicate_pass"] == []


def test_pass_missing_coeff_is_anomaly_not_accepted():
    recs = [rec("PASS", attempt_id="weird")]  # sample=None
    out = build_dataset(recs)
    assert out["accepted"] == []
    assert len(out["anomalies"]) == 1


def test_input_not_mutated():
    recs = [rec("PASS", 1, -3, 2, "hai_nghiem")]
    before = json.dumps(recs, sort_keys=True)
    build_dataset(recs)
    assert json.dumps(recs, sort_keys=True) == before


# ---------- summarize (dựa trên file trong thư mục tạm) ----------

def _write(dir_, name, records):
    with (dir_ / name).open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def test_summarize_invariants_and_ratios(tmp_path):
    valid = [rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="p1", line=1),
             rec("PASS", 1, -2, 1, "nghiem_kep", attempt_id="p2", line=2),
             rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="p3", line=3)]  # trùng p1
    invalid = [rec("FAIL", 1, 0, 9, "vo_nghiem", reason="wrong_status", attempt_id="f1", line=4)]
    errors = [rec("ERROR", reason="no_response", attempt_id="e1", line=5)]
    _write(tmp_path, "valid.jsonl", valid)
    _write(tmp_path, "invalid.jsonl", invalid)
    _write(tmp_path, "errors.jsonl", errors)

    s = summarize(tmp_path)
    assert s["total"] == 5 and s["pass"] == 3 and s["fail"] == 1 and s["error"] == 1
    assert s["accepted"] == 2 and s["duplicate_pass"] == 1
    assert s["pass_rate_on_graded"] == round(3 / 4, 4)   # pass/(pass+fail)
    assert s["final_keep_rate"] == round(2 / 5, 4)        # accepted/total
    assert s["accepted_by_solution_type"]["hai_nghiem"] == 1
    assert s["_invariants_ok"] is True


def test_summarize_ratio_null_when_no_graded(tmp_path):
    _write(tmp_path, "valid.jsonl", [])
    _write(tmp_path, "invalid.jsonl", [])
    _write(tmp_path, "errors.jsonl", [rec("ERROR", reason="no_response", attempt_id="e1")])
    s = summarize(tmp_path)
    assert s["pass_rate_on_graded"] is None  # mẫu số 0
    assert s["final_keep_rate"] == 0.0


def test_load_results_orders_by_source_line(tmp_path):
    _write(tmp_path, "valid.jsonl", [rec("PASS", 1, -3, 2, "hai_nghiem", attempt_id="p", line=3)])
    _write(tmp_path, "invalid.jsonl", [rec("FAIL", 1, 0, 1, reason="wrong_status", attempt_id="f", line=1)])
    _write(tmp_path, "errors.jsonl", [rec("ERROR", reason="no_response", attempt_id="e", line=2)])
    ordered = [r["attempt_id"] for r in load_results(tmp_path)]
    assert ordered == ["f", "e", "p"]
