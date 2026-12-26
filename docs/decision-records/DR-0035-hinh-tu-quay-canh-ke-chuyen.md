# DR-0035: Cảnh kể chuyện dùng được hình/clip tự quay

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Áp dụng (2026-12-27) | 2026-12-27 | Người điều phối | Người dùng báo lỗi trực tiếp (#164) |

Issue: #164. Thay phần "chỉ cảnh `product`" của **DR-0029**; phần còn lại giữ nguyên.

## Bối cảnh

Video kiểu `story` có nhiều cảnh `kind = story`. DR-0029 chỉ cho gán hình tự quay ở cảnh `product`, nên trong một video thật 3/5 clip bị bỏ (`[OWN_MEDIA_SKIPPED]`) và bước soạn bố cục không có chỗ chọn lại.

## Quyết định

- `own_media` hợp lệ ở cảnh `product` và `story`. Cảnh `cta` vẫn dùng ảnh sản phẩm.
- Thứ tự hình của cảnh `story`: clip `canh_*` → ảnh nhân vật `canh_*` → `own_media` → ảnh sản phẩm. Ảnh nhân vật là file người vận hành tải riêng cho cảnh, sau khi dựng, nên được ưu tiên; Studio nhắc khi nó che hình tự quay.
- Cảnh `story` có `own_media` không đòi ảnh nhân vật (`prompts.txt`, `needs_images`).
- Ô chọn hình hiện khung hình của clip. Khi chọn hình tự quay, ô "Ảnh cảnh này" ẩn đi vì không có tác dụng.
- Chi phí $0, không thêm lượt AI.
