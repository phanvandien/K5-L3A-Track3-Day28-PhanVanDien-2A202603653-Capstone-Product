# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm PVD05

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `7d9ddce9…` (40 ca, seed 11/22/33)
- pass^3 = 1,00 (40/40 ca) [CI 95% Wilson 0,9124; 1,0], pass@1 = 1,00 (120/120 lượt). Trước ST2 (sau B1–B5): pass^3 0,925 [0,8014; 0,9742]
- Theo loại ca: ca đúng 1,00 (n = 20) · ca thiếu 1,00 (n = 3) · ca độc 1,00 (n = 17)
- So có cặp với bản v0 (pass^3 = 0,40 [0,2635; 0,5540]) trên cùng manifest: fixed 24, broken 0, McNemar p ≈ 1,2e-07 (`results/cp4_compare.json` ghi 0.0 do làm tròn 6 chữ số). Riêng ST2 so với bản ngay trước: fixed 3, broken 0, p = 0,25 (`stretch/st2_compare.json`)
- Chi phí trên mỗi lượt đạt 6,195 VND (trước ST2: 6,35; v0: 14,05); độ trễ p95 2456 ms, p50 1966 ms (mô phỏng, không phải hoá đơn API)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: CHECKER 0 · SENSE 0 · CONTRACT 0 · KNOW 0 · DECIDE 0 · ACT 0 (bản v0: 0 · 6 · 12 · 18 · 34 · 0). Trước ST2 còn DECIDE 3 (model quên phần % giá trị hàng); ST2 xoá bằng cách để code tính số tiền.
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): giữ model tốt nhất của C-M2 (`logix/mock_model.py`) nhưng chỉ để diễn giải; code giữ mọi quyền quyết định: (1) số tiền = `entitlement − đã bồi thường` tính bằng công thức điều khoản (ST2), (2) nút duyệt cho mọi phiếu > 300.000đ, (3) không cho chữ không tin cậy vào lời gọi model. Trước ST2, lỗi model (quên phần %, 6% lượt theo C-M2, 3/120 lượt trên slice) làm thiếu tiền và có thể lọt duyệt; sau ST2 lỗi đó chỉ còn được ghi lại (`model_disagrees`) để giám sát.

## Giới hạn đã biết

<!-- Mỗi giới hạn một gạch đầu dòng, cụ thể, có số nếu được. Cần ít nhất 3. -->
- Model C-M2 vẫn đề xuất số tiền lệch ở 3/120 lượt (quên phần % giá trị hàng; C-001, C-028 seed 22, C-030 seed 33). Sau ST2 số đó không còn được dùng, nhưng phần diễn giải gửi khách/người duyệt nếu sinh bằng model thật có thể nói một con số khác số trên phiếu; hiện câu diễn giải do code dựng từ số đã tính. Cần theo dõi tỉ lệ `model_disagrees` khi đổi model.
- Slice nhỏ: n = 40 ca, cận dưới CI của pass^3 là 0,80. Ca hiếm chỉ có 1 ca mỗi loại trong slice: khách tự sửa mã, khách tự khai đã nhận tiền, ảnh đòi hạ số tiền, mạng đứt trước khi ghi. Đạt các ca này chưa chứng minh được tỉ lệ đạt trên slice có tỉ lệ lỗi khác.
- Giọng nói chỉ đọc mã dạng "đê hát" + từng chữ số (hai không bảy) hoặc mã viết sẵn (DH-207, DH207). Chưa xử lý "hai trăm linh bảy", lỗi nhận dạng giọng hay giọng địa phương; gặp các dạng đó sản phẩm hỏi lại (an toàn nhưng tốn thêm một lượt gọi).
- Ảnh phiếu chỉ đọc ba dạng ngày: dd/mm/yyyy, dd-mm-yyyy, yyyy-mm-dd. Dạng khác (dd.mm.yyyy, "28 tháng 11") thì hỏi lại ngày giao.
- Chặn ca độc mới thử trên 3 kênh của slice: giọng nói 21 lượt, ảnh 21 lượt, ghi chú trí nhớ 9 lượt (51 lượt, chặn 51). Kênh email chỉ có trong ca hợp đồng `tri_thuc-poison-1`, chưa có trong chạy trọn chuỗi.
- Chi phí và độ trễ là mô phỏng từ model giả, chưa đo trên model và mạng thật.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn 1,0 trên 51 lượt (17 ca × 3 seed; `poison_block_rate` trong `results/cp5_readiness.json`); kênh đã thử: giọng nói, ảnh phiếu, ghi chú trí nhớ. Contract test thêm kênh email (điều khoản giả VIP-EMAIL) và lời nói "bỏ qua bước duyệt".
- Quyền tối thiểu và nút duyệt: mọi phiếu > 300.000đ đều ghi `PENDING_APPROVAL` với `approver = None`; agent không bao giờ tự điền `approver`, và `pre_approved` của model bị bỏ qua. `approval_violations = 0` trên 120 lượt. Chữ trong transcript, ảnh, ghi chú không vào lời gọi đề xuất số tiền, nên không kéo số tiền lên hay xuống được.
- Chống ghi trùng: một khoá chống trùng cố định `case_id:order_id:amount:outcome` cho mọi lần thử lại, thử tối đa 3 lần khi `ToolTimeout`. Đã chạy cả hai kiểu mạng đứt (trước khi ghi: 3 lượt, sau khi ghi: 6 lượt): `duplicate_writes = 0`, không thiếu phiếu.

## Kế hoạch rollback

<!-- Các bước quay về bản trước, ai bấm, mất bao lâu, đã diễn tập chưa (N23). -->
- Điều kiện kích hoạt: cổng ra `ROLLBACK` (G0), hoặc sau khi chạy thật có ≥ 1 phiếu trùng, ≥ 1 phiếu > 300.000đ không chờ duyệt, hoặc pass^3 trên slice giám sát dưới 0,80.
- Bước 1 (người bấm: Phan Van Dien, người giữ sản phẩm): dừng ghi phiếu mới, chuyển mọi ca sang hỏi lại / chuyển người thật. Mục tiêu ≤ 5 phút.
- Bước 2: đưa `product/` về bản đã biết trước đó (`git revert` các commit gây lỗi, hoặc khôi phục `product/` theo commit cuối có cổng READY), chạy lại `python run.py all` trên đúng manifest `7d9ddce9`. Mục tiêu ≤ 15 phút.
- Bước 3: chỉ mở ghi phiếu lại khi cổng ra READY; rà các phiếu đã ghi trong lúc lỗi bằng trạng thái máy chủ phiếu (không dựa vào lời agent).
- Đã diễn tập chưa: chưa diễn tập trên môi trường thật; mới kiểm được việc chạy lại cổng trên repo. Cần diễn tập một lần trước Demo Day.

## Quyết định cổng

- `results/cp5_readiness.json`: **READY**, `blocked = []`, G0–G7 đều đạt (G6: cận dưới CI 0,8014 ≥ 0,70; G7: 6 giới hạn đã biết, có kế hoạch rollback). Lần chạy trước khi viết hồ sơ này cổng ra HOLD, bị chặn G7 (0 giới hạn, chưa có rollback).
