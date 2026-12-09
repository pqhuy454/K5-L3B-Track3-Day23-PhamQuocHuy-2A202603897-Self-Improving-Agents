# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | `mock`; model ghi trong trace là `qwen/qwen3-coder-30b-a3b-instruct` (mode mock không gọi mạng, 0 USD). |
| Lý do chọn ngưỡng trước val | Val chỉ có 40 cặp nên mỗi bài đổi kết quả đáng kể: `min_net_gain = 4` (b − c ≥ 4, tương đương +10 pp) để loại cải thiện do dao động. `max_broken = 2` để tăng ròng không che việc phá vỡ bài khác. `max_protected_broken = 0` và `max_critical = 0` vì không chấp nhận làm hỏng bài quan trọng hay lỗi chạy nghiêm trọng. `max_token_increase_pct = 20` để tránh cải thiện bằng cách nhồi thêm context. `require_significance = false`, `alpha = 0.10`: luôn báo p và CI nhưng không dùng p làm điều kiện, vì với 40 cặp McNemar có ít sức mạnh. Ngưỡng được chốt trước khi có ứng viên và trước khi xem kết quả val. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không. `results/candidate.json` có `used_example: false` và `edited_by_human: false`. Ứng viên tạo từ `submission/idea.json` bằng `python run.py propose`. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 46105af53811d6f491c73241b75e10514e537cd8e53395433bf4e82fb0096cfe |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 10 pp |
| Dự đoán Δtoken | 12 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 18 / 9 / 2 / 11 |
| Hồi quy protected | 1 |
| Δpass | 17,50 pp |
| McNemar exact p | 0,0654 |
| Khoảng tin cậy 90 % | 5,00 đến 30,00 pp |
| Δtoken | 10,29 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Cả 3 tác vụ của cụm `dedupe:edge_order` (`dev-dedupe-0ca8583033`, `dev-dedupe-8b4a15e2ea`, `dev-dedupe-d3da4beb4a`) có `issue.md` cùng yêu cầu. Câu 1 ("keep the first occurrence … in encounter order; do not sort") dựa trên "Keep the first occurrence of each item in encounter order"; nguồn dev `dev-dedupe-0ca8583033/src/minilib.py` dùng `sorted(set(items))` nên vi phạm. Câu 2 ("items may be lists … avoid set()") dựa trên "Accept lists as items"; `set()` không nhận list (không hashable). Câu 3 ("apply reverse after deduplication and drop the configured sentinel") chỉ nhắc lại "support reversing the output" và "Drop the configured sentinel" trong issue. Phần này không có bằng chứng lỗi trực tiếp, vì nguồn dev đã lọc sentinel. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | `REJECT` vì đúng một lý do: `c_protected = 1` vượt `max_protected_broken = 0`. Các ngưỡng khác đạt: tăng ròng b − c = 7 ≥ `min_net_gain` 4; c = 2 ≤ `max_broken` 2 (bằng ngưỡng vẫn đạt); critical 0 ≤ `max_critical` 0; Δtoken +10,29 % ≤ `max_token_increase_pct` 20 %. `require_significance` tắt nên p = 0,0654 không dùng để quyết định. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán Δpass +10 pp, đo +17,5 pp (CI 90 % [5, 30] pp), tức thấp hơn thực tế 7,5 pp. Dự đoán Δtoken +12 %, đo +10,29 %, tức cao hơn thực tế khoảng 1,7 điểm phần trăm. Dự đoán chỉ tính họ `dedupe`, nhưng cải thiện còn xuất hiện ở các họ khác. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | 9 bài b: 4 `dedupe` (`val-dedupe-3c9820757d`, `val-dedupe-461eceb584` protected, `val-dedupe-74750e9483`, `val-dedupe-830cba7bf4`), 1 `merge_config` (`val-merge-config-ab1d9cd77f`), 1 `normalize_name` (`val-normalize-name-9e8f1ddaab`), 1 `paginate` (`val-paginate-2f5a39369a`), 1 `parse_ts` (`val-parse-ts-8ddd7cdd5c`), 1 `round_money` (`val-round-money-a9c0827bec`). 2 bài c: `val-normalize-name-3840694b19` (`normalize_name`, protected) và `val-paginate-cc75e65985` (`paginate`). Hai bài c nằm ngoài họ `dedupe`, nên lesson về `dedupe` có ảnh hưởng ngoài mục tiêu. Nguyên nhân chưa được kiểm chứng: tôi chưa phân tích trace của các bài này. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Chỉ 40 cặp, khoảng 5 bài mỗi họ, nên mỗi bài đổi kết quả làm Δpass đổi 2,5 pp và CI rộng. Chỉ chạy một lượt (mock). Thiên lệch chọn ứng viên thấp ở lượt này vì chỉ có một ứng viên và ngưỡng khóa trước; nhưng nếu thử thêm ứng viên rồi chọn theo val thì val không còn độc lập. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | CHƯA ĐO. |
| Bước tiếp theo và cách kiểm chứng | Không sửa ứng viên này. Phân tích trace của hai bài c để xác định câu nào của lesson gây ra, rồi viết ứng viên mới hẹp hơn (có thể là một skill riêng cho `dedupe` thay vì sửa prompt chung). Kiểm chứng trên một tập chưa dùng để chọn, không phải val này, với tiêu chí c_protected = 0. |
