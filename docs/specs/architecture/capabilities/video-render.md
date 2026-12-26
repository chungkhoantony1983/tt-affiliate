# Capability: video-render

> **Mục đích**: Render video TikTok hoàn chỉnh (MP4, 1080x1920, 9:16)
> từ ảnh sản phẩm + voiceover audio + text overlays.

---

## Overview

| | |
|--|--|
| **Input** | `script JSON`, `image_paths[]`, `audio_path` (voiceover), `product data` |
| **Output** | `output.mp4` (1080x1920, H.264, AAC, 15-60s) |
| **SLA** | 1-3 phút/video (CPU render), < 30s (GPU) |
| **Cost** | $0 (FFmpeg local, chạy trên desktop nhà) |

---

## Workflow

```
[Inputs: script, images, audio]
        ↓
1. Download product images → local cache (storage/images/)
        ↓
2. Prepare images:
   - Crop to square (center crop)
   - Resize to 1080x1080
   - Place on 1080x1920 white/gradient background
        ↓
3. Generate voiceover audio:
   - edge-tts (free, Vietnamese) → default
   - OpenAI TTS API → fallback nếu cần quality cao
        ↓
4. Calculate slide durations:
   - Total duration = audio duration
   - Each image = total_duration / num_images
        ↓
5. Render với FFmpeg/MoviePy:
   - Slideshow từ images
   - Text overlays: hook (0-3s), tên SP, giá, CTA cuối
   - Voiceover track
   - Background music (volume 15%, optional)
   - Transitions: fade giữa slides
        ↓
6. Export: MP4, H.264, AAC, 1080x1920, FPS=30
        ↓
[Output: ~/Documents/tiktok_video/<product|sport|travel>/{job_id}/output.mp4 (thư mục cũ storage/videos vẫn được đọc)]
```

---

## Video Specifications

```
Format:     MP4
Codec:      H.264 (libx264)
Audio:      AAC, 44.1kHz, stereo
Resolution: 1080 × 1920 (9:16 portrait)
FPS:        30
Duration:   15-60 giây
Max size:   500MB (TikTok limit)
Bitrate:    ~4-8 Mbps video, 128kbps audio
```

---

## Text Overlay Rules

| Element | Vị trí | Timing | Style |
|---------|--------|--------|-------|
| Hook text | Top center, y=100 | 0-3s | Font 60px, màu vàng, stroke đen |
| Tên sản phẩm | Bottom, y=1300 | Toàn video | Font 45px, trắng, stroke đen |
| Giá / discount | Bottom, y=1420 | Toàn video | Font 55px, đỏ (#FF4444) |
| CTA text | Bottom center | Cuối 10s | Font 50px, trắng nền mờ |

---

## TTS Configuration

```python
# edge-tts (free, default)
EDGE_TTS_VOICE = "vi-VN-HoaiMyNeural"  # Giọng nữ Việt tự nhiên
EDGE_TTS_SPEED = "+10%"                # Hơi nhanh cho TikTok

# OpenAI TTS (fallback)
OPENAI_TTS_MODEL = "tts-1"
OPENAI_TTS_VOICE = "nova"
OPENAI_TTS_SPEED = 1.1
```

---

## File Structure

```
~/Documents/tiktok_video/<product|sport|travel>/  ← (thư mục cũ storage/videos vẫn được đọc)
└── {job_id}/
    ├── product_0.jpg      ← raw download
    ├── product_1.jpg
    ├── product_0_prepared.jpg  ← resized + bg
    ├── voiceover.mp3      ← TTS output
    ├── bg_music.mp3       ← optional background
    └── output.mp4         ← final video
```

---

## Error Handling

| Lỗi | Nguyên nhân | Xử lý |
|-----|-------------|-------|
| Image download fail | URL expired / network | Skip image, dùng ảnh còn lại |
| No images | E-commerce không có ảnh | Tạo solid color slide với text |
| Audio too short | TTS < 5s | Re-generate với voiceover_text dài hơn |
| FFmpeg error | Missing codec | Check `ffmpeg -codecs` và install |
| Output > 500MB | Video quá dài/quality cao | Giảm bitrate hoặc cắt bớt duration |

---

## Cost Notes

- **edge-tts**: Hoàn toàn miễn phí (Microsoft Edge TTS)
- **FFmpeg**: Miễn phí, chạy local trên desktop
- **OpenAI TTS**: $15/1M chars ≈ $0.002/video (500 chars/video)
- **Celery worker**: Chạy trên cùng desktop, không tốn thêm

---

## Dependencies

- `script-gen` → script JSON
- `ecommerce-sync` → image URLs
- FFmpeg (`apt install ffmpeg`)
- Python packages: `moviepy`, `Pillow`, `edge-tts`
- Storage path: `STORAGE_PATH` env var, `VIDEO_ROOT` (mặc định `~/Documents/tiktok_video`, gồm `product/`, `sport/`, `travel/`)

---

## Tạo mới, duyệt & sửa trên web (Studio) — DR-0001, DR-0007

> Áp dụng cho MVP `demo.py`. Quyết định và lý do: `docs/decision-records/DR-0001-video-review-studio.md` và `docs/decision-records/DR-0007-studio-tao-video-san-pham.md`.

### Bố cục giao diện (DR-0030)

- Màn rộng (≥ 1280 px): 3 cột danh sách · video (đứng yên khi cuộn) · chi tiết. 601–1279 px: 2 cột, video dính cao ≤ 45vh. ≤ 600 px: một cột, nút nổi "▶ Xem video", thanh dưới một hàng.
- Chi tiết chia tab theo loại: sản phẩm (Cảnh, Chữ đăng kèm, Nguồn & hình, Người dẫn), chủ đề (Cảnh, Chữ đăng kèm, Người dẫn), đang soạn bố cục (Cảnh, Chữ chung & nhờ AI viết lại); bài tập/thơ/hồ sơ đã duyệt/Tạo lỗi: không tab. Tab nhớ trong `localStorage`; lỗi `localStorage` vẫn chạy.
- Khung "Việc cần làm trước khi duyệt" liệt kê đúng các lý do làm nút Duyệt tắt (xác nhận hình, cờ soát lời, nguồn quá 30 ngày, `presenter_claims`, tick nhãn AI); gộp theo cảnh; bấm mục nhảy tới tab/khối. Điều kiện bật/tắt Duyệt không đổi so với trước DR.
- Lọc danh sách theo loại (Tất cả · Sản phẩm · Chủ đề · Du lịch · Bài tập, thơ) dựa trên `kind` mà `GET /videos` trả thêm (chỉ đọc); lựa chọn nhớ trong `localStorage`.

### Mở từ iPhone qua Tailscale (DR-0031)

- uvicorn vẫn chỉ nghe `127.0.0.1:8000`; `tailscale serve --bg 8000` (tailnet only, không Funnel) làm HTTPS và chèn `Tailscale-User-Login`. Dev-0 đo ngày 2026-12-23: serve giữ Host gốc, ghi đè/xoá header danh tính do client gửi.
- `HostGate` (ASGI ngoài cùng trong `creator_main.py`, chỉ đọc `host`): Host local (không kèm header Tailscale) → như cũ; Host = `STUDIO_REMOTE_HOST` + `Tailscale-User-Login` ∈ `STUDIO_REMOTE_USERS` → chỉ `/studio`, `/api/studio/*`, `manifest.webmanifest`, `studio-icon-*.png`, còn lại 404 (`/api/creator`, `/health`); Host khác, thiếu/lạ danh tính, `Tailscale-Funnel-Request` → 403; Host local kèm header Tailscale → 403. Ghi qua mạng từ xa phải có `X-Studio: 1`, `Sec-Fetch-Site` không phải cross/same-site, `Origin` khớp host.
- `POST /videos/{f}/presenter/lipsync` từ xa → 403 ("chỉ làm trên Mac"), không tạo job, không chạm sổ chi; estimate vẫn xem được. `studio.html` ẩn nút khi hostname không phải local.
- Giữ Mac thức: nền `caffeinate -i -w <pid uvicorn>` khi có request từ xa trong `STUDIO_AWAKE_IDLE_MIN` phút (mặc định 90) hoặc đang có job; `0` = tắt. Biến: `STUDIO_REMOTE_HOST`, `STUDIO_REMOTE_USERS`, `STUDIO_AWAKE_IDLE_MIN` (`core/config.py`, `.env.example`).
- Cài PWA: `manifest.webmanifest` + 2 icon, 6 thẻ `<head>`. Không service worker. Kiểm: `scripts/selfcheck_remote_host.py`.

### Luồng

```
[Tạo video mới trên Studio (DR-0007)]
http://127.0.0.1:8000/studio → bấm "+ Tạo video mới"
  → Bước 1: Chọn sản phẩm ("Dán link TikTok Shop" hoặc "Chọn dòng trên Google Sheet", dòng >= 2)
           → bấm "Lấy thông tin sản phẩm" (POST /api/studio/product-preview, $0)
  → Bước 2: Kiểm tra/sửa Giá sản phẩm (0 = ẩn giá, hoặc >= 1000 VND; có chữ đọc tiền tiếng Việt)
           & Tải/thay/xoá tối đa 10 Ảnh sản phẩm (POST/DELETE /api/studio/staging-image?slot=0..9)
  → Bước 3: Kiểm tra Tên sản phẩm, Kiểu video (story | simple), Điểm nổi bật, Danh mục, Ghi chú
           → bấm "Tạo video" (POST /api/studio/create → demo.py --create-json FILE)
                  │
                  ▼
demo.py … → render_video → [APPROVAL_MODE=web, mặc định] dừng, status=review, giữ thư mục
                  │
                  ▼  http://127.0.0.1:8000/studio  (service creator_main, bấm đúp scripts/mo-studio.command)
         Xem video → sửa caption / hashtag / hook / chữ cảnh / giá / lời đọc / ảnh
                  → "Dựng lại video" = demo.py --render-only DIR   (chỉ đọc lại câu đã sửa)
                  → "Duyệt & lưu"    = demo.py --approve DIR       (post.txt → Drive → status=done)
```

- `APPROVAL_MODE=terminal`: giữ cách cũ (`approval_step`, hỏi `y/n`). `--skip-approval`: duyệt luôn, không dừng.
- Tạo 1 video theo dòng bảng tính từ CLI: `demo.py --sheet-row <ROW>` (dòng `>= 2`, hỗ trợ kèm `--price`, `--images`, `--style`…).
- `--render-only` xoá `post.txt` cũ nếu có: video mới phải duyệt lại.
- `--approve` từ chối (exit 4) nếu `script.json` còn `needs_render` hoặc còn cảnh story thiếu ảnh.

### Dữ liệu trong thư mục video

| Trường / file | Ý nghĩa |
|---------------|---------|
| `script.json` → `tts_provider` | `gemini` hoặc `edge`: bộ giọng của video. Thư mục cũ không có thì đoán theo cài đặt hiện tại |
| `script.json` → `segments[i].audio_line` | Câu đã dùng để tạo `audio_i.mp3`. `line != audio_line` → câu cần đọc lại |
| `script.json` → `needs_render` | Studio đặt khi sửa hook/giá/lời đọc/chữ cảnh/ảnh. `render_and_check` xoá sau khi dựng |
| `product.json` → `images[k]` | URL, hoặc `anh_sp_{k+1}.<ext>` (ảnh tải lên, nằm trong thư mục video; C-0007-3) |
| `product.json` → `sheet_row` | Số dòng nguyên (`>= 2`) trên Google Sheet / CSV nếu tạo từ dòng bảng tính, hoặc `null` nếu tạo từ link rời |
| `canh_N.<ext>` | Ảnh cảnh story N (tải lên từ Studio hoặc chép tay) |
| `storage/studio-logs/<thư mục>.log` | Log của job Studio gần nhất (`create.log` cho job tạo mới). Nằm ngoài thư mục video để không bị tải lên Drive |
| `storage/studio-logs/staging/` | Thư mục tạm chứa `anh_sp_{1..3}.<ext>` và `slots.json` khi chuẩn bị tạo video mới; tự dọn sạch sau khi `demo.py` chép vào thư mục video |

Cột `status` trên Sheet thêm giá trị `review` (đã dựng, chờ duyệt trên web).

### Quy tắc giọng đọc (C-0001-1) & Giá / Ảnh đầu vào (C-0007-1..3)

- Một video chỉ dùng một bộ giọng. `revoice_changed()` đọc lại các câu đã sửa bằng `tts_provider` của video.
- Tạo hết file mới (`_new_audio_i.mp3`) rồi mới thay. Lỗi ở bất kỳ câu nào → xoá file tạm, **không đổi audio nào**, exit 3.
- Studio khi đó đưa lựa chọn `--revoice-all edge`: đọc lại toàn bộ bằng edge-tts, `tts_provider=edge`.
- Mỗi câu sửa trên video Gemini = 1 lượt (free tier 10 lượt/ngày). Video tạo mới dùng khoảng 4 lượt. Trang hiện số lượt trước khi tạo/dựng.
- Giá sản phẩm do người dùng nhập/sửa trên Studio (kể cả `0` để ẩn giá) luôn ghi đè giá từ Google Sheet và TikTok Shop; `autofill_row` không ghi đè lại giá này (C-0007-1). Khi tạo từ dòng Sheet và sửa giá, `demo.py` cập nhật ngược `price` mới lên dòng tương ứng trên Google Sheet / CSV.
- Giá hợp lệ chỉ nhận `0` (ẩn giá) hoặc số nguyên `>= 1000` (VND); mọi giá âm hoặc nằm trong khoảng `1..999` bị từ chối với HTTP 400 ở cả `POST /create` và `PUT /videos/{folder}` (C-0007-2).

### API (`backend/app/api/studio.py`, prefix `/api/studio`)

| Method | Path | Việc |
|--------|------|------|
| GET | `/videos` | Danh sách thư mục có `video.mp4` hoặc đang soạn bố cục (`script.json → stage`), nhãn `layout` ("Đang soạn bố cục") / `review` ("Chờ duyệt đăng") / `needs_images` / `approved` / `view_only`, cộng hồ sơ `VIDEO_ROOT/_approved/<tên>/` chưa có thư mục thật cùng tên với nhãn `archived` ("Đã lưu trên Drive", DR-0026) |
| GET | `/videos/{folder}` | Chi tiết: caption, hook, giá, từng cảnh (kèm `clip_name`, `clip_url`, `has_clip`, `has_image`, `image_has_text`, `clip_warning`, `scene_duration`), ảnh, bộ giọng, `needs_render`, `is_legacy_render`, `has_ai_content` |
| GET | `/videos/{folder}/video`, `/files/{name}` | Phát video; ảnh `canh_N`, `anh_sp_N`, `img_N` và clip `canh_N.(mp4\|mov)` (`video/mp4`, `video/quicktime`) |
| PUT | `/videos/{folder}` | Lưu sửa vào JSON (gồm `image_has_text` theo cảnh), không dựng (kiểm tra giá theo C-0007-2) |
| POST | `/videos/{folder}/image?target=scene\|product&index=` | Body là bytes ảnh. PNG/JPG/WEBP/HEIC, ≤ 15 MB, kiểm bằng Pillow (HEIC → JPEG bằng `sips`, bỏ EXIF/GPS; #160); tự xoá `image_has_text` của cảnh (C-0020-2) |
| POST | `/videos/{folder}/clip?index=` | DR-0020. Body là bytes clip MP4/MOV, ≤ 1 GB, ghi thẳng ra đĩa; HDR hoặc > 15 MB → H.264 SDR `.mp4`, giữ 20 giây đầu (`_clean_clip`, #160). Kiểm 4 byte magic + kiểm ngầm `video_motion.probe_clip` (1 khung, ≤ 60 s, không dựng; C-0020-5) trước khi lưu `canh_{N}.(mp4\|mov)`. Giữ ảnh dự phòng, tự xoá `image_has_text` và `clip_warning`, đặt `needs_render`, trả thêm câu tóm tắt `clip_note`. Chặn travel (400) và `stage` (409) |
| DELETE | `/videos/{folder}/clip?index=` | DR-0020. Xoá `canh_{N}.(mp4\|mov)`, giữ nguyên ảnh `canh_{N}.*` (C-0020-3), xoá `clip_warning`, đặt `needs_render` |
| POST | `/videos/{folder}/render` | Body `{"revoice_all": "edge"}` tuỳ chọn. Chạy `demo.py --render-only` nền |
| POST | `/videos/{folder}/approve` | Chạy `demo.py --approve` nền |
| GET | `/sheet-rows` | Danh sách dòng có sản phẩm trên Google Sheet / CSV (`row >= 2`, `name`, `price`, `status`, `has_video`, `images_count`) |
| POST | `/product-preview` | Xem trước thông tin từ `product_url` hoặc `sheet_row` (`>= 2`), dọn sạch `staging/`. Fallback `og_info` (`partial=True`) hoặc trả cảnh báo thân thiện (`blocked=True`) khi TikTok chặn đọc tự động |
| POST | `/staging-image?slot=0..2` | Tải ảnh sản phẩm đầu vào (PNG/JPG/WEBP/HEIC, ≤ 15 MB, kiểm bằng Pillow) vào `storage/studio-logs/staging/anh_sp_{slot+1}.<ext>` |
| DELETE | `/staging-image?slot=0..2` | Xoá ảnh ở ô `slot` trong `staging/` |
| GET | `/staging-image/{name}` | Xem trước ảnh `anh_sp_{1..3}.<ext>` trong `staging/` |
| POST | `/create` | Ghi `storage/studio-logs/create-input.json` và chạy nền `demo.py --create-json` để tạo video sản phẩm mới |
| GET | `/job` | `idle` / `running` / `done` / `error` (`error_kind`: `revoice` 3, `not_ready` 4, `fact_check` 5, `facts_stale` 6, `drive_failed` 7, `layout_not_ready` 9, `rewrite_failed` 12, `failed`) + `folder` (đọc từ `Studio folder:` khi `action="create"`) + log |
| PUT | `/videos/{folder}/layout` | DR-0014. Lưu bố cục (danh sách cảnh `{sid?, kind, brief, line, text, image_slot?}` + hook/caption/hashtag). Không nhận giá. Kiểm bằng `layout_rules.py`, cấp `sid` cho cảnh mới. Chỉ ghi JSON |
| POST | `/videos/{folder}/layout/open` | "Sửa bố cục" trên video đã dựng, chưa duyệt: lưu `script.before-layout.json`, cấp `sid` cho thư mục cũ, đặt `stage` |
| POST | `/videos/{folder}/layout/cancel` | "Bỏ các chỗ vừa sửa": chép lại bản sao lưu. 409 khi bản sao lưu đã bị `--continue` xoá |
| POST | `/videos/{folder}/rewrite` | Body `{"scenes": ["s2"] \| "all", "instruction": "…"}`. Ghi `rewrite_request`, chạy `demo.py --rewrite` nền |
| POST | `/videos/{folder}/continue` | Body `{"revoice_all": null \| "edge"}`. Chạy `demo.py --continue [--revoice-all edge]` nền |
| GET | `/travel-options` | DR-0028. Chỉ đọc `content/travel/`: `destinations[{code, name}]`, `audiences[{code}]`, `pillars[{code, name, examples}]`, `series[{code}]`, `defaults{destination, audience}`, `sources{<điểm đến>: [{domain, auto_fetch}]}`, `warnings[]` (file JSON hỏng bị bỏ) |
| POST | `/create-travel` | `{row}` (#63) → `demo.py --travel --sheet --sheet-row N`. Không có `row` (DR-0028): `{question, pillar, source_urls, facts_manual, destination, audience, series, hook_style, notes}` → kiểm (400, C-0028-2) → 409 nếu có job → `storage/studio-logs/travel-input-*.csv` → `demo.py --travel --csv FILE`. Cả hai cùng gửi → 400. Chi tiết: `travel-content.md` § Tạo từ Studio |
| POST | `/job/cancel` | DR-0027. Dừng job đang chạy (kể cả job còn sót lại sau khi Studio khởi động lại): `killpg(pgid, SIGTERM)`, sau 10 s còn sống → `SIGKILL`; ghi `[JOB_CANCELLED]` vào log; `GET /job` → `error_kind: cancelled`. 409 khi không có job hoặc job là `approve` (không cắt giữa lúc tải Drive). Job vừa tự kết thúc → trả trạng thái thật, không đánh dấu `cancelled` |

- Mỗi lúc chỉ một job. Job thứ hai, hoặc sửa/tải ảnh/xem trước khi job đang chạy → 409 ("Đang có một việc khác chạy (<tên việc>)…"). Kiểm job và ghi file nằm trong cùng `_job_lock` (C-0014-14).
- **Khoá job bền qua restart (DR-0027, C-0027-1)**: mỗi job ghi `storage/studio-logs/job.pid` (`version`, `pid`, `pgid`, `action`, `folder`, `log`, `started_at`) từ lúc `Popen` tới khi tiến trình kết thúc. "Đang có job" = tiến trình con của Studio còn sống **hoặc** khoá trỏ tới pid sống có lệnh chứa `demo.py`, `pgid == pid`. Khoá chết, hỏng hoặc pid bị tái dùng → xoá khoá, nhận job mới. Job sót lại sau restart quá 20 phút → Studio `SIGKILL` nhóm, ghi `[JOB_TIMEOUT]` (giữ C-0020-4). Khoá không áp dụng cho review agent (`_review_proc`, C-0024-5) và `travel_daily.py`/`poetry.py` chạy ngoài Studio.
- **Nút "Dừng" (DR-0027, C-0027-2)**: banner job đang chạy có nút **Dừng** (không có khi đang Duyệt) → hỏi "Dừng việc đang chạy?" → `POST /job/cancel` → "Đã dừng. Phần đã làm được vẫn giữ lại." Không xoá, không sửa file trong thư mục video; phần dở do `--continue` (`_rename_plan.json`) hoặc nút Xoá xử lý.
- **Nhãn "Tạo lỗi" (DR-0027, C-0027-3)**: thư mục không có `video.mp4`, không có `stage`, tên không bắt đầu `_`, và thay đổi mới nhất (kể cả `_work/`) cũ hơn 1200 s → `GET /videos` trả `label: "create_failed"`, `has_video: false`. Trang video chỉ hiện "Video này chưa tạo xong… Bấm Xoá video rồi tạo lại." Chỉ list, xem, `DELETE` (vào `VIDEO_ROOT/_trash`) nhận thư mục này; mọi API khác → 404. Hệ quả: thư mục vừa bị Dừng phải chờ 20 phút mới hiện "Tạo lỗi".
- **Hồ sơ video đã duyệt (DR-0026, C-0026-1..4)**: khi có `DRIVE_FOLDER_ID`, `demo.move_to_drive` và `travel._move_to_drive` sau khi upload thành công gọi `video_paths.archive_approved()`: chép danh sách trắng `script.json`, `post.txt`, `product.json`, `topic.json`, `facts.json`, `credits.txt` (có thì chép) + `approved.json` `{drive_link, approved_at, kind}` vào `VIDEO_ROOT/_approved/<tên>/` (ghi `.tmp_<tên>` rồi `os.replace`). Chỉ xoá thư mục video khi hồ sơ ghi xong; ghi lỗi → `[ARCHIVE_FAILED]`, giữ thư mục, duyệt vẫn thành công (Studio gom dòng này vào `notices` của `GET /job`). Ghi cả khi `--keep-local`; duyệt lại cùng tên thì thay hồ sơ. Không có `DRIVE_FOLDER_ID` → không ghi. `_approved/` nằm ngoài `video_dirs()` nên `api/creator.py`/`app.html` không thấy.
  - `GET /videos/{f}` với hồ sơ (không có thư mục thật, hoặc thư mục thật chỉ là "Tạo lỗi"): `label: "archived"`, `has_video: false`, `title`, `caption`, `hashtags`, `post_text`, `drive_link` (chỉ khi bắt đầu `https://drive.google.com/`, ngược lại `null`), `approved_at`, `lines` (lời từng cảnh), `product_url`. Thư mục thật có hồ sơ cùng tên: thư mục thật thắng, chi tiết thêm `drive_link`.
  - Hồ sơ chỉ xem (C-0026-3): mọi route khác (`/video`, `/files`, `PUT`, `render`, `approve`, `capcut`, `DELETE`…) trả 404. `studio.html`: tab "Đã duyệt", dòng phụ "Video ở Drive, máy chỉ giữ chữ đăng kèm", trang chi tiết "Duyệt ngày …", nút **Mở video trên Drive** (không có link → "Chưa có liên kết Drive, hãy tìm theo tên thư mục: …"), **Chép chữ đăng kèm**, ẩn thanh nút và nút Xoá. Ô tìm không khớp ở tab đang mở thì báo số video khớp ở tab khác.
  - Video duyệt trước khi có DR-0026 không có hồ sơ (chỉ còn trên Drive).
- API ghi bắt buộc header `X-Studio: 1` và Host là `127.0.0.1`/`localhost` (C-0001-3). Header này không nằm trong CORS `allow_headers`.
- Thư mục không có `product.json` hoặc `segments` (video bài tập làm ngoài repo) → `view_only`, API ghi trả 409.
- `api/studio.py` không xử lý video (C-0001-2): chỉ đọc/ghi JSON, ảnh/clip và chạy `demo.py` bằng `sys.executable`, cwd = repo root (ngoại lệ hẹp C-0020-5: gọi `video_motion.probe_clip` kiểm clip lúc tải). Subprocess `demo.py` có giới hạn chờ **20 phút** (`STUDIO_JOB_TIMEOUT_S = 1200`; C-0020-4): quá giờ tự kill tiến trình, ghi `[JOB_TIMEOUT]` vào log và nhả `_job_lock`.
- Trên Studio (DR-0020, video sản phẩm/chủ đề): mọi cảnh có khung xem trước clip 9:16 (bấm/chạm phát–dừng, hiện "Ảnh dự phòng" nếu có ảnh), nút **Tải clip** / **Đổi clip**, **Bỏ clip** (có hộp xác nhận), ô tích **Ảnh/clip đã có chữ sẵn (tắt phụ đề cảnh này)** (`image_has_text`), banner khi có `clip_warning`, dòng nhắc kiểu mới trước nút **Dựng lại video** (`is_legacy_render`) và badge cam/vàng nhắc bật nhãn AI khi đăng (`has_ai_content`).

### Hình từng cảnh của video du lịch — DR-0015

- `POST /videos/{f}/image?target=scene&index=N` nhận ảnh AI tự tạo cho cảnh `ai_ok` (lưu `canh_{N+1}.*`, tối đa 4 ảnh/video). `DELETE` cùng đường dẫn là nút "Bỏ ảnh này". Cảnh không `ai_ok` hoặc outro → 400.
- `POST /videos/{f}/visual {index, action: "ok" | "reject"}` (`X-Studio: 1`, `_job_lock`). `ok` ghi `segments[i].visual_ok = {file, sha256, at}`, `sha256` do server băm từ file trên đĩa. `reject` ghi `[provider, id]` vào `rejected_media` (chỉ thêm), đặt `needs_render`, chạy `demo.py --render-only`; Studio không tải mạng, không ghi `media[]`. Trả 409 khi `needs_render`, đang có job, hình đã đổi (tab cũ), hoặc thư mục cũ; 400 với outro, ảnh AI + `reject`, mục sai dạng.
- Nhãn `needs_check` ("Cần xem hình"): đủ hình nhưng còn cảnh chưa xác nhận; nút Duyệt khoá. Thư mục travel cũ không có `subject`: nút "Chỉ xem lại".
- Phục vụ thêm `clip_N.mp4` (chỉ GET) để xem clip trong khung 9:16.
- **DR-0019 (ảnh tự chụp)**: khối "Ảnh của cảnh" ở mọi cảnh trừ `outro`/`teaser`: "Thêm ảnh cho cảnh này" → "Ảnh tôi tự chụp" / "Ảnh AI" (khoá kèm lý do khi cảnh không `ai_ok`); có ảnh thì "Thay ảnh" (hỏi xác nhận) + "Bỏ ảnh này" (nói cảnh quay về hình tự tìm / thẻ chữ / Thiếu hình). Hộp ảnh tự chụp: ô tick cam kết tắt sẵn + câu hỏi giấy tờ/tên/mặt ("Không có"/"Có"); nút chọn ảnh chỉ bật khi tick + "Không có"; cảnh `document_warning` có cảnh báo đỏ; từ ảnh tự chụp thứ 5 có nhắc mềm.
  - `POST /videos/{f}/image?target=own_photo&index=N&rights=1&private_info=0` (chuẩn hoá trong thread pool, giữ `_job_lock`): lưu `tu_chup_{N+1}.*`, xoá `canh_{N+1}.*`, ghi `own_photo`, `needs_render`. Tải ảnh AI (`target=scene`) thì xoá `tu_chup_{N+1}.*` + `own_photo`. Thiếu `rights`/`private_info` hoặc `private_info=1` → 400; outro, index sai, thư mục cũ không `subject`, video không phải travel → 400.
  - `DELETE …target=own_photo&index=N` idempotent (xoá file và trường; 404 chỉ khi không có cả hai).
  - `tu_chup_*` chỉ phục vụ ở thư mục travel (`OWN_FILE`). Chi tiết cảnh thêm `upload_kind`, `upload_pending`, `own_image`, `document_warning`, `own_warning`. "Dùng hình này" khoá khi ảnh tải chưa được dựng.

### Soạn bố cục trước khi dựng & video chủ đề — DR-0014

> Quyết định, luật đầy đủ và kết quả test: `docs/decision-records/DR-0014-studio-chu-de-khac-va-bo-cuc.md`. Làm phần cổng kịch bản (`script_review`) của DR-0011 cho video **tạo từ Studio**; CLI (`--sheet`, `--csv`, `--product`, `--exercise`, `--travel`) chạy như cũ.

```
"+ Tạo video mới" → ô "Sản phẩm TikTok Shop" | "Bài tập, mẹo, kiến thức" | "Du lịch Việt Nam" (mờ, PR sau)
  → "Viết kịch bản" (POST /create, kind=product|topic) → demo.py --create-json: chỉ Groq, 0 TTS, không dựng
  → script.json stage=script_review → nhãn "Đang soạn bố cục"
       sửa / + Thêm cảnh ở đây / Xoá cảnh / ↑ ↓ (PUT layout, trang tự lưu trước mọi thao tác chạy)
       "AI viết lại cảnh này" / "AI viết lại cả kịch bản" (POST rewrite → demo.py --rewrite)
  → "Dựng video theo bố cục này" (POST continue → demo.py --continue): đọc giọng cảnh mới/đổi lời → đổi tên file → dựng
  → "Chờ duyệt đăng" → "Duyệt & lưu" (--approve)
     └ "Sửa bố cục" (layout/open) quay lại bước soạn; "Bỏ các chỗ vừa sửa" (layout/cancel) về video cũ
```

| Trường / file | Ý nghĩa |
|---------------|---------|
| `script.json` → `stage` | `"script_review"` khi đang soạn bố cục; `--continue` xoá khi dựng xong |
| `segments[i].sid`, `next_sid` | Mã cảnh `s1…` (`^s[1-9]\d{0,3}$`), chỉ máy cấp, không dùng lại (C-0014-12) |
| `segments[i].brief` | Ý cảnh (để AI hiểu, không hiện trong video) |
| `segments[i].image_slot` | Ảnh minh hoạ chọn cho cảnh (0–9); không có = xoay vòng. `render_video` dùng trường này |
| `segments[i].audio_path` | Bản đồ cảnh → file: sau mỗi lệnh thành công `basename(audio_path) == audio_{i}.mp3` và `canh_{i+1}.*` thuộc cảnh `i` (C-0014-1). Chỉ `demo.py` ghi |
| `rewrite_request` | Studio ghi trước `--rewrite`; `demo.py` xoá khi thành công. Sau mã 12 còn lại, Studio xoá ở lần Lưu bố cục kế tiếp |
| `script.before-layout.json` | Bản sao lưu khi "Sửa bố cục"; `--continue` xoá trước khi đổi tên file đầu tiên (C-0014-10) |
| `_rename_plan.json` | Nhật ký đổi tên 2 pha (`phase`, `moves`, `removed`, `final`, `meta`, `tts_provider`); lần `--continue` sau làm tiếp khi bị ngắt (C-0014-11). Khi còn nhật ký, Studio khoá sửa bố cục (409), chỉ cho Dựng |
| `_bo_audio_<k>.mp3`, `_bo_canh_<k>.<ext>` | File của cảnh bị xoá; `--approve` xoá; không tải Drive |
| `product.json` → `kind: "topic"` | Video chủ đề: `price 0`, cảnh `topic` + `outro` cuối, không giỏ hàng / "link tiếp thị", `post.txt` không bước gắn sản phẩm, không xuất CapCut (C-0014-7) |

- Luật bố cục (`layout_rules.py`, dùng chung Studio và `demo.py`): 2–12 cảnh; lời đọc 1–300 ký tự (so sánh qua `norm_line`); sản phẩm: đúng 1 cảnh `cta` ở cuối (khoá); chủ đề: đúng 1 `outro` ở cuối (khoá).
- Giọng: chỉ cảnh mới hoặc đổi lời được đọc (Gemini 1 lượt/cảnh); đổi chỗ, xoá = 0 lượt. Lỗi giọng → không đổi gì, exit 3; lối ra `--continue --revoice-all edge` (chỉ nhận `edge`). Chủ đề mặc định giọng miễn phí.
- Khi có `stage`: `--render-only`, `--approve`, `--rerender`, `--capcut` exit 9; API `render`, `approve`, `capcut`, `PUT /videos/{f}`, tải ảnh cảnh và ảnh sản phẩm → 409.
- Drive bỏ qua mọi file tên bắt đầu bằng `_` và `script.before-layout.json`.

### Hàng tôi đã mua: hình/clip tự quay — DR-0029 (đợt 1a)

- Màn tạo video sản phẩm có khối "Hàng tôi đã mua": tối đa 10 ảnh/clip, ảnh ≤ 15 MB, clip ≤ 1 GB, có nhãn (`layout_rules.OWN_LABELS`) và ghi chú ≤ 80 ký tự. `POST/DELETE /staging-own-media?n=1..10` → `staging/tu_quay_{n}.*`. Ảnh qua `_clean_own_photo` (xoay, bỏ EXIF/GPS); clip remux bỏ metadata, giữ xoay; ảnh HEIC → JPEG, clip HDR hoặc > 15 MB → H.264 SDR giữ 20 giây đầu, kèm `note` khi bị cắt (C-0029-1, #160).
- `POST /create` có `own_media` thì bắt buộc đủ 3 xác nhận `own_media_ack` (C-0029-2). Client chỉ gửi `n`, `label`, `note`; tên file và `sha256` do `demo.py` ghi vào `product.json → own_media`.
- `segments[i].own_media = n`: Groq gán, người đổi ở bước soạn bố cục ("Hình cho cảnh này"), cảnh `product` và `story`, không ở `cta` (DR-0035). Số lạ hoặc băm lệch → bỏ, `[OWN_MEDIA_SKIPPED]` (C-0029-4). File `tu_quay_*` không bao giờ đổi tên.
- Thứ tự hình của cảnh `product`: clip `canh_{i+1}` → `own_media` → `image_slot` → xoay vòng `anh_sp_*`. Cảnh `story`: `canh_{i+1}` (clip, ảnh nhân vật) → `own_media`; có `own_media` thì không vào `prompts.txt`, không thành `needs_images`. Clip tự quay không qua `delogo` (C-0029-7). `VIDEO_MOTION=0` không dựng clip, cảnh đó dùng ảnh sản phẩm.
- Cảnh `product` không dùng hình tự quay chỉ bị nhắc (dòng trên cảnh + hộp Duyệt cho cảnh 1), không chặn (C-0029-6). Clip `tu_quay_*` không lên Drive, ảnh thì có.

### Review kịch bản bằng agent — DR-0024 (GĐ 1)

| Mục | Hành vi (theo code `script_review.py`, `api/studio.py`) |
|-----|---------|
| Bật | `SCRIPT_REVIEW_AGENT` trong `.env`: trống = tắt (C-0024-6); `on`/`1`/`true`/`yes` = `claude`; `claude` hoặc `agy`. Model `SCRIPT_REVIEW_MODEL` (trống = `haiku` / `Gemini 4 Neon (Medium)`), `SCRIPT_REVIEW_TIMEOUT_S` (mặc định 300, tối thiểu 5) |
| Khi nào chạy | Job Studio `create` (kể cả du lịch tạo từ Studio) hoặc `rewrite` thoát 0 và thư mục có `stage = script_review` hoặc là travel; nút "Review lại" (`POST /videos/{f}/review`, `X-Studio: 1`; 409 khi tắt hoặc thư mục "Chỉ xem"); CLI `demo.py --review <thư mục>`; Claude Code `/script-review <thư mục>`. CLI `--sheet`/`--csv`/`--travel` không chạy review |
| Tiến trình | `Popen` riêng (`_review_proc`, `_review_lock`), không giữ slot job; mỗi lúc 1 review, lần thứ hai ghi `skipped`/`busy` nếu thư mục chưa có kết quả (C-0024-5) |
| Cô lập agent (C-0024-2) | Env chỉ `PATH`, `HOME`, `LANG`, `TMPDIR`, `USER` + `SCRIPT_REVIEW_*`; cwd là thư mục tạm rỗng; session riêng, quá giờ → `killpg` SIGKILL. `claude -p --tools "" --strict-mcp-config --setting-sources "" --no-session-persistence --disable-slash-commands`; `agy --sandbox --output-format json -p` (A-2 chưa kiểm) |
| Chấm | Máy chấm `images` (`ok`/`missing`/`na`, $0); agent chấm `nature`, `voice` (`ok`/`flag`), `problems` ≤ 3 câu × 200 ký tự, `suggestion` ≤ 300 ký tự. Cảnh agent bỏ sót → `unchecked` |
| Kết quả | `<thư mục>/_script_review.json` (`version`, `layout_hash`, `agent`, `model`, `at`, `status` `running`/`ok`/`flag`/`error`/`skipped`, `reason`, `scenes[]` theo `sid` hoặc `index`, `last_error`). Ghi `_tmp_` + `os.replace`; không ghi `script.json`. `layout_hash` khác bố cục hiện tại → `stale`; `running` quá timeout + 60 s → coi là lỗi |
| Lỗi | Thiếu lệnh → `skipped` ("Chưa cài …"); mã thoát khác 0, JSON sai → `error`, giữ `scenes` cũ. `demo.py --review` vẫn thoát 0. Không chặn "Dựng video theo bố cục này", "Dựng lại", "Duyệt" (C-0024-1) |
| Studio | Dải trên Soạn bố cục và trang video: "Đang review… (thường 1–3 phút)", "Review xong: N cảnh cần xem lời, N cảnh thiếu hình…", "Review xong: máy chưa thấy lỗi.", "Bạn đã sửa kịch bản sau lần review này…", lỗi kèm "Chi tiết kỹ thuật". Nhãn cảnh: "Cần xem", "Chưa thấy lỗi", "Chưa chấm", "Thiếu hình". Nút "Review lại" chỉ hiện khi đã có kết quả và đang bật |
| Chi phí | 0 lượt Gemini, 0 lượt Groq (C-0024-3). `claude` tính vào gói Claude của người dùng, `agy` vào quota Google của `agy`: số lượt **chưa rõ** |
| GĐ 2 (tạo ảnh AI bằng agent) | **Bỏ**: Dev-0 2026-12-06 cho thấy `agy` không tạo ra file ảnh (DR-0024 § 13) |

---

## Dựng có chuyển động — DR-0016 (GĐ 1: video sản phẩm + chủ đề)

Bộ dựng thật ở `demo.py render_video` → `video_motion.py` (bảng Video Specifications / Text Overlay Rules / File Structure ở trên là thiết kế cũ của `backend/`, không phải MVP). `VIDEO_MOTION=0` gọi bộ dựng cũ (ảnh tĩnh + `zoompan`, `concat`), cũng đã sửa lệch tiếng/hình.

| Mục | Luật |
|-----|------|
| Khung | 1080×1920, 25 fps |
| Thời lượng cảnh | `dur_i` = thời lượng `audio_i.mp3` khi giải mã + `GAP` (+ `END_HOLD` cảnh cuối), làm tròn theo khung; dùng chung cho hình, `xfade`, chữ, tiếng. Hình = tiếng = Σ`dur_i` ±0,04 s (C-0016-2) |
| Lượt dựng | (1) từng cảnh → `_scene_{i}.mp4` không chữ, không tiếng; (2) nối bằng `xfade=fade` (hoà tan) 0,3 s, cảnh ngắn tối đa nửa cảnh; (3) phủ chữ PNG đứng yên + trộn giọng trên dòng thời gian chung (C-0016-1). Ghi `_video.tmp.mp4`, chỉ thay `video.mp4` khi thành công; FFmpeg có hạn 600 s/cảnh, 900 s lượt nối; luôn dọn file tạm (C-0016-10) |
| Cú máy | Mỗi cú ≤ 3,5 s, chia đều `ceil(dur/3,5)` (có thể < 2 s); cảnh đầu ≥ 3 s đổi cú ở 1,5 s. Hai cú trên cùng ảnh chồng 0,2 s, khung khác rõ (C-0016-3). Ảnh `story` phóng/lia tối đa 1,15; cảnh `image_has_text` tối đa 1,05, không lia |
| Ảnh sản phẩm / chứng nhận | Nằm trọn trong hộp ở mọi khung, phóng tối đa 1,18 trong hộp; đáy hộp ≤ y 1240; cảnh đầu: hộp từ đáy chữ hook + 10 px (C-0016-4). Nền là chính ảnh đó làm mờ |
| Phụ đề | Mọi cảnh trừ `cta`: cụm ≤ 2 dòng, font 54, khối x 210–870, từ y 1270; thời gian chia theo số ký tự. Không ngắt giữa cặp từ trong `CAPTION_PAIRS` (danh sách cố định). Cảnh `image_has_text: true` không có phụ đề |
| Tiếng "vút" | **Mặc định tắt**. `VIDEO_SFX=1`: tổng hợp bằng FFmpeg, ≤ 0,2 s, chỉ khi đổi nhóm cảnh, trộn `normalize=0` (C-0016-5) |
| Clip | `canh_{i+1}.mp4` / `.mov`, mọi loại cảnh, ưu tiên hơn ảnh. Kiểm bằng giải mã 1 khung (`probe_clip`). Phủ kín khung theo chiều hiển thị, bỏ tiếng clip; `delogo` dấu Gemini với clip 720×1280 không xoay. Dài hơn cảnh: cắt; ngắn hơn: chậm tối đa ×1,6 rồi cú máy trên ảnh (hoặc khung cuối clip). Hỏng: dùng ảnh, log `[CLIP_SKIPPED] scene N`, `segments[i].clip_warning`, exit 0 (C-0016-8) |
| File theo cảnh | `SCENE_FILE_EXTS` = ảnh + `.mp4`/`.mov`; mọi `canh_N.*` đổi tên / thành `_bo_*` cùng cảnh khi sửa bố cục |
| `prompts.txt` | Mỗi khối có dòng nhắc "không chữ, không vẽ sản phẩm, không da/cơ thể trước-sau"; mục "Gợi ý clip" cho cảnh `story` đầu tiên (C-0016-7) |
| Chi phí | $0, dựng lại không gọi Groq/Gemini/edge-tts (C-0016-6) |
| Đã biết | Dựng video 12 cảnh bằng imageio-ffmpeg dùng > 2 GB RAM (bộ cũ cũng vậy). CapCut không mang kiểu mới (xem `capcut-edit.md`) |

GĐ 2 (DR-0020): đã có tải/bỏ clip, kiểm clip lúc tải, ô `image_has_text` và timeout 20 phút trên Studio. Chưa làm: GĐ 3 du lịch. Tự kiểm: `scripts/selfcheck_motion.py`, `scripts/selfcheck_layout.py`.

## Người dẫn AI — DR-0025

Spec riêng: `presenter-overlay.md`. Với bộ dựng này: `render_video` lập kế hoạch bằng `presenter.build_plan` (cảnh + hộp chữ từ `_motion_scenes`, dùng chung với `demo.py --presenter-lipsync`), `video_motion.render(..., presenter=plan)` chồng clip mặt trên từng `[i:v]` trước `xfade` (chữ vẫn đốt sau khi nối, C-0016-1); ô góc `goc` thêm `overlay` trước `format=yuv420p`. Không có `script.json → presenter` hoặc `on: false` → lệnh FFmpeg giống hệt trước DR (D-11). Dựng có người dẫn lỗi → `[PRESENTER_SKIPPED] render_failed`, dựng lại không người dẫn (C-0025-5). `VIDEO_MOTION=0` không có người dẫn.

---

## Files

```
backend/app/services/video/
├── renderer.py          ← main render logic
├── image_processor.py   ← crop, resize, overlay
└── tts_service.py       ← edge-tts + OpenAI TTS wrapper
```
