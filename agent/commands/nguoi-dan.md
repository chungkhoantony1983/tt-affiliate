---
description: Thêm nhân vật người dẫn AI, bật người dẫn cho một video (xen kẽ có mấp máy môi qua Hedra, hoặc ô góc ảnh tĩnh miễn phí), tạo clip lip-sync có kiểm ngân sách, kiểm khung hình (DR-0025)
argument-hint: them <ảnh…> | bat <thư mục video> <id> [xen_ke|goc] | noi <thư mục video> | kiem <thư mục video>
---

Mã nạp: nguoi-dan/1

Đầu vào: $ARGUMENTS

Nguồn: DR-0025, `docs/specs/architecture/capabilities/presenter-overlay.md`, code `presenter.py`, `presenter_lipsync.py`,
`demo.py --presenter-lipsync`, `content/presenters/*.json`. Trạng thái 2026-12-12: code xong, **chưa chạy Hedra thật**
(Dev-0, E-7 chờ máy nhà; người dùng chưa chi tiền Hedra).

Luật luôn giữ: người dẫn AI không nói trải nghiệm, cảm nhận hay khuyên mua ở ngôi thứ nhất ("mình đã dùng", "mình hay bị",
"mình khuyên bạn mua", "I love", "I recommend", "I visited"…; C-0025-1); không thêm lượt Gemini TTS (C-0025-2); một nhân vật
một gương mặt (C-0025-3); không commit ảnh người, clip hay sổ chi (C-0025-4); người dẫn lỗi thì video vẫn dựng (C-0025-5);
mặt to chỉ bằng clip lip-sync, không bằng ảnh tĩnh (C-0025-6); **không tự tiêu tiền**: chỉ chạy `--presenter-lipsync` (không
`--estimate`) khi người dùng bảo rõ cho video đó (C-0025-7); không in `HEDRA_API_KEY` hay URL kết quả (C-0025-9); mỗi job đã
trả tiền nằm trong sổ chi, không tạo lại (C-0025-10); video có người dẫn phải bật nhãn "Nội dung do AI tạo" khi đăng (C-0025-11).

## Chạy ở đâu

| Việc | Cloud | Máy nhà |
|------|-------|---------|
| Thêm JSON nhân vật, selfcheck, dựng `goc`, dựng `xen_ke` bằng clip đã có trong cache | Được | Được |
| `--estimate` (mặc định `HEDRA_ESTIMATE_MODE=local`, không gọi mạng) | Được | Được |
| Tạo clip lip-sync thật (Hedra) | **Không** (proxy chặn `api.hedra.com`) | Được, khi `.env` có `PRESENTER_LIPSYNC=hedra` + `HEDRA_API_KEY` |
| Test luồng trả tiền | `PRESENTER_LIPSYNC=fake` (provider giả trong tiến trình, clip màu đặc). Không bao giờ để `fake` trong `.env` máy thật | |

## 1. Thêm nhân vật mới (`them`)

1. **Chọn ảnh**: 1–3 ảnh của **cùng một gương mặt**, nhìn thẳng, miệng khép tự nhiên, mặt đủ lớn, nền không rối.
   Ảnh tạo trong Gemini app ($0). Không dùng người nổi tiếng hay người thật không đồng ý. Không chắc hai ảnh cùng một
   người thì **hỏi người dùng**, không tự gộp (ví dụ IMG_6596 đã bị bỏ khỏi `co-gai-du-lich`, DR-0025 Q-1).
2. **Chép ảnh** vào `PRESENTER_DIR/<id>/` (mặc định `VIDEO_ROOT/_nguoi_dan/<id>/`, tức `~/Documents/tiktok_video/_nguoi_dan/<id>/`),
   ngoài repo. `id` khớp `^[a-z0-9][a-z0-9-]{0,63}$`; tên file chỉ chữ, số, `.`, `_`, `-` (không `/`, không `..`).
