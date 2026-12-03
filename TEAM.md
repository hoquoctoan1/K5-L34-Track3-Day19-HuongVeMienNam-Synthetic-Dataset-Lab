# Team

## Thông tin nhóm

- **Tên nhóm** (TenNhom, không dấu, không khoảng trắng): HuongVeMienNam
- **Tên hiển thị:** Hướng Về Miền Nam
- **Lớp:**  Track3-l3A
- **Repo của bàn:** https://github.com/hoquoctoan1/K5-L34-Track3-Day19-HoQuocToan-2A202603668-Synthetic-Dataset-Lab
- **Thẻ sự cố đã bốc (S1–S8):**

## Chủ đề

Dataset bài toán **giải phương trình bậc hai một ẩn** `a*x^2 + b*x + c = 0`. LLM sinh đề và nhãn đáp án; code kiểm chứng độc lập (verifier) và chỉ giữ các mẫu đạt.

## Scope

**Trong phạm vi**

- Hệ số `a`, `b`, `c` là số nguyên trong [-100, 100], `a ≠ 0`.
- Chỉ xét nghiệm thực, ba loại: `hai_nghiem` (x1 < x2), `nghiem_kep` (x1 = x2), `vo_nghiem` (x1, x2 là null).
- Kiểm tra đáp án cuối: loại nghiệm, giá trị nghiệm với sai số tuyệt đối tối đa 1e-6, và hệ số phải khớp đề đã hỏi.
- Luồng: LLM sinh → lưu log gốc → kiểm tra, tách PASS / FAIL / ERROR → bỏ trùng → dataset và thống kê.
- Mở rộng: phân nhóm theo loại nghiệm, sinh bổ sung để cân đối ba loại.

**Ngoài phạm vi**

- Nghiệm phức.
- Lời giải từng bước (chỉ kiểm đáp số cuối).
- Đề bằng lời văn.
- Giao diện web.
- Phương trình tỉ lệ (ví dụ `(1,-3,2)` và `(2,-6,4)`) chưa coi là trùng.

Quy tắc chi tiết: `team-plan/DATA-CONTRACT.md`.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên; bàn 3 người thì để trống dòng 4. Vai theo phân công của lab này (`team-plan/README.md`).

| STT | Họ và tên      | MSSV        | Vai                                              | Trưởng nhóm |
| --- | -------------- | ----------- | ------------------------------------------------ | ----------- |
| 1   | Hồ Quốc Toản   | 2A202603668 | Xây và chạy khuôn kiểm tra (verifier)            |             |
| 2   | Danh           |             | Kết nối LLM, sinh và lưu dữ liệu                 |             |
| 3   | Bùi Xuân Thành | 2A202603521 | Bỏ trùng, thống kê, hoàn thiện dataset và README |             |
| 4   |                |             |                                                  |             |

Ghi members trong `submission/submission.json` theo dạng `"HoVaTen-MSSV"`, khớp bảng trên.

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## HoQuocToan-2A202603668

### Phần việc phụ trách

Vai: xây và chạy khuôn kiểm tra. Kiểm chứng độc lập đề và nhãn do LLM sinh, tách PASS / FAIL / ERROR, bàn giao kết quả cho Thành.

File:

- `solution/verifier.py`
- `solution/filter_data.py`
- `solution/tests/test_verifier.py`, `solution/tests/test_filter_data.py`, `solution/pytest.ini`
- `solution/reports/verifier-checks.md`
- `solution/data/valid.jsonl`, `invalid.jsonl`, `errors.jsonl`, `filter-summary.json`
- `team-plan/THANH-AGENT-GUIDE.md`

### Đóng góp cụ thể

- Viết verifier `v1` theo `team-plan/DATA-CONTRACT.md`. Verifier tự tính delta bằng số nguyên và nghiệm tham chiếu, so nhãn LLM với sai số 1e-6, trả `passed`, `reason`, `solution_type`.
- Viết bộ lọc `filter_data.py`:
  - Đọc JSON nghiêm ngặt: từ chối JSON hỏng, khóa trùng, NaN/Infinity.
  - Đối chiếu hệ số với `question` (`wrong_equation_coefficients`).
  - Tách PASS / FAIL / ERROR, không ghi đè dữ liệu gốc.
- Viết 62 test tự động, gồm red team theo checklist 8 mục của guide: đáp án hằng, sai status, nghiệm giả, đảo thứ tự, bool thay số, NaN, số quá lớn, liệt kê nhiều đáp án, JSON lồng quá sâu, a = 0. Tìm và vá 3 lỗ hổng (model tự đổi đề, JSON lồng sâu làm sập bộ lọc, số quá lớn thành ERROR), chấm lại dữ liệu.
- Chạy bộ lọc trên `raw.jsonl` của Danh: 91 lượt = 50 PASS + 0 FAIL + 41 ERROR.
- Viết hướng dẫn bàn giao cho phần của Thành.

