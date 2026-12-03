# Dataset giải phương trình bậc hai một ẩn

Nhóm **HuongVeMienNam** · LAB 19 · Track 3. Dataset các phương trình bậc hai do LLM sinh cả đề lẫn
nhãn đáp án, được **code kiểm chứng độc lập** (verifier `v1`) rồi lọc. Phân công: [`../TEAM.md`](../TEAM.md).

> Mọi con số dưới đây tính từ [`reports/summary.json`](reports/summary.json) bằng `summarize.py`,
> không nhập tay. Chạy lại `dataset.py` + `summarize.py` cho ra đúng các số này.

## 1. Làm gì

Giải `a·x² + b·x + c = 0` trên tập số thực. Hệ số nguyên trong `[-100, 100]`, `a ≠ 0`. Ba loại nghiệm,
phân loại bằng `delta = b²−4ac` tính chính xác trên số nguyên:

| status | điều kiện | ví dụ thật trong dataset |
|---|---|---|
| `hai_nghiem` | `delta > 0`, `x1 < x2` | `8x²−72=0` → x1=−3, x2=3 |
| `nghiem_kep` | `delta = 0`, `x1 = x2` | `−12x²−48x−48=0` → x1=x2=−2 |
| `vo_nghiem` | `delta < 0`, `x1=x2=null` | `44x²−50x+83=0` → vô nghiệm |

Task đáng làm vì **đáp án kiểm được tuyệt đối bằng code**: không cần người chấm, verifier tự tính nghiệm
tham chiếu và so với nhãn LLM.

## 2. Cách chạy (trong thư mục `solution/`)

```bash
# 1) cài đặt
pip install -r requirements.txt
cp .env.example .env          # điền khóa API; .env bị git bỏ qua, không commit

# 2) sinh dữ liệu (Danh) -> data/raw.jsonl
python run.py                 # tham số thực tế: xem reports/run-config.json

# 3) kiểm chứng bằng verifier v1 (Toản) -> data/valid.jsonl, invalid.jsonl, errors.jsonl
python filter_data.py data/raw.jsonl data --overwrite

# 4) bỏ trùng + dataset cuối (Thành) -> data/accepted.jsonl, data/rejected.jsonl
python dataset.py --overwrite

# 5) thống kê (Thành) -> reports/summary.json
python summarize.py

# 6) test
python -m pytest -v
```

## 3. Verifier kiểm gì (`v1`)

Tóm tắt từ [`reports/verifier-checks.md`](reports/verifier-checks.md). Code **tự tính**, không tin nhãn LLM:

- tính `delta` bằng số nguyên, tính nghiệm tham chiếu, sắp xếp `x1 < x2`;
- so loại nghiệm, kiểu số (chỉ nhận số nguyên/hữu hạn), thứ tự, và sai số từng nghiệm ≤ `1e-6`;
- đọc JSON nghiêm ngặt: từ chối JSON hỏng, khóa trùng, `NaN`/`Infinity`, chữ thừa;
- hệ số trong mẫu PASS phải khớp phương trình trong `question` (chống model tự đổi đề).

Mã `reason` ổn định: PASS `ok`; FAIL `invalid_json` · `duplicate_key` · `invalid_schema` ·
`invalid_coefficients` · `wrong_status` · `invalid_roots` · `wrong_roots` · `wrong_equation_coefficients`;
ERROR `no_response` · `verifier_error` · `question_parse_error`.

## 4. Đã thử lừa verifier thế nào

Chi tiết: [`reports/verifier-checks.md`](reports/verifier-checks.md) mục 5 và mục 9. Đóng vai model lười,
thử theo **checklist red team 8 mục của guide** (bằng dữ liệu tự tạo, **không** tính vào dataset):

| Cách lừa | Bị bắt |
|---|---|
| Trả cùng một đáp án hằng cho mọi đề | chỉ PASS ở đề thật sự có nghiệm đó; còn lại `wrong_roots` / `wrong_status` |
| Khai sai loại nghiệm (vô nghiệm ghi thành hai nghiệm, và ngược lại) | `wrong_status` |
| Nghiệm giả đúng dạng, sai giá trị; lệch > `1e-6` | `wrong_roots` (lệch đúng bằng `1e-6` vẫn `ok`) |
| Đảo thứ tự nghiệm; `hai_nghiem` mà `x1 = x2` | `invalid_roots` |
| `true` thay cho số; nghiệm `"1"`/`null`/NaN/±Infinity/list | `invalid_schema` / `invalid_roots` |
| Output rỗng, Markdown, chữ thừa, hai object JSON, 1 triệu ký tự rác | `invalid_json` |
| Timeout / HTTP 429 / verifier ném exception | ERROR, **không bao giờ PASS** |

**Cái đã lọt và cách vá** (mỗi lần vá đều chấm lại toàn bộ 91 dòng `raw.jsonl`):

| Lỗ hổng | Vá |
|---|---|
| Model **tự đổi hệ số** so với đề rồi giải đúng đề mới → vẫn PASS | đối chiếu hệ số với `question` → FAIL `wrong_equation_coefficients` |
| JSON lồng 100 000 tầng làm tràn đệ quy → **sập cả bộ lọc** | bắt lỗi, ghi FAIL `invalid_json` cho dòng đó |
| Nghiệm là số nguyên 400 chữ số → lỗi tràn số, thành ERROR | trả FAIL `invalid_roots` |

**Đo trên dữ liệu thật:** verifier `v1` và bộ chấm tạm `v0-fallback` của Danh (viết độc lập) cho cùng kết quả
trên **91/91** lượt; kiểm lại bằng code cả 50 mẫu PASS (thay nghiệm vào phương trình, `|f(x)|` lớn nhất `8e-14`).
Không verifier nào chứng minh được là không thể lách; trên đây là những gì đã thử.

