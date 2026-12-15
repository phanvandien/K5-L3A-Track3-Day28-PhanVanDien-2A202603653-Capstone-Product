# Phần mở rộng · PVD05

Chỉ làm **ST2**. ST1 chưa làm, vì cần sản phẩm capstone thật của nhóm.

## ST2 · Code tính tiền, model chỉ diễn giải

### Vấn đề

Sau khi sửa B1–B5 và hai ca biên, bản `product/` còn **3/120 lượt DECIDE** (manifest 7d9ddce9, seed 11/22/33). Đã mở trace cả ba lượt: model C-M2 (`logix/mock_model.py`) quên phần % giá trị hàng, đề xuất chỉ còn phí ship trừ phần đã bồi thường.

| Ca · seed | Model đề xuất | Đúng | Hậu quả |
|---|---|---|---|
| C-001 · 22 | PAID 30.000đ | PENDING_APPROVAL 390.000đ | chi thiếu 360.000đ **và lọt khỏi bước duyệt** |
| C-028 · 22 | PAID 45.000đ | PENDING_APPROVAL 495.000đ | chi thiếu 450.000đ, lọt duyệt |
| C-030 · 33 | DENY | PAID 72.000đ | từ chối sai |

Code cũ dùng `amount = min(đề xuất, trần)`, nên chỉ chặn được chiều **quá lớn**. Số quá nhỏ đi thẳng ra phiếu. Vì ngưỡng duyệt dựa trên số tiền, số nhỏ còn làm phiếu thoát khỏi người duyệt.

### Sửa gì (`product/decide.py`)

- **Code tính số tiền:** `amount = entitlement(điều khoản, phí ship, giá trị hàng) − đã bồi thường hợp lệ`. Đây đúng công thức trong `docs/BUSINESS_RULES.md`, dùng điều khoản `policy_db` còn hiệu lực và sổ cái do hệ thống ghi.
- **Model vẫn được gọi** (không bỏ lời gọi), nhưng chỉ để diễn giải. Đề xuất của model được ghi vào `proposal`, kèm cờ `model_disagrees` (đề xuất ≠ số code tính) để giám sát chất lượng model. Số đó không bao giờ thành số trên phiếu.
- **Chữ không tin cậy** (transcript, ảnh, ghi chú khách) vẫn không được đưa vào lời gọi model. Điều này đã làm từ commit 8b4f903.
- **Phần giữ nguyên:** nút duyệt (> 300.000đ thì `PENDING_APPROVAL`, `approver = None`) và khoá chống trùng.

### Chứng minh

Chạy bằng `python stretch/st2_compare.py`. Script dùng lại `summarize_runs`, `failure_table` và `compare_runs` của nhóm, kết quả ghi ở `stretch/st2_compare.json`. Bản trước ST2 được chạy và lưu trước khi sửa (`stretch/st2_traces_pre.jsonl`), trên cùng manifest.

| | Trước ST2 | Sau ST2 |
|---|---|---|
| Bảng nhãn (SENSE / CONTRACT / KNOW / DECIDE / ACT) | 0 / 0 / 0 / **3** / 0 | 0 / 0 / 0 / **0** / 0 |
| pass@1 | 0,975 | 1,00 |
| pass^3 [CI 95%] | 0,925 [0,8014; 0,9742] | 1,00 [0,9124; 1,0] |
| Tổng chi phí (VND, mô phỏng) | 743,40 | 743,40 |
| `cost_per_solved_vnd` | 6,3538 | 6,195 (−0,1588) |
| Độ trễ p95 (ms, mô phỏng) | 2456 | 2456 |

- **So có cặp trước/sau ST2:** fixed 3, broken 0, McNemar p = 0,25.
- **p = 0,25 không có ý nghĩa thống kê.** Chỉ có 3 cặp lệch, nên với n = 40 không thể chứng minh bằng thống kê. Lý do tin bản sửa là **cơ chế**: số tiền giờ là hàm tất định của dữ kiện tin cậy, không còn phụ thuộc vào lượt ngẫu nhiên của model. Bằng chứng là `model_disagrees` vẫn xảy ra ở 3/120 lượt, nhưng cả 3 lượt đều ra phiếu đúng.
- **Chi phí:** tổng chi phí không đổi, vì vẫn gọi model đúng một lần mỗi lượt. Chi phí trên mỗi lượt đạt giảm nhẹ vì có thêm 3 lượt đạt.
- **Bộ chấm xem trước** (`python evaluate.py`): trên fixture công khai P1, P2, pass^3 tăng từ 0,850 / 0,875 lên 1,000 / 1,000. Trước ST2, P1 nằm đúng ngưỡng 0,85 của R7.

### Khi nào nên để model quyết số, khi nào không

- **Không nên** khi con số có **công thức tất định từ dữ kiện có cấu trúc** (bồi thường theo điều khoản, thuế, phí), và khi sai thì mất tiền thật hoặc lách được quy trình (ngưỡng duyệt). Ở đây model không thêm thông tin nào mà công thức chưa có, chỉ thêm rủi ro: 6% lượt quên một số hạng, và dễ bị chữ trong dữ liệu kéo số lên hoặc xuống. Code tính thì rẻ hơn, kiểm thử được, và giải thích được với người duyệt.
- **Nên** khi đầu vào **không có cấu trúc** và cần phán đoán: hiểu lời khách để chọn lý do bồi thường, phân loại khiếu nại, tóm tắt chứng từ cho người duyệt, soạn câu giải thích cho khách. Ngay cả khi đó, model chỉ nên đưa ra **đề xuất có kiểm**: code ràng buộc khoảng giá trị, người duyệt chốt khi số lớn, và theo dõi tỉ lệ lệch (`model_disagrees`) để phát hiện khi model đổi.
- **Quy tắc rút ra:** code quyết những gì kiểm được bằng luật; model làm những gì luật không viết ra được; con người duyệt những gì vượt ngưỡng rủi ro.