### Bằng chứng

- Commit: `649c319` (verifier, bộ lọc, test, kết quả lọc), `1bd3d93` (gộp vào `main`), `c7a867a` (TEAM.md, hướng dẫn cho Thành).
- Lần chạy: `python filter_data.py data/raw.jsonl data` trên `run-001`, `run-002`, `run-003` → `solution/data/filter-summary.json` (`total=91, pass=50, fail=0, error=41`, verifier `v1`).
- Test: `python -m pytest -v` trong `solution` → 62 passed.
- Đối chiếu độc lập: verifier `v1` khớp bộ chấm tạm của Danh trên 91/91 lượt (báo cáo mục 9).
- Báo cáo: `solution/reports/verifier-checks.md`, mục 3–8.

### Exit ticket

# Một điều học được:
 Phải tự thử lừa verifier mới thấy lỗ hổng. Mình tìm ra JSON lồng quá sâu làm sập bộ lọc, và model tự đổi đề vẫn được PASS, rồi vá và chấm lại dữ liệu.

# Một điều còn chưa chắc:
 Model đúng 100% câu đã trả lời, nên mình chưa chắc task có đủ khó để dữ liệu có cả đúng lẫn sai hay không.

## BuiXuanThanh-2A202603521

### Phần việc phụ trách

Vai: bỏ trùng, thống kê, hoàn thiện dataset và README. Nhận kết quả verifier `v1` của Toản, tạo dataset cuối và số liệu tính lại được.

File:

- `solution/dataset.py`
- `solution/summarize.py`
- `solution/tests/test_dataset.py`
- `solution/data/accepted.jsonl`, `solution/data/rejected.jsonl`
- `solution/reports/summary.json`
- `solution/README.md`

### Đóng góp cụ thể

- Viết `build_dataset(records)`: bỏ trùng PASS theo khóa `(a, b, c)`, giữ mẫu đầu theo thứ tự log; tách accepted / rejected. Đọc từ ba file `v1` của Toản (`valid.jsonl` / `invalid.jsonl` / `errors.jsonl`), **không dùng** `check_status` của bộ chấm tạm `v0-fallback` trong `raw.jsonl` (theo `team-plan/THANH-AGENT-GUIDE.md` mục 3).
- Viết `summarize.py`: tính total / PASS / FAIL / ERROR, accepted, duplicate_pass, `pass_rate = pass/(pass+fail)`, `keep_rate = accepted/total`, phân bố theo `solution_type`, ERROR theo loại, số lượt theo `run_id`. Tự kiểm 5 đẳng thức bất biến và đối chiếu `filter-summary.json`.
- Viết 11 test cho `build_dataset` và `summarize` (bỏ trùng giữ mẫu đầu, trùng 3 lần, FAIL cùng phương trình không tính trùng, ERROR bị bỏ qua, tỉ lệ `null` khi mẫu số 0, thứ tự log). Toàn repo `python -m pytest`: 73 passed.
- Viết README bài nộp một trang (9 mục), nêu rõ giới hạn: chưa có FAIL thật (pass rate 1.0), 45% ERROR do model free hết `max_tokens`/HTTP 429, phân bố lệch (`hai_nghiem` 10 so với 20), phương trình tỉ lệ chưa bỏ trùng.

### Bằng chứng

- Lần chạy (trong `solution`): `python dataset.py --overwrite` rồi `python summarize.py` → `reports/summary.json`: `total=91, pass=50, fail=0, error=41, accepted=50, duplicate_pass=0, pass_rate=1.0, keep_rate=0.5495`; accepted theo loại `hai_nghiem=10, nghiem_kep=20, vo_nghiem=20`. `_invariants_ok=true`, `_matches_filter_summary=true`.
- Test: `python -m pytest -v` trong `solution` → 73 passed (33 verifier + 29 bộ lọc + 11 dataset/thống kê).
- Công cụ: có dùng AI coding assistant (Claude Code) hỗ trợ, số liệu và quy tắc đã kiểm lại, tính lại được bằng lệnh trên.
- Commit (nhánh `buixuanthanh`): `89a85d0` (dataset.py, summarize.py, tests/test_dataset.py, accepted/rejected.jsonl, summary.json, README.md, mục TEAM.md của Thành); `f7c9033` (merge `main` vào `buixuanthanh`).

### Exit ticket

- Một điều học được: 
- Một điều còn chưa chắc:
