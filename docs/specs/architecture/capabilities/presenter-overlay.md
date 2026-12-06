# Capability: presenter-overlay (người dẫn ở góc video)

> **Trạng thái**: 📋 thiết kế theo DR-0024 (chờ duyệt, chưa có code). Quyết định và lý do:
> `docs/decision-records/DR-0024-nguoi-dan-o-goc-video.md`.
>
> **Vì sao là spec riêng, không phải một mục trong `video-render.md`**: người dẫn cắm vào **ba** bộ dựng khác nhau
> (`video_motion.py` cho sản phẩm/chủ đề, `travel.py`, `exercise.py`), có cấu hình riêng (`content/presenters/`),
> kho ảnh ngoài repo, và ở GĐ2 có provider trả tiền + ngân sách. `video-render.md` chỉ giữ một mục trỏ sang đây.

---

## Overview

| | |
|--|--|
| **Input** | Thư mục video đã có audio (`audio_N.mp3`), `script.json → presenter`, `content/presenters/<id>.json`, ảnh trong `PRESENTER_DIR` |
| **Output** | `video.mp4` có ô người dẫn ở góc; dòng nhãn AI trong `post.txt`; file tạm `_presenter_*.png` (Drive bỏ qua) |
| **Giọng** | Không tạo giọng. Dùng nguyên audio của video; người dẫn chỉ hiện khi giới tính khớp giọng (C-0024-2) |
| **Cost** | GĐ1: $0, 0 lượt Gemini/Groq. GĐ2 (lip-sync): theo provider, có trần `PRESENTER_BUDGET_USD` |
| **Chạy ở đâu** | GĐ1 chạy được mọi nơi. GĐ2 chỉ chạy trên máy nhà (cloud bị proxy chặn các API này) |

## Nhân vật (`content/presenters/<id>.json`)

| Trường | Ý nghĩa |
|--------|---------|
| `id` | Trùng tên file, chữ thường + `-` |
| `name`, `role` | Tên hiển thị trên Studio; vai luôn là "dẫn chuyện", không chứng thực (C-0024-1) |
| `gender` | `male` / `female`, dùng để so với giọng video |
| `age_group` | `young` / `middle` (chỉ để hiển thị; GĐ1 không so tuổi, DR-0024 Q-8) |
| `applies_to` | Tập con của `product`, `topic`, `travel`, `exercise` |
| `images[]` | `{file, sha256, crop:[x0,y0,x1,y1]}`; `file` là tên trong `PRESENTER_DIR/<id>/`, không có `/` hay `..` |
| `default_image` | Chỉ số ảnh mặc định |
| `shape`, `size` | `circle` (mặc định) / `rounded`; 220–400 px |
| `positions` | Thứ tự ưu tiên: `top_left`, `top_right`, `mid_left`, `mid_right` |

Ảnh: `PRESENTER_DIR` (mặc định `VIDEO_ROOT/_nguoi_dan/`), không commit (C-0024-4). Mọi ảnh trong một JSON là cùng một gương mặt (C-0024-3).

Nhân vật ban đầu và giọng tương ứng: xem DR-0024 § 2.1.

## Cài đặt theo video (`script.json → presenter`)

```json
{"id": "chang-trai-san-pham", "image": 0, "position": "auto", "layout": "goc", "on": true}
```

- Không có trường này hoặc `on: false` = không có người dẫn, lệnh FFmpeg giống hệt trước DR (D-11).
- Video mới: chỉ điền khi `PRESENTER_AUTO=1` và có đúng một nhân vật hợp `applies_to` + giới tính giọng.
- Đổi bằng Studio (`PUT /api/studio/videos/{folder}` trường `presenter`) rồi "Dựng lại video" (`--render-only`, 0 TTS).

## Luật hiển thị

