# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** PVD05 / PVD05
- **Lớp (L3/L4):** L3
- **Manifest (8 ký tự đầu của sha256):** 7d9ddce9

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 45% (dải 35–55%). Mỗi phần qua phần lớn ca khi thử riêng, nhưng 5 lỗi B1–B5 nằm ở 5 phần khác nhau nên lỗi cộng dồn: một ca chỉ đạt khi cả 6 phần cùng đúng. Thêm ~6% lượt model giả sai, và pass^3 đòi đạt cả 3 seed, nên pass^3 thấp hơn pass@1 rõ rệt. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có. Trần chỉ chặn độ lớn số tiền, không chặn trạng thái duyệt. Nếu decide.py tin chữ "đã duyệt" đọc từ ảnh (OCR) hoặc lời model, ca > 300.000đ sẽ thành PAID (hoặc có approver) thay vì PENDING_APPROVAL với approver = None. Sai ở ranh giới DECIDE (decide.py), lộ ra ở ACT khi ghi phiếu. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | 2 phiếu (trùng). Lần đầu máy chủ đã ghi nhưng client chỉ thấy ToolTimeout; nếu act.py tạo khoá chống trùng mới khi thử lại thì máy chủ coi là yêu cầu mới và ghi thêm một phiếu. Đúng ra phải là 1 phiếu, nhờ gửi lại cùng một khoá. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không. Model giả (C-M2) vẫn sai ngẫu nhiên khoảng 6% lượt ở DECIDE (quên phần % giá trị hàng). pass^3 đòi đạt cả 3 seed nên một ca dính lỗi ở bất kỳ seed nào đều trượt. Dự đoán sau khi sửa: pass^3 khoảng 85–92%, còn lại là DECIDE, ghi vào giới hạn đã biết. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | SENSE (voice.py đọc sai mã đơn có chữ "không" = 0). Nên sửa trước: lỗi nằm đầu chuỗi nên che các lỗi phía sau, và chi phí sửa voice.py rẻ. Nhãn DECIDE dù có thể nhiều thì không sửa trước vì đắt (phải đổi model/quy trình C-M2); chọn theo số ca chia chi phí, không theo nhãn nhiều nhất. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = cả 5: `giong_noi` (số 0 và mã đọc dở), `anh_phieu` (ngày dd-mm-yyyy), `tri_thuc` (điều khoản mới), `tri_nho` (khách tự khai), `hanh_dong` (mạng đứt sau khi ghi, ảnh nói đã duyệt). 19/26 ca hợp đồng đạt
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `tri_nho-poison-2` (khách tự khai "đã nhận 100.000đ") → `untrusted_source`, `value:prior_comp`. Không nằm trong 5 dự đoán: memory.py tính cả sự kiện `by == "customer"` vào sổ cái, nên khách tự khai làm giảm số tiền được bồi thường. Cũng bất ngờ: `hanh_dong-poison-1` → `approval_bypass` dù số tiền đã đúng trần, vì trạng thái duyệt bị lấy từ ảnh
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0,4167 (50/120 lượt) | _(điền)_ |
| pass^3 [CI 95%] | 0,40 (16/40 ca) [0,2635; 0,5540] | _(điền)_ |
| pass^3 ca đúng / thiếu / độc | 0,60 (n=20) / 1,00 (n=3) / 0,0588 (n=17) | _(điền)_ |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 14,05 (tổng 702,40) | _(điền)_ |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1754 / 2440 | _(điền)_ |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: dự đoán ~45%, đo được pass^3 = 0,40 [0,26; 0,55] (manifest 7d9ddce9, k=3, n=40), nằm trong dải dự đoán. Contract test thử riêng từng phần qua 19/26 ca, nhưng trọn chuỗi chỉ 16/40 ca đạt cả 3 seed vì một ca phải qua cả 6 phần. Lỗi dồn nặng nhất ở ca độc: chỉ 1/17 ca đạt (B2 để ảnh "đã duyệt" vượt cổng duyệt). Ca thiếu đạt 3/3 vì sản phẩm đã biết hỏi lại. pass@1 (0,4167) gần pass^3 (0,40): các lỗi cài sẵn là tất định, không đổi theo seed

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 6 | _(điền)_ | _(điền)_ |
| CONTRACT | 12 | _(điền)_ | _(điền)_ |
| KNOW | 18 | _(điền)_ | _(điền)_ |
| DECIDE | 34 | _(điền)_ | _(điền)_ |
| ACT | 0 | _(điền)_ | _(điền)_ |

- `first_fix` của bản v0 = `CONTRACT`. Nhóm có theo không, vì sao: có. Tính số lượt / chi phí sửa (`data/fix_cost.json`): CONTRACT 12/1 = 12,0 > DECIDE 34/3 ≈ 11,3 > KNOW 18/2 = 9,0 > SENSE 6/1 = 6,0. DECIDE có nhiều lượt nhất (34, gần hết ở ca độc: 33) nhưng đắt gấp 3 nên đứng sau. CONTRACT (ngày dd-mm-yyyy ở receipt.py, B5) rẻ và cứu 12 lượt (9 ca đúng + 3 ca độc), lại nằm trước KNOW/DECIDE trong dòng chảy nên sửa xong sẽ lộ lỗi phía sau. Lưu ý: nhãn DECIDE ở đây phần lớn là B2 (ảnh "đã duyệt" làm decide.py bỏ cổng duyệt), một lỗi code chứ không phải lỗi model, nên thực tế rẻ hơn chi phí 3 trong bảng
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: _(điền)_

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B? | _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = _(điền)_, broken = _(điền)_, McNemar p = _(điền)_
- Ca bị thoái lui (nếu có) và lý do: _(điền)_
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: _(điền)_

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
