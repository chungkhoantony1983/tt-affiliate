# Capability: presenter-overlay (người dẫn AI: xen kẽ có mấp máy môi, ô góc làm đường lùi)

> **Trạng thái**: 📋 thiết kế theo DR-0025 (chờ duyệt, chưa có code). Sửa 2026-12-09: người dùng chọn `xen_ke` + lip-sync ngay; cập nhật theo góp ý Tech Lead + MKTG (DR § 13.1).
> Quyết định và lý do: `docs/decision-records/DR-0025-nguoi-dan-o-goc-video.md`.
>
> **Vì sao là spec riêng**: người dẫn cắm vào **ba** bộ dựng (`video_motion.py` cho sản phẩm/chủ đề, `travel.py`,
> `exercise.py`), có cấu hình riêng (`content/presenters/`), kho ảnh ngoài repo, và gọi API trả tiền (Hedra) có ngân sách.
> `video-render.md` chỉ giữ một mục trỏ sang đây.

---

## Overview

| | |
|--|--|
| **Input** | Thư mục video đã có `audio_N.mp3`, `script.json → presenter`, `content/presenters/<id>.json`, ảnh trong `PRESENTER_DIR`, cache clip lip-sync |
| **Output** | `video.mp4` có người dẫn (kiểu `xen_ke` hoặc `goc`); dòng nhãn AI trong `post.txt`; `script.json → presenter_pieces`; sổ chi `PRESENTER_DIR/_spend.json` |
| **Giọng** | Không tạo giọng. Audio lip-sync cắt từ `audio_N.mp3` có sẵn; chỉ hiện khi giới tính khớp giọng (C-0025-2) |
| **Cost** | `goc`: $0. `xen_ke`: Hedra, ≈ $0,50/video ở 720p theo giá bên thứ ba (≤ 12 s/video), chỉ khi người bấm; trần `PRESENTER_BUDGET_USD` (tạm $10/tháng). 0 lượt Gemini/Groq |
| **Chạy ở đâu** | Dựng: mọi nơi. Gọi Hedra: chỉ máy nhà (cloud bị proxy chặn `api.hedra.com`); cloud test bằng provider giả |

## Hai bố cục

| `layout` | Là gì | Khi nào |
|----------|-------|---------|
| `xen_ke` (mặc định) | Theo clip mẫu 02: mặt người **toàn màn hình** ở hook và một số đầu chương rải đều, một lần **chia đôi** ở cảnh thứ hai (trừ bài tập), còn lại minh hoạ như hiện nay. Mặt luôn là clip lip-sync | Có clip hook trong cache |
| `goc` | Ô tròn ảnh tĩnh (thở nhẹ, viền sáng khi có tiếng) ở góc mọi cảnh trừ `cta` và thẻ chữ travel | Người chọn, hoặc đường lùi khi `xen_ke` thiếu clip hook |

Mặt to không bao giờ là ảnh tĩnh (C-0025-6).

## Đoạn người dẫn (`xen_ke`)

`HOOK_S` = 3,0 s, `PIECE_S` = 1,5 s, mỗi đoạn từ giây 0 của cảnh, dài min(giá trị đó, thời lượng cảnh − 0,3 s).

| Loại | Hook (toàn màn hình) | Chia đôi | Đầu chương (toàn màn hình) | Không bao giờ |
|---|---|---|---|---|
| Sản phẩm | cảnh 0 | cảnh 1 | cảnh `product` từ chỉ số 2 | `cta`, `story` |
| Chủ đề | cảnh 0 | cảnh 1 | cảnh `topic` từ chỉ số 2 | `outro` |
| Du lịch | cảnh 0 (`hook`) | cảnh 1 | cảnh đầu của beat `b`, nếu không phải cảnh 1 | `teaser`, `outro` |
| Bài tập | cảnh 0 | **không có** (đè clip động tác `VIDEO_BOX`) | không có (người tập cần thấy động tác) | mọi `ex_step`, `ex_end`, `ex_recap` |