1. **Giọng**: sản phẩm/chủ đề/bài tập so `voice_persona` (`nu_nam` = nữ, `nam_bac` = nam); du lịch so `script.json → voice` với `audiences/<mã>.json → voices.edge.<gender>.voice`. Lệch → không hiện, `[PRESENTER_SKIPPED] voice_mismatch`.
2. **Cảnh**: mọi cảnh trừ `cta` (sản phẩm) và cảnh thẻ chữ du lịch (`provider: card`).
3. **Vị trí**: ô đầu tiên trong `positions` (hoặc vị trí người vận hành chọn) nằm trong vùng an toàn DR-0003 (`y` 240–1570, `x` 60–1020, `x ≤ 890` khi `y ≥ 1000`) và không giao khung bao của lớp chữ nào trong cảnh. Không ô nào hợp → cảnh đó không có người dẫn, `[PRESENTER_HIDDEN] scene=N` (C-0024-6).
4. **Chuyển động GĐ1**: thở nhẹ (phóng 1,00 ↔ 1,02, chu kỳ 4 s), viền sáng khi audio có tiếng. Tất định.
5. **Lỗi**: thiếu ảnh, lệch hash, JSON hỏng, `id` lạ → dựng không có người dẫn, log `[PRESENTER_SKIPPED] <lý do>`, không bao giờ làm hỏng dựng (C-0024-5).
6. **Lời**: khi có người dẫn, câu kiểu "tôi đã dùng / đã đi", "I tried / I visited / I've been" → `[PRESENTER_CLAIM]`, Studio gắn cờ, Duyệt 409 / `--approve` exit 4 cho tới khi sửa (C-0024-1).
7. **Nhãn AI**: `post.txt` có dòng "Video có người dẫn do AI tạo … BẮT BUỘC bật nhãn 'Nội dung do AI tạo'".

## Điểm cắm trong code

| Bộ dựng | Chỗ chèn | Ghi chú |
|---------|----------|---------|
| `video_motion.render` (sản phẩm, chủ đề) | Bước đốt chữ sau khi nối, thêm một `overlay` cuối trước `format=yuv420p[vout]` | Khung chữ lấy từ `static` + `layers` của từng cảnh (`demo._motion_scene`) |
| `travel.render` | Lệnh dựng từng cảnh (cùng chỗ chồng `_base_overlay` + phụ đề) | Giữ lệnh nối `-c:v copy` |
| `exercise.render` | Sau `[vout]`, trước khi mã hoá | Tránh khung góc quay (`_angle_panel_box`) và chữ `_overlay` |
| `presenter.py` (mới) | Đọc/kiểm JSON + ảnh, cắt tròn, chọn vị trí, sinh filter | Không import `demo.py` (như `video_motion.py`) |

Không đụng: `app.html`, `poetry.py`, `capcut_export.py`.

## GĐ2: lip-sync (chưa làm, chờ DR-0024 Q-4)

| Biến | Mặc định | Ý nghĩa |
|------|----------|---------|
| `PRESENTER_LIPSYNC` | `none` | `hedra` / `fal_omnihuman` / `sadtalker_local` / `none` |
| `PRESENTER_BUDGET_USD` | chưa chốt | Trần chi mỗi tháng; sổ `storage/presenter-spend.json` |
| `PRESENTER_LIPSYNC_TIMEOUT_S` | chưa chốt | Quá thời gian → GĐ1 |

- Chỉ cho cảnh người dẫn hiện to (hook; CTA nếu được duyệt). Cache `PRESENTER_DIR/_cache/<sha256(ảnh+audio+provider)>.mp4`; dựng lại không gọi lại.
- Mọi lỗi, hết tiền, quá giờ → GĐ1 cho cảnh đó, `[LIPSYNC_FALLBACK] <lý do>` (C-0024-5, C-0024-7).
- Bảng giá và ước tính $/video: DR-0024 § 1.1 (giá bên thứ ba, kiểm lại trước khi trả tiền).

## Kiểm

- `scripts/selfcheck_presenter.py` (ảnh giả, không cần ảnh người thật): vị trí, giao khung chữ, lỗi ảnh/hash/JSON.
- Khung hình: `scripts/review_frames.py <thư mục>`; dựng trên bản sao bằng skill `sandbox-render`.
- Cách thêm nhân vật, bật cho một video: skill `/nguoi-dan` (`agent/commands/nguoi-dan.md`).

## Bố cục `xen_ke` (GĐ2, theo clip mẫu 02)

`layout: "goc"` là ô nhỏ suốt video (GĐ1). `layout: "xen_ke"` theo clip mẫu 02 (`/mnt/project-files/clip-mau/mau-02/cong-thuc.md`): người dẫn toàn màn hình ở hook và 1–2 s đầu mỗi chương, một khung chia đôi (minh hoạ trên 55%, mặt dưới 45%) ở cảnh thứ hai, còn lại là minh hoạ không có mặt người. `xen_ke` chỉ dùng khi đã có clip lip-sync cho mọi đoạn toàn màn hình; thiếu thì cả video dùng `goc` (DR-0024 Q-7, Q-12).