3. **Ba khung** (pixel ảnh gốc, `[x0, y0, x1, y1]`, phải nằm trong ảnh, sai thì `[PRESENTER_SKIPPED] bad_image_box`):
   `crop` vuông đầu–vai (ô góc; ảnh toàn thân thì từ ngực lên); `portrait` 9:16 đầu–ngực, mặt ở khoảng giữa (gửi lip-sync,
   phủ toàn màn hình); `mouth` ô quanh miệng. Xem thử bằng Pillow: `portrait` thu về 1080×1920, miệng không nằm dưới vùng chữ
   hook (y 120–~400) và phụ đề (y ≥ 1270; travel ≥ 1335); khi chia đôi, ô trên 1080×864 phải có mắt/trán ở y ≥ 240.
   Toạ độ 4 nhân vật hiện có là **ước lượng theo mắt**, chỉnh lại sau E-7.
4. **Tính `sha256`** từng ảnh (`shasum -a 256 <ảnh>`). Ảnh bị sửa sau đó → `[PRESENTER_SKIPPED] image_hash`.
5. **Viết** `content/presenters/<id>.json` (tên file = `id`) theo lược đồ trong spec: `id`, `name`, `role` (luôn "Dẫn chuyện,
   không chứng thực…"), `gender` (`male`/`female`, phải khớp giọng video, DR-0025 § 2.1), `age_group`, `applies_to`
   (`product`, `topic`, `travel`, `exercise`), `images[] {file, sha256, crop, portrait, mouth}`, `default_image`, `shape`
   (`circle`/`rounded`), `size` (220–400), `positions` (`top_left`, `top_right`, `mid_left`, `mid_right`). Chỉ commit JSON.
6. Chạy `.venv/bin/python scripts/selfcheck_presenter.py` → `ALL OK`. Mở Studio, chọn nhân vật ở ô "Người dẫn AI": phải thấy ảnh nhỏ.

Nhân vật hiện có: `chang-trai-san-pham` (nam, product), `co-trung-nien` (nữ, topic), `co-gai-du-lich` (nữ, travel),
`chu-khi-cong` (nam, exercise).

## 2. Bật người dẫn cho một video (`bat`)

- **Người vận hành**: Studio → mở video → ô "Người dẫn AI" → **Nhân vật** → bấm ảnh nhỏ → **Kiểu** "Xen kẽ (người dẫn nói)"
  hoặc "Ô góc (ảnh tĩnh, miễn phí)" → "Dựng lại video". Không tốn tiền: Xen kẽ chưa có clip hook thì video dùng ô góc
  ("Đang dùng ô góc vì chưa tạo người dẫn nói"). Báo lệch giọng thì chọn nhân vật khác hoặc tắt. Khi Duyệt phải tick
  "Đã bật nhãn Nội dung do AI tạo khi đăng". Hướng dẫn: `docs/operations/huong-dan-van-hanh-hang-ngay.md` mục 4f.
- **Agent**: `PUT /api/studio/videos/<thư mục>` (header `X-Studio: 1`) với `{"presenter": {"id": "<id>", "image": 0,
  "layout": "xen_ke", "position": "auto", "on": true}}`, rồi `POST /api/studio/videos/<thư mục>/render`. Thử trước trên bản sao
  bằng `/sandbox-render`. Tắt: `"on": false` (giữ cấu hình).
- **Chỉ sản phẩm, chủ đề, du lịch** bật được trên Studio. Video **bài tập** là "Chỉ xem": phải sửa tay `script.json → presenter`
  rồi chạy lệnh ở mục 3 (việc sau: Studio cho bài tập).
- **Chưa có** cách bật tự động cho video mới: `PRESENTER_AUTO` có trong `.env.example` nhưng chưa nối vào code. Không có cờ CLI bật người dẫn.

## 3. Tạo người dẫn nói (`noi`, tốn tiền, chỉ máy nhà)

Chỉ khi người dùng bảo rõ cho video này và đã cài Hedra.

1. `.env` có `PRESENTER_LIPSYNC=hedra`, `HEDRA_API_KEY`, `PRESENTER_BUDGET_USD`. Dev-0 **chưa chạy**: `PRESENTER_LIPSYNC_MODEL`
   (trống = `character-3`), `HEDRA_AUTH_SCHEME`, `HEDRA_INPUT_JSON`, `HEDRA_ESTIMATE_MODE`, `HEDRA_PRICE_PER_S_USD`,
   `HEDRA_MIN_BILLED_S` là mặc định chờ kiểm. Lần đầu: làm Dev-0 (DR-0025 § 5 việc 3, ≤ $1) trước khi tạo cho video thật.
2. Xem giá trước ($0, không tải ảnh/audio lên, không ghi gì): `.venv/bin/python demo.py --presenter-lipsync <thư mục> --estimate`
   → 1 dòng JSON (`status`, `estimate_usd`, `remaining_usd`, `need`, `pieces`). Báo người dùng số $, ngân sách còn lại trong
   tháng, "không hoàn tiền nếu lỗi giữa chừng, có thể đợi tới 15 phút"; chờ người dùng đồng ý.
   `status: needs_render` = audio Gemini chưa làm sạch, dựng lại video trước.
3. Chạy: `.venv/bin/python demo.py --presenter-lipsync <thư mục> --max-usd <số $ người dùng đã đồng ý>` (hoặc Studio
   "Tạo người dẫn nói (≈ $x)"). Lệnh tự dừng nếu vượt ngân sách (`[LIPSYNC_FALLBACK] budget`), tạo clip, rồi **tự dựng lại**
   video (`[LIPSYNC_REBUILT]`). Dòng cuối stdout là JSON kết quả.
4. Mã thoát: 0 = có kết quả (xem `status`: `ok`, `partial`, `nothing`, `budget`, `off`…); 4 = thư mục không phải sản phẩm/chủ đề/
   du lịch/bài tập; 9 = đang soạn bố cục; **13** = còn câu sửa chưa đọc lại (`--render-only` trước, 0 tiền); **14** = clip đã tạo
   (đã trả tiền) nhưng dựng lại lỗi → `--render-only`, không trả lại; **15** = giá vượt `--max-usd` quá 20 %, 0 job, hỏi lại người dùng.
   Dùng `demo.py`, không dùng CLI `presenter_lipsync.py` cho du lịch/bài tập (trả 4, vì không tính cảnh như bộ dựng).
5. Bị ngắt giữa chừng: chạy lại; job cũ (`submitting`/`pending` < 48 giờ) được tải về theo `job_id`, không trả tiền lần nữa.
   Hạn cả lần chạy `PRESENTER_LIPSYNC_TIMEOUT_S` (mặc định 600, tối đa 900 s).
6. Dựng lại sau khi sửa chữ không tốn tiền (cache `PRESENTER_DIR/_cache/<key>.mp4`). Sửa lời cảnh nào thì chỉ đoạn của cảnh đó cần tạo lại.
7. Sổ chi: `PRESENTER_DIR/_spend.json` (`submitting`/`pending` = đã gửi, chưa tải về; `lost` vẫn tính vào ngân sách).

## 4. Kiểm (`kiem`)

1. Dựng trên bản sao: `/sandbox-render <thư mục>` (không gọi Hedra; dùng cache có sẵn).
2. Log: ghi mọi `[PRESENTER_SKIPPED] <lý do>` (`voice_mismatch`, `voice_unknown`, `image_missing`, `image_hash`,
   `bad_image_box`, `render_failed`…), `[LIPSYNC_FALLBACK] …` (`layout`, `scene=N missing`, `scene=N mouth_covered`, `budget`)
   và `[PRESENTER_HIDDEN] scene=N` vào báo cáo.
3. `script.json`: `presenter_pieces` (kế hoạch đoạn), `presenter_layout` (`xen_ke` | `goc` của lần dựng cuối), `presenter_claims`.
4. Khung hình: `.venv/bin/python scripts/review_frames.py <thư mục>` → hook có mặt toàn màn hình, cảnh 2 chia đôi (mặt ở trên,
   minh hoạ thu vào nửa dưới; bài tập không chia đôi), đầu chương rải đều; chữ không che miệng; cảnh CTA không có mặt.
   Môi khớp tiếng: **chỉ kiểm được với clip Hedra thật** (clip `fake` là màu đặc) → "Cần người kiểm" / máy nhà.
5. Lời: không câu ngôi thứ nhất nói trải nghiệm / cảm nhận / khuyên mua (`[PRESENTER_CLAIM]`; còn thì Duyệt 409 / `--approve` exit 4).
6. `post.txt` có dòng "Video có người dẫn do AI tạo (<tên>): BẮT BUỘC bật nhãn 'Nội dung do AI tạo'".
7. Tự kiểm code: `scripts/selfcheck_presenter.py`, `selfcheck_presenter_render.py`, `selfcheck_presenter_travel_ex.py`,
   `selfcheck_studio_presenter.py`.