- **Trần** (C-0025-8): tổng ≤ min(`PRESENTER_LIPSYNC_MAX_S` = 12 s, 30% thời lượng video), lấy hook → chia đôi → đầu chương **rải đều** (mỗi chương thứ k, có mặt cả ở nửa sau video), không lấy liền các chương đầu; đoạn không vừa trọn thì bỏ.
- **Chữ**: chữ phủ hiện có (hook, chữ cảnh, giá, phụ đề) vẫn đè lên mặt, không đổi vị trí. Ô miệng (`mouth`) không được nằm dưới khung chữ nào; không đặt được → bỏ đoạn, `[LIPSYNC_FALLBACK] scene=N mouth_covered`. Khung chữ: `video_motion` = `getbbox()` từng lớp; `travel` = hộp `_text_block` + nhãn do `_base_overlay` trả (không dùng hộp cả PNG vì dải tối); `exercise` = hộp PNG `_overlay`. Travel trong đoạn mặt dùng PNG chữ **không dải tối**.
- **Chia đôi**: ô trên 1080×864 là mặt, cắt từ chính clip 9:16 của đoạn (một job), mắt/trán ở y ≥ 240; minh hoạ thu nhỏ vào y 864–1570 (phụ đề ở `CAPTION_Y` 1270 / travel `SUB_Y` 1335 sẽ che miệng nếu mặt ở dưới như clip mẫu).
- **Thiếu clip khi dựng**: thiếu hook → cả video `goc` (`[LIPSYNC_FALLBACK] layout`, Studio ghi "Đang dùng ô góc vì chưa tạo người dẫn nói" cạnh nút Duyệt); thiếu đoạn khác, file cache hỏng, hoặc clip ngắn hơn L − 1 khung → đoạn đó là minh hoạ (`[LIPSYNC_FALLBACK] scene=N missing`).

## Lip-sync (Hedra)

| Biến | Mặc định | Ý nghĩa |
|------|----------|---------|
| `PRESENTER_LIPSYNC` | `none` | `none` / `hedra` |
| `HEDRA_API_KEY` | — | Chỉ trong `.env`, không bao giờ in ra log (C-0025-9) |
| `PRESENTER_LIPSYNC_MODEL` | chưa chốt (Dev-0) | Model id Hedra, không viết cứng |
| `PRESENTER_LIPSYNC_RES` | `720p` | 540p rẻ hơn nhưng mặt toàn màn hình mờ |
| `PRESENTER_BUDGET_USD` | `10` (tạm, chờ người dùng xác nhận) | Trần chi mỗi tháng |
| `PRESENTER_LIPSYNC_MAX_S` | `12` | Trần giây lip-sync mỗi video |
| `PRESENTER_LIPSYNC_TIMEOUT_S` | `600` | Cho cả lệnh; nhỏ hơn timeout job Studio 1200 s |

