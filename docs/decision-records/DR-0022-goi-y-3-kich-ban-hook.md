# DR-0022: Studio: gợi ý 3 kịch bản mở đầu (hook) và lấy thêm ảnh sản phẩm

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| 🟡 Chờ duyệt | 2026-12-05 | Dev (Issue #87) | Người dùng (đã duyệt kế hoạch) |

Capability: `video-render` · GitHub issue: #87 · Nhánh: `feat/issue-87-hook-concepts` · Cấp: M

## 1. Bối cảnh

Video tạo từ link TikTok thường chỉ có 1 ảnh. Nguyên nhân: TikTok chặn bằng captcha, `product_sources._og_info_fallback` chỉ đọc được `og_info` của link chia sẻ (1 ảnh, `partial=True`). Khi đọc được trang đầy đủ thì chỉ lấy `info["images"]`, bỏ ảnh SKU và ảnh trong phần mô tả. Với 1 ảnh, cảnh mở đầu (3-5 giây quyết định người xem ở lại) rất đơn điệu.

## 2. Quyết định

| # | Quyết định |
|---|-----------|
| Q-1 | Khi đọc được trang đầy đủ: lấy thêm ảnh SKU (`skus`/`sku_list`) và ảnh khối mô tả (`desc_blocks` loại `image`), ảnh gallery trước, khử trùng, tối đa 10 ảnh. Đường captcha/`og_info` giữ nguyên. |
| Q-2 | `demo.py --suggest-json FILE`: 1 lượt Groq (thử lại tối đa 1 lần, tức tối đa 2 lượt) trả 3 kịch bản mở đầu `{hook_style, hook, opening_line, visual, image_prompt}`. Studio gọi qua `POST /api/studio/suggest-concepts` (subprocess, timeout 90 giây). |
| Q-3 | Studio (Bước 2-3 tạo video sản phẩm): nút "Gợi ý 3 kịch bản mở đầu", 3 thẻ để chọn; người dùng chọn ảnh mở đầu (thành ảnh 1); "Dùng kịch bản này" lưu `concept`, gửi cùng `POST /create`. |
| Q-4 | `generate_script` nhận `product["concept"]` và bắt buộc cảnh 1 giữ đúng ý hook đã chọn. Không chọn kịch bản thì chạy như cũ. |

Chi phí: $0, mỗi lần bấm gợi ý tốn 1-2 lượt Groq miễn phí; không tốn lượt Gemini.

## 3. Ràng buộc

- **C-0022-1**: AI không nhìn được ảnh. Gợi ý chỉ dựa trên chữ (tên, giá, điểm nổi bật, ghi chú); người dùng tự chọn ảnh mở đầu.
- **C-0022-2**: Ảnh AI do người dùng tạo tay trong Gemini app theo `image_prompt` rồi tải lên; hệ thống không tự gọi tạo ảnh.
- Giữ C-0001-2 (API chỉ gọi `demo.py` bằng subprocess), C-0001-3 (ghi cần `X-Studio: 1`), C-0001-4 (không đổi `app.html`), C-0007-1/2 (giá, ảnh người dùng ưu tiên).

## 4. Bảng quyết định / DoD

| Ca | Mong đợi |
|----|----------|
| Groq trả concept hỏng / quá dài / kiểu lạ | Lọc, cắt độ dài, kiểu lạ thành `question`, tối đa 3 |
| Groq lỗi 2 lần | `--suggest-json` exit 1; API 502 với thông báo tiếng Việt |
| Thiếu `X-Studio` / tên trống / giá 1..999 | 403 / 400 / 400 |
| Tạo video có `concept` | Prompt kịch bản chứa kịch bản đã chọn; `concept` lưu trong `product.json` |
| Tạo video không có `concept` | Hành vi như cũ |
| Dữ liệu trang đủ ảnh SKU/mô tả | Ảnh được thêm sau ảnh gallery, không trùng, tối đa 10 |

DoD: `scripts/selfcheck_concepts.py`, `selfcheck_layout.py`, `selfcheck_motion.py` đều in OK.

## 5. Giới hạn

- Chưa kiểm cấu trúc dữ liệu SKU / `desc_blocks` trên link TikTok thật (không có link không bị captcha); code duyệt phòng thủ, có giới hạn độ sâu. Cần người vận hành thử 1 link đọc được trang đầy đủ.
- Chưa chạy thử giao diện bằng trình duyệt trong lần kiểm đầu.
