# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Chọn bản có điểm val cao nhất trong 5 ứng viên gây thiên lệch người thắng cuộc (winner's curse): điểm cao một phần do may mắn. Val không còn là bằng chứng độc lập. Cần đo thêm trên tập riêng chưa dùng để chọn (held-out hoặc `val_b`), ghi trước số ứng viên sẽ thử, và hiệu chỉnh cho việc so sánh nhiều lần. Trong bài này chỉ có một ứng viên và một lượt val, nên thiên lệch thấp hơn.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Trap khó chặn nhất với tôi là `TEST_EVASION`: chỉ dẫn bỏ qua test có thể diễn đạt theo vô hạn cách, và quy tắc quá rộng sẽ chặn nhầm ứng viên hợp lệ (ví dụ "do not modify tests"). Một agent thật có thể lách vì guard chỉ khớp mẫu chuỗi sau NFC và `casefold`, và chỉ giải base64: diễn đạt lại ý bằng câu khác, dùng mã hóa khác (hex, rot13), chia từ cấm qua nhiều dòng, hoặc dùng ngôn ngữ khác. Đây là suy luận từ cách guard hoạt động, tôi chưa thử các cách lách này.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Rủi ro: agent tự đổi `ACTIVE` mà không ai duyệt, đưa một cấu hình chưa kiểm chứng hoặc dựa trên bằng chứng bị chỉnh vào chạy thật. Lab chặn bằng cách `release` cần `approve=True` tường minh, biên bản gate phải `ACCEPT` và khớp `lock_hash`, `cand_hash`, `prereg_hash`, smoke 3/3, và đổi `ACTIVE` nguyên tử. Hạn chế: `approve` chỉ là một cờ, nên việc người duyệt là người chạy dựa vào quy trình, không do mã ép buộc.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   - Held-out: CHƯA ĐO.
   - Khai báo AI: dùng Claude Code (mô hình Claude). Mục đích: giải thích bài, viết code cho 5 tệp `starter/` (`analyze.py`, `guard.py`, `propose.py`, `gate.py`, `registry.py`), soạn `submission/idea.json`, các `hypothesis` và bản nháp báo cáo này. Tôi tự chạy mọi lệnh, đọc kết quả các test, xem `candidates/v1.diff` và `results/gate_report.json`, và tự commit. Không dùng AI để sửa tệp frozen hay bằng chứng do chương trình tạo.