- **Chỉ tốn tiền ở một lệnh**: `demo.py --presenter-lipsync <thư mục>` (Studio: "Tạo người dẫn nói (≈ $x)" → ước lại giá → hộp xác nhận "Sẽ trừ ≈ $x, còn $y trong tháng, không hoàn tiền nếu lỗi giữa chừng, có thể đợi tới 10 phút" → tiến độ k/n). Dựng, duyệt, Sheet, launchd không bao giờ gọi Hedra (C-0025-7).
- **Ước giá** `--estimate` ($0): không tải ảnh/audio lên (`/estimate` nếu Dev-0 thấy nhận chỉ thời lượng + độ phân giải, không thì giá mỗi giây từ `GET /v3/models/{model}` × số giây). Studio chạy như `--review`: tiến trình riêng, timeout 30 s, kết quả lưu `script.json → presenter_estimate` theo bộ khoá đoạn.
- **Các bước**: `stage` → exit 9 → `clean_gemini_audio` → còn `line != audio_line` → **exit 13** (bấm Dựng lại video trước) → lập kế hoạch đoạn, tính khoá → bỏ đoạn có cache → đoạn có `pending` < 48 giờ: tải theo `job_id`, không tạo job mới → ước giá phần còn lại; giá + `pending` > ngân sách còn lại → 0 job, `[LIPSYNC_FALLBACK] budget` → `POST /v3/files` (ảnh `portrait` đã cắt, đoạn audio: sản phẩm/chủ đề `[0, L]`, travel/bài tập `[s0, s0+L]` theo `exercise._speech_bounds`) → `POST /v3/models/{model}` cho **mọi** đoạn, ghi sổ `pending` ngay sau mỗi lần → poll chung 5–10 s (`PRESENTER_LIPSYNC_TIMEOUT_S` chỉ tính phần chờ) → tải `outputs[].url` → `_cache/_tmp_<key>.mp4` → probe số khung → `os.replace` → sổ `done` → dựng. Hết giờ: clip xong vào cache, job còn lại giữ `pending`.
- **Khoá cache**: `sha256(sha256 ảnh gốc + portrait + sha256 byte audio_N.mp3 + s0, L (ms) + model + res)`.
- **Sổ chi** `PRESENTER_DIR/_spend.json` (một máy một sổ): `{"YYYY-MM": {"spent_usd", "jobs": [{at, folder, key, job_id, estimate, cost, status: pending|done|failed|lost}]}}`, đọc–kiểm–ghi trong `fcntl.flock`, ghi `_tmp_` + `os.replace`. Ngân sách còn lại = trần − `cost` (`done`) − `estimate` (`pending`, `lost`). `pending` quá 48 giờ → `lost` (Hedra xoá kết quả sau ~48 giờ, nguồn bên thứ ba) (C-0025-10).
- **HTTP**: lời gọi có khoá không theo redirect (như `travel._NoRedirect`); tải kết quả bằng client không header, có giới hạn byte; lỗi chỉ in mã HTTP + host, không in `str(exception)` chứa URL (C-0025-9).
- Clip phát tốc độ 1,0, đổi sang fps bộ dựng (25; bài tập theo fps clip động tác, 24 với clip Gemini), `eof_action=pass`, bỏ tiếng của clip; tiếng video vẫn là `audio_N.mp3`.
- Lỗi, `402`, quá giờ → đoạn đó không có clip, video vẫn dựng (C-0025-5).
- Header auth (`Key` hay `Bearer`), khung dọc 9:16, giá tối thiểu mỗi job, thời gian chờ, miệng đã nói ở giây 0: kiểm ở Dev-0 (DR-0025 § 5).

## Nhân vật (`content/presenters/<id>.json`)

| Trường | Ý nghĩa |
|--------|---------|
| `id` | Trùng tên file, chữ thường + `-` |
| `name`, `role` | Tên hiển thị; vai luôn là "dẫn chuyện", không chứng thực (C-0025-1) |
| `gender` | `male` / `female`, so với giọng video |
| `age_group` | `young` / `middle` (chỉ hiển thị) |
| `applies_to` | Tập con của `product`, `topic`, `travel`, `exercise` |
| `images[]` | `{file, sha256, crop, portrait, mouth}`: `crop` vuông cho `goc`, `portrait` 9:16 gửi lip-sync, `mouth` ô miệng; toạ độ pixel ảnh gốc; `file` không có `/` hay `..` |
| `default_image` | Chỉ số ảnh mặc định |
| `shape`, `size` | `goc`: `circle` (mặc định) / `rounded`; 220–400 px |
| `positions` | `goc`: thứ tự ưu tiên `top_left`, `top_right`, `mid_left`, `mid_right` |

Ảnh: `PRESENTER_DIR` (mặc định `VIDEO_ROOT/_nguoi_dan/`), không commit (C-0025-4). Mọi ảnh trong một JSON là cùng một gương mặt (C-0025-3). Nhân vật ban đầu: DR-0025 § 2.1.

## Cài đặt theo video (`script.json → presenter`)

```json
{"id": "chang-trai-san-pham", "image": 0, "layout": "xen_ke", "position": "auto", "on": true}
```

- Không có trường này hoặc `on: false` = lệnh FFmpeg giống hệt trước DR.
- Video mới: chỉ điền khi `PRESENTER_AUTO=1` và có đúng một nhân vật hợp `applies_to` + giới tính giọng.
- Đổi trên Studio (`PUT /api/studio/videos/{folder}` trường `presenter`) rồi "Dựng lại video" (`--render-only`, 0 TTS, 0 lượt Hedra).

## Luật chung

