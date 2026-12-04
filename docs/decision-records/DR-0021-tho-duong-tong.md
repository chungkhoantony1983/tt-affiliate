# DR-0021: Video giới thiệu thơ Đường – Tống (chủ đề "Bài tập, chia sẻ")

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| 🟡 Chờ duyệt | 2026-12-04 | Claude (theo yêu cầu người dùng) | Người dùng |

Capability: `video-render` (nội dung không bán hàng, cùng nhóm với video bài tập) · Cấp: M

---

## 1. Bối cảnh

Người dùng muốn có loạt video giới thiệu các bài thơ Đường, Tống hay được trích trong phim ngắn Trung Quốc (thể loại xuyên không). Mỗi video gồm: tên bài, tác giả, bối cảnh ra đời, nguyên văn chữ Hán + phiên âm Hán Việt, dịch nghĩa, ý nghĩa. Kiểu hình: bảng trắng có bàn tay cầm bút viết (giống video mẫu người dùng gửi), giọng nam miền Bắc trẻ trung (edge-tts `vi-VN-NamMinhNeural`).

## 2. Quyết định

1. **Module riêng `poetry.py`**, chạy độc lập như `exercise.py` nhưng **không import `demo.py`** (chỉ cần Pillow, imageio-ffmpeg, edge-tts — đều có trong `requirements-demo.txt`, chạy được trên Python 3.9 của `.venv`).
2. **Nội dung do người duyệt, không gọi LLM**: toàn bộ chữ trên hình và lời đọc nằm trong `content/poetry/poems.json` (giống `exercise_curriculum.json`), để không bịa năm, tên người, dịch nghĩa.
3. **Danh sách bài** ở tab `Poetry` của Google Sheet dự án (cột `id`, `dot`, tên, chữ Hán, tác giả, triều đại, năm, thể loại, câu nổi bật, `status`, `video_folder`). Đợt 1 = 8 bài có nội dung đầy đủ trong `poems.json`.
4. **Khung 1080×1920, 30 fps**; vùng chữ x 96–984, y 290–1640 để tránh thanh nút bên phải và chú thích ở đáy của TikTok.
5. **Độ dài mỗi cảnh theo lời đọc**: cảnh dài bằng lời đọc + 0,9 s; nét vẽ được kéo chậm tối đa 1,6 lần khi lời đọc dài hơn nhiều.
6. **Âm thanh**: lời đọc edge-tts; nhạc nền ngũ cung tự tạo (3 bản `calm`, `upbeat`, `epic` trong `content/poetry/assets`), tự hạ khi có lời đọc (sidechain); tiếng bút rất nhỏ, chỉ khi bàn tay đang viết. Chuẩn âm lượng −16 LUFS.
7. **Tài nguyên kèm theo** (`content/poetry/assets`): Fira Sans và Noto Serif SC (cắt bớt còn GB2312 + chữ trong `poems.json`), giấy phép OFL; ảnh bàn tay cắt từ video mẫu của người dùng.
8. **Thư mục kết quả**: `VIDEO_ROOT/sport/<YYYYmmdd_HHMMSS>_tho-<id>/` gồm `video.mp4`, `post.txt`, `script.json` (chỉ `caption`, `hashtags`, `tts_provider` cho Studio), `poem.json`, `narration.json`. Không có `product.json` nên Studio tự liệt kê ở chế độ "Chỉ xem" (tiêu đề + caption để sao chép). Bấm đúp `scripts/tao-video-tho.command` để tạo mọi video còn thiếu. Tiến độ ghi ở `content/poetry/state.json`.

## 3. Lệnh

```bash
.venv/bin/python poetry.py --list
.venv/bin/python poetry.py --poem tuong-tien-tuu        # 1 bài
.venv/bin/python poetry.py --all                         # mọi bài chưa có video
.venv/bin/python poetry.py --poem ID --force             # làm lại
.venv/bin/python poetry.py --poem ID --still 3           # xem trước khung cảnh 3 (không đọc giọng)
# --voice none: không lời đọc · --output-dir DIR · POETRY_VOICE_RATE / POETRY_VOICE_PITCH để chỉnh giọng
```

## 4. Thêm bài mới

Thêm một mục vào `poems.json` (theo mẫu 8 bài có sẵn: `hook`, `author`, `context`, `lines` = [chữ Hán, Hán Việt, dịch nghĩa], `meaning`, `outro_say`, `draw`, `music`). Hình vẽ có sẵn: `terrace`, `wine`, `friends`, `two_friends`, `cup`, `timeline`, `moon_window`, `house_moon`, `desert`, `peony`, `pavilion`, `sword`, `moon_big`, `two_moon`, `boat`. Chữ Hán ngoài bảng GB2312 cần cắt lại font (xem § 2.7).

## 5. Chưa làm

- Duyệt/đăng qua Studio (`--approve`, Drive) cho thư mục thơ.
- Tự ghi `status`/`video_folder` về tab `Poetry`.
- Nội dung đầy đủ cho các bài đợt 2–4 trong tab `Poetry`.
