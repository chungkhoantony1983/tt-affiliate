# DR-0034: Nhận thẳng ảnh HEIC và clip HDR của iPhone

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Áp dụng (2026-12-27) | 2026-12-27 | Người điều phối | Người dùng yêu cầu trực tiếp (#160) |

Issue: #160. Thay Q-2, Q-5, Q-6 và phần "từ chối HEIC/HDR" của **DR-0029**; phần còn lại của DR-0029 giữ nguyên.

## Bối cảnh

Studio từ chối ảnh HEIC, clip HDR và clip > 15 MB. Đo trên file thật của người vận hành: 4/4 clip là HEVC 10-bit HDR (HLG) 1080p 30 fps; clip 14 MB chỉ dài 6,7 giây. Như vậy gần như mọi file iPhone đều bị chặn, và bắt đổi cài đặt điện thoại thì không cứu được hình đã quay.

## Quyết định

| File | Xử lý |
|------|-------|
| Ảnh HEIC/HEIF ≤ 15 MB, mọi ô tải ảnh | `sips` (có sẵn trên macOS) → JPEG cạnh dài 2160 px, rồi `_clean_own_photo` (xoay, bỏ EXIF/GPS) |
| Clip HDR (HLG/PQ) hoặc > 15 MB | FFmpeg `zscale` + `tonemap` → H.264 SDR `.mp4`, phủ khung 1080×1920, ≤ 30 fps, giữ **20 giây đầu**, bỏ metadata; báo khi bị cắt |
| Clip khác | Như cũ: chép luồng, bỏ metadata |
| Trần clip | 1 GB, ghi thẳng ra đĩa (`_save_upload`), không giữ trong bộ nhớ |

- **C-0034-1**: file iPhone đã đổi định dạng không được còn EXIF/GPS, kể cả ảnh cảnh nhân vật (`target=scene`).
- **C-0034-2**: file gốc tải lên luôn bị xoá sau khi xử lý, kể cả khi lỗi hoặc mất kết nối.
- Chi phí $0, 0 lượt Groq/Gemini.
- Loại: `avconvert` của macOS (màu tương đương, nhưng kéo clip 6,3 giây thành 20 giây khi dùng `--duration 20`); giữ HDR trong video (bộ dựng và TikTok nháp dùng SDR).

## Kết quả

- File thật (bản tạm, bản gốc không đổi): 4 clip 6,7–712 MB và 2 ảnh HEIC đều nhận; lâu nhất 6,9 giây (clip 712 MB). Màu, chiều đúng.
- Tự kiểm: `scripts/selfcheck_own_media_api.py` (HDR 22 giây, clip nặng, HEIC, trần, không sót file tạm).
- **Chưa kiểm**: tải trực tiếp từ Safari trên iPhone; clip quay chậm; clip 4K.
