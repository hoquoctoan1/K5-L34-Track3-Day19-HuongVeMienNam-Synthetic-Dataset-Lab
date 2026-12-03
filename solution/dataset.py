"""Thành — dataset cuối.

Đọc kết quả verifier v1 của Toản (valid.jsonl / invalid.jsonl / errors.jsonl), bỏ trùng
PASS theo (a, b, c) và tạo dataset cuối. KHÔNG đọc check_status trong raw.jsonl (đó là bộ
chấm tạm v0-fallback) — xem THANH-AGENT-GUIDE.md mục 3.

Theo DATA-CONTRACT.md mục 5:
- chỉ bỏ trùng trên mẫu PASS, khóa (a, b, c), giữ mẫu PASS đầu tiên theo thứ tự log;
- accepted.jsonl = PASS không trùng; rejected.jsonl = toàn bộ FAIL;
- ERROR không vào accepted/rejected (chỉ được đếm trong summarize.py);
- phương trình tỉ lệ ((1,-3,2) và (2,-6,4)) KHÔNG coi là trùng — ghi giới hạn này trong README.

Chạy (trong thư mục solution):
    python dataset.py                      # đọc data/{valid,invalid,errors}.jsonl -> data/{accepted,rejected}.jsonl
    python dataset.py data --overwrite     # ghi đè kết quả cũ
    python dataset.py data/_fake           # thử trên thư mục khác
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# File kết quả v1 của Toản (đầu vào) và file dataset của Thành (đầu ra).
VALID_FILE, INVALID_FILE, ERROR_FILE = "valid.jsonl", "invalid.jsonl", "errors.jsonl"
ACCEPTED_FILE, REJECTED_FILE = "accepted.jsonl", "rejected.jsonl"


def load_jsonl(path: Path) -> list[dict]:
    """Đọc JSONL, một đối tượng JSON mỗi dòng, giữ thứ tự. Bỏ qua dòng trống."""
    records = []
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{lineno} không phải JSON hợp lệ: {e}") from e
    return records


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n")


def load_results(result_dir: Path) -> list[dict]:
    """Đọc ba file kết quả v1 và ghép theo thứ tự log.

    Thứ tự log = (source_file, source_line) để quy tắc "giữ mẫu PASS đầu tiên" đúng
    khi PASS nằm rải ở valid.jsonl còn FAIL/ERROR ở file khác.
    """
    records: list[dict] = []
    for name in (VALID_FILE, INVALID_FILE, ERROR_FILE):
        path = result_dir / name
        if not path.exists():
            raise FileNotFoundError(
                f"thiếu {path}. Chờ Toản chạy: python filter_data.py data/raw.jsonl {result_dir}")
        records.extend(load_jsonl(path))

    def log_key(r, i):
        return (str(r.get("source_file", "")), r.get("source_line", i), i)

    return [r for _, r in sorted(((log_key(r, i), r) for i, r in enumerate(records)),
                                 key=lambda t: t[0])]


def _coeff_key(sample):
    """Khóa bỏ trùng (a, b, c). None nếu sample thiếu/hỏng."""
    if not isinstance(sample, dict):
        return None
    try:
        return (sample["a"], sample["b"], sample["c"])
    except (KeyError, TypeError):
        return None


def build_dataset(records: list[dict]) -> dict:
    """Lọc danh sách bản ghi kết quả (đã theo thứ tự log) thành dataset cuối.

    Trả về dict:
        accepted        -> list bản ghi PASS không trùng (giữ nguyên bản ghi để truy vết)
        rejected        -> list bản ghi FAIL
        duplicate_pass  -> list attempt_id của mẫu PASS bị trùng (a,b,c) đã thấy
        anomalies       -> list bản ghi PASS thiếu (a,b,c): bất thường, báo Toản; không vào dataset

    ERROR không nằm trong accepted/rejected. Không sửa bản ghi đầu vào.
    Bất biến: số PASS = len(accepted) + len(duplicate_pass) + len(anomalies).
    """
    accepted: list[dict] = []
    rejected: list[dict] = []
    duplicate_pass: list = []
    anomalies: list[dict] = []
    seen_keys: set = set()

    for r in records:
        status = r.get("check_status")
        if status == "PASS":
            key = _coeff_key(r.get("sample"))
            if key is None:
                anomalies.append(r)
            elif key in seen_keys:
                duplicate_pass.append(r.get("attempt_id"))
            else:
                seen_keys.add(key)
                accepted.append(r)
        elif status == "FAIL":
            rejected.append(r)
        # ERROR: bỏ qua ở đây

    return {
        "accepted": accepted,
        "rejected": rejected,
        "duplicate_pass": duplicate_pass,
        "anomalies": anomalies,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Bỏ trùng PASS v1, tạo accepted/rejected.")
    ap.add_argument("result_dir", nargs="?", default="data",
                    help="thư mục chứa valid/invalid/errors.jsonl (mặc định data)")
    ap.add_argument("--overwrite", action="store_true", help="cho phép ghi đè accepted/rejected cũ")
    args = ap.parse_args(argv)

    result_dir = Path(args.result_dir)
    out_accepted = result_dir / ACCEPTED_FILE
    out_rejected = result_dir / REJECTED_FILE

    existing = [str(p) for p in (out_accepted, out_rejected) if p.exists()]
    if existing and not args.overwrite:
        print(f"Loi: da co ket qua cu (dung --overwrite): {existing}", file=sys.stderr)
        return 1

    try:
        records = load_results(result_dir)
    except (OSError, ValueError, FileNotFoundError) as e:
        print(f"Loi: {e}", file=sys.stderr)
        return 1

    result = build_dataset(records)
    write_jsonl(out_accepted, result["accepted"])
    write_jsonl(out_rejected, result["rejected"])

    print(f"doc {len(records)} ban ghi v1  ->  "
          f"accepted {len(result['accepted'])}  ·  "
          f"rejected(FAIL) {len(result['rejected'])}  ·  "
          f"duplicate_pass {len(result['duplicate_pass'])}")
    if result["anomalies"]:
        print(f"CANH BAO: {len(result['anomalies'])} mau PASS thieu (a,b,c) -> bao Toan.")
    print(f"ghi: {out_accepted} , {out_rejected}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