**Chấm tay:** Toản chọn ngẫu nhiên 5 bản ghi (seed 19), tự giải lại và so với verifier: **đồng ý 5/5**.

| attempt_id | Phương trình | Giải tay | Verifier |
|---|---|---|---|
| `run-001-0004` | `8x² − 72 = 0` | `x² = 9` → `x = ±3` | PASS `hai_nghiem` −3, 3 |
| `run-001-0040` | `7x² + 56x + 84 = 0` | `x² + 8x + 12 = (x+2)(x+6)` → −6, −2 | PASS `hai_nghiem` −6, −2 |
| `run-001-0011` | `−8x² + 16x − 8 = 0` | `(x−1)² = 0` → 1 (kép) | PASS `nghiem_kep` 1 |
| `run-002-0015` | `−26x² + 76x − 56 = 0` | `Δ = 5776 − 5824 = −48 < 0` | PASS `vo_nghiem` |
| `run-001-0049` | `−10x² + 99x + 43 = 0` | không có phản hồi (HTTP 429) | ERROR `no_response` |

`python -m pytest -v`: **73 test đều đạt** (33 verifier + 29 bộ lọc + 11 dataset/thống kê).

## 5. Số liệu

Chấm bằng verifier `v1`. Ba lần chạy gộp trong `raw.jsonl`: run-001 (56) · run-002 (25) · run-003 (10).

| Chỉ số | Công thức | Giá trị |
|---|---|---|
| total | pass + fail + error | **91** |
| PASS / FAIL / ERROR | đếm từ 3 file v1 | **50 / 0 / 41** |
| accepted (sau bỏ trùng) | PASS không trùng `(a,b,c)` | **50** |
| duplicate_pass | PASS trùng khóa | **0** |
| pass_rate_on_graded | pass / (pass + fail) = 50/50 | **1.0** |
| final_keep_rate | accepted / total = 50/91 | **0.5495** |

- **accepted theo loại nghiệm:** `hai_nghiem` 10 · `nghiem_kep` 20 · `vo_nghiem` 20.
- **ERROR (41)** đều là `no_response`: hết `max_tokens` (`finish_reason=length`) **24** · HTTP 429 **17**.
- Model: `liquid/lfm-3-1.7b:free` (OpenRouter), temperature 0.7, max_tokens 2048, seed 42.
  Cấu hình đầy đủ: `reports/run-config.json`, `run-002-config.json`, `run-003-config.json`.
- Lưu ý: các file run-config ghi `verifier_version: "v0-fallback"` lúc **sinh**; **số liệu cuối chấm
  lại bằng `v1`** (contract mục 6). Kết quả v1 trùng với v0-fallback trên lô này.

## 6. Dataset

- **Giữ:** [`data/accepted.jsonl`](data/accepted.jsonl) — 50 mẫu PASS không trùng, mỗi mẫu có
  `attempt_id` truy về `raw.jsonl`.
- **Bị loại:** [`data/rejected.jsonl`](data/rejected.jsonl) hiện **rỗng — chưa có mẫu FAIL thật**, vì
  model đúng 100% số câu nó trả lời được (xem mục 7). Mẫu bị loại vì **không có phản hồi** nằm ở
  [`data/errors.jsonl`](data/errors.jsonl) (41 mẫu), ví dụ:
  - `run-001-0001` — loại: model hết `max_tokens` trước khi trả lời (`no_response`).
  - `run-001-0010` — loại: HTTP 429 (hết rate limit free).

  Verifier **loại được mẫu sai** — bằng chứng là bảng thử lừa ở mục 4 và 73 test; chỉ là lô dữ liệu thật
  này chưa sinh ra mẫu sai nào lọt tới verifier. **Không tự tạo mẫu FAIL giả** trộn vào dataset.

## 7. Giới hạn và phần còn thiếu

- **Chưa có FAIL thật / pass rate = 1.0.** Task có thể quá dễ với model này, hoặc model chỉ trả lời
  những câu nó chắc đúng và bỏ (ERROR) phần còn lại. Hướng xử lý: nhờ Danh chạy lô `difficulty=hard`
  hoặc đổi model, rồi chấm lại bằng `v1` — **chưa kịp làm trong buổi**.
- **Tỉ lệ ERROR cao: 41/91 (45%)** do model free hết `max_tokens` hoặc bị HTTP 429, không phải toán sai.
- **Phân bố lệch:** `hai_nghiem` (10) ít hơn hẳn `nghiem_kep`/`vo_nghiem` (20 mỗi loại), một phần vì
  nhiều lượt `hai_nghiem` rơi vào ERROR. Cần sinh bổ sung loại này để cân bằng.
- **Phương trình tỉ lệ chưa coi là trùng:** `(1,−3,2)` và `(2,−6,4)` tính là hai mẫu khác nhau.
- Chỉ hệ số nguyên trong `[-100, 100]`, nghiệm thực, **chỉ kiểm đáp án cuối** (không kiểm lời giải từng bước).
- Hệ số dạng `2.0` bị loại (contract chỉ nhận số nguyên).

## 8. Công cụ AI

Nhóm có dùng AI coding assistant (Claude Code) hỗ trợ viết verifier, bộ lọc, `dataset.py`/`summarize.py`
và tài liệu. Các quyết định về quy tắc chấm và số liệu do nhóm kiểm lại; mọi con số tính lại được bằng lệnh ở mục 2.

## 9. Nhóm và phân công

Xem [`../TEAM.md`](../TEAM.md): Toản (verifier + bộ lọc) · Danh (LLM, sinh & lưu) · Thành (bỏ trùng, thống kê, README).