1. **Giọng**: sản phẩm/chủ đề/bài tập so `voice_persona` (`nu_nam` = nữ, `nam_bac` = nam); du lịch so `script.json → voice` với `audiences/<mã>.json → voices.edge.<gender>.voice`. Lệch → `[PRESENTER_SKIPPED] voice_mismatch`. Máy không tự đổi giọng; du lịch có P1 thì Studio có thể đưa nút "Đổi sang giọng nữ (miễn phí)" (edge, chờ DR-0025 § 12 Q-5).
2. **`goc`**: ô nằm trong vùng an toàn DR-0003 (`y` 240–1570, `x` 60–1020, `x ≤ 890` khi `y ≥ 1000`) và không giao khung chữ nào; không ô nào hợp → `[PRESENTER_HIDDEN] scene=N`.
3. **Lỗi**: thiếu ảnh, lệch hash, JSON hỏng, `id` lạ → không người dẫn, `[PRESENTER_SKIPPED] <lý do>`, dựng vẫn thành công.
4. **Lời**: có người dẫn mà câu ngôi thứ nhất số ít nói trải nghiệm, cảm nhận hoặc khuyên mua ("mình đã dùng", "mình hay bị", "mình từng", "mình rất thích", "mình khuyên bạn mua", "I love", "I recommend", "I visited"…; danh sách `CLAIM_PATTERNS` + ngoại lệ như "cơ thể mình" trong `presenter.py`) → `[PRESENTER_CLAIM]`, Duyệt 409 / `--approve` exit 4 tới khi sửa lời.
5. **Nhãn AI**: `post.txt` có dòng "Video có người dẫn do AI tạo … BẮT BUỘC bật nhãn 'Nội dung do AI tạo'"; Studio chỉ cho Duyệt khi đã tick "Đã bật nhãn Nội dung do AI tạo khi đăng" (`ai_label_ack`, thiếu → 409; C-0025-11).
6. **Không có người dẫn**: video thơ, CapCut, `app.html`; cảnh `story` không có mặt to.

## Điểm cắm trong code

Một cách cho cả 3 bộ dựng: clip mặt chồng lên **nền cảnh** với `enable='lt(t,L)'`, **dưới** mọi lớp chữ, trong lệnh FFmpeg đã có (không mã hoá thêm lần nào).

| Bộ dựng | Chỗ chèn |
|---------|----------|
| `video_motion.render` (sản phẩm, chủ đề) | Trong lệnh nối, trên từng luồng `[i:v]` trước `xfade` (đúng cho cả 3 đường mã hoá của `_render_scene` và khi clip cảnh rơi về ảnh); chia đôi thu `[i:v]` vào ô dưới tại đây; chữ đốt sau vẫn nằm trên (C-0016-1). `goc`: thêm `overlay` trước `format=yuv420p[vout]` |
| `travel._render_scene` | Sau `[c]`, trước `_base_overlay` + phụ đề; `_base_overlay` trả thêm hộp chữ và bản không dải tối; giữ nối `-c:v copy` |
| `exercise.render` | Sau `[base{i}]` / `[based{i}]`, trước PNG chữ cảnh |
| `presenter.py` (mới) | JSON, ảnh, hash, kế hoạch đoạn, kiểm ô miệng, vị trí `goc`, sinh filter. Không import `demo.py` |
| `presenter_lipsync.py` (mới) | Hedra + provider giả, cắt audio, cache `_tmp_` + probe, ước giá, sổ chi `flock` + `pending`, gửi hết rồi poll chung |

## Kiểm

- `scripts/selfcheck_presenter.py` (ảnh giả, provider giả): kế hoạch đoạn 4 loại, trần rải đều, ô miệng, vị trí `goc`, lỗi ảnh/hash/JSON, ngân sách tính cả `pending`, chạy lại sau khi bị ngắt không tạo job mới, cache cụt, redirect, `CLAIM_PATTERNS`, không lộ khoá.
- Khung hình: `scripts/review_frames.py <thư mục>`; dựng trên bản sao bằng skill `sandbox-render`.
- Thêm nhân vật, bật cho một video: skill `/nguoi-dan` (`agent/commands/nguoi-dan.md`).
