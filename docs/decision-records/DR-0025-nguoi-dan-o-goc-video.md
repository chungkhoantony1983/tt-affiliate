# DR-0025: Người dẫn AI trong video (kiểu Kallaway: xen kẽ, mấp máy môi)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| ✅ Đã duyệt (thực thi: code xong, chờ E-7 trên máy nhà) | 2026-12-06 | BA (Issue #95) | Người dùng 2026-12-12: "Code, nhưng chưa chi tiền Hedra" |

Capability: `presenter-overlay` (mới), chạm `video-render`, `travel-content`, bài tập (`exercise.py`) · GitHub issue: #95 · Cấp: L

Số DR: đã fetch và quét mọi ref local/remote và mọi worktree ngày 2026-12-06; số lớn nhất là DR-0023 (có trên `main`), nên dùng DR-0024; đổi thành DR-0025 ngày 2026-12-09 vì DR-0024 đã được PR #97 (agent review kịch bản) dùng trên `main`. Tên file giữ `nguoi-dan-o-goc-video` để không gãy liên kết.

Lịch sử: 2026-12-06 bản đầu (GĐ1 ô góc $0, lip-sync để sau). 2026-12-09 người dùng chọn xen_ke + lip-sync ngay (trả lời Q-3: "làm thẳng kiểu xen kẽ có lip-sync"); DR viết lại § 1.0, 1.1, 2–13. 2026-12-09 (chiều) sửa theo góp ý Tech Lead + MKTG, xem § 13.1. 2026-12-12 người dùng duyệt "Code, nhưng chưa chi tiền Hedra": code xong (nhánh `claude/project-thread-p44lr7`), Dev-0 chưa chạy, kết quả ở § 13.2–13.6.

## 1. Bối cảnh

- **Yêu cầu (người dùng)**: thêm "một người nói ở một góc nhỏ" giống video của Kallaway (link YouTube `2byPP_9F0-Q`). Có 4 nhân vật ảnh AI (Gemini), mỗi người vài ảnh. Người dùng muốn có skill để thêm nhân vật và bật người dẫn. Sau khi xem clip mẫu 02 (§ 1.0), người dùng chọn kiểu **xen kẽ có mấp máy môi** làm đích đến ngay.

| # | Nhân vật | Loại video | Ảnh (tên file gốc) |
|---|----------|-----------|--------------------|
| P1 | Cô gái trẻ, nói tiếng Anh | du lịch (`travel.py`) | IMG_6595, IMG_6605, IMG_6596 (*) |
| P2 | Chàng trai trẻ review sản phẩm | sản phẩm (`demo.py`) | IMG_6594, IMG_6600, IMG_6606 |
| P3 | Phụ nữ trung niên, mẹo sống | chủ đề (`kind: topic`) | IMG_6593, IMG_6602, IMG_6607 |
| P4 | Đàn ông trung niên, áo khí công | bài tập (`exercise.py`) | IMG_6604, IMG_6608 (đứng toàn thân, phải cắt khung vai) |

(*) IMG_6596 trông như **một gương mặt khác** IMG_6595/6605, cần người dùng xác nhận (Q-1).

- **Kallaway: chưa xem được video** (máy cloud bị proxy chặn youtube.com). Bố cục lấy từ clip mẫu 02 người dùng gửi (§ 1.0), không từ video Kallaway.
- **Đã có** (đọc code 2026-12-09): 3 bộ dựng riêng.
  - `video_motion.render` (sản phẩm + chủ đề): dựng từng cảnh thành `_scene_{i}.mp4` (`_render_scene`), nối bằng `xfade` 0,3 s, rồi **đốt chữ sau khi nối** (C-0016-1). Audio cảnh `audio_N.mp3` phát **từ giây 0** (`audio_filter`, không cắt im lặng đầu).
  - `travel.render`: dựng từng cảnh (`_render_scene`: nền `[c]` → `_base_overlay` → phụ đề `SUB_Y` 1335), nối `-c:v copy`. Audio cắt `[s0, s1]` theo `_speech_bounds`, ghi `segments[i].speech_trim`.
  - `exercise.render`: một lệnh FFmpeg, mỗi cảnh `[base{i}]` (nền mờ + clip trong `VIDEO_BOX` 360/920) rồi chồng PNG chữ, `xfade`; audio cắt `[s0, s1]` như travel.
  - Giọng: `choose_persona` → `nu_nam` / `nam_bac`; travel `script.json → voice`. `post.txt` của cả 3 loại đã có dòng bật nhãn "Nội dung do AI tạo".
- **Chưa có**: khái niệm người dẫn, cấu hình nhân vật, lớp chồng, gọi API lip-sync, sổ chi.
- **Vùng an toàn**: số đo DR-0003 (`SAFE_TOP` 240, `SAFE_BOTTOM` 1570, `SAFE_SIDE` 60, cột nút `x ≥ 890` từ `y ≥ 1000`). DR-0003 vẫn là Đề xuất, hằng số chưa có trong code.
- **Ràng buộc ngoài**: không đổi `app.html` (đang xét duyệt TikTok). Shopee tạm dừng. Kênh chưa có quyền affiliate (TODO.md): người dẫn chưa đo được bằng đơn, chỉ bằng giữ chân người xem.
- **Máy cloud không gọi được `api.hedra.com`** (đã thử 2026-12-09, bị chặn). Gọi thật chỉ chạy trên máy nhà (Mac); trên cloud test bằng provider giả.

### 1.0 Clip mẫu 02 (người dùng gửi 2026-12-06)

Clip 43,5 s, người dẫn AI mấp máy môi. Chỉ xem khung hình 1 giây/lần, **không nghe được tiếng**, không biết công cụ. Chi tiết: `/mnt/project-files/clip-mau/mau-02/cong-thuc.md`.

- Người dẫn **toàn màn hình** ở hook (0–2 s) và 1–2 s đầu mỗi chương, tổng khoảng 11/44 s (~25%). Chữ hook / tiêu đề chương hiện **đè lên** mặt người.
- Một lần **chia đôi** (minh hoạ 55% trên, mặt 45% dưới) ở giây 3, nối hook sang nội dung.
- Phần còn lại là minh hoạ toàn màn hình, **không có ô nhỏ ở góc**.

Hệ quả: mặt người toàn màn hình mà đứng im thì lộ là ảnh tĩnh, nên đoạn toàn màn hình **bắt buộc** là clip lip-sync. Ô góc ảnh tĩnh (`goc`) chỉ còn là đường lùi $0.

### 1.1 Lip-sync: Hedra API (kiểm trang chính thức 2026-12-09) và chi phí

Nguồn: `hedra.com/docs/pages/developer/v3/model-jobs.md`, `files.md`, `billing.md`.

- Base `https://api.hedra.com/v3`. Header: trang model-jobs ghi `Authorization: Key <key_id>:<secret>`, trang quickstart chat ghi `Bearer` → Dev kiểm ở Dev-0.
- Tải file: `POST /v3/files` (multipart `file`) → `url` là handle sống ~1 giờ (`expires_at`). **Không cần URL công khai**.
- Chạy: `POST /v3/models/{model}` body `{"input": {...}}` → `job_id`. Ước giá **không tạo job**: `POST /v3/models/{model}/estimate` (cùng body; có cần tải ảnh/audio trước không: **chưa rõ**, Dev-0 kiểm). Trạng thái `GET /v3/jobs/{id}/status` (`IN_QUEUE | IN_PROGRESS | COMPLETED | FAILED`); kết quả `GET /v3/jobs/{id}` → `outputs[].url` (không gửi khoá tới host lưu trữ), có `cost`. Ví trả trước USD; thiếu tiền → `402 INSUFFICIENT_BALANCE`.
- Model: trang chỉ mục v3 không liệt kê Character-3; có OmniHuman 1.5 (ảnh + audio → người nói). Danh sách, `input_schema`, giá lấy bằng `GET /v3/models/{model}` và `GET /v3/models/{model}/openapi.json` → model id là cấu hình `PRESENTER_LIPSYNC_MODEL`, không viết cứng.
- Kết quả bị xoá sau 48 giờ (nguồn bên thứ ba lokeshkapoor.com/blog/hedra-pricing) → tải về ngay khi xong.

| Model (giá bên thứ ba, lokeshkapoor.com 21/9/2026) | 540p | 720p | 1080p | Ghi chú |
|---|---|---|---|---|
| Character 3 | 2,5 ¢/s | 5 ¢/s | 6,25 ¢/s | khung dọc 9:16: **chưa rõ**, Dev-0 kiểm |
| OmniHuman 1.5 | 16 ¢/s | | | nguồn đó ghi chỉ 16:9 → không hợp video dọc nếu đúng |

Ước tính (theo bảng trên, **phải kiểm bằng `/estimate`**): ~10 s lip-sync/video (§ 2.2) × 5 ¢/s (720p) ≈ **$0,50/video**; trần 12 s ≈ $0,60. 540p ≈ $0,25 nhưng mặt toàn màn hình 1080×1920 sẽ mờ → mặc định 720p, đổi được (`PRESENTER_LIPSYNC_RES`). Thời lượng tính tiền tối thiểu mỗi job: **chưa rõ** (Dev-0).

Lượt Gemini/Groq: **0** (dùng lại `audio_N.mp3` đã có).

Các cách khác (bản 2026-12-06, giá bên thứ ba): ảnh tĩnh động nhẹ $0 (giữ làm `goc`); OmniHuman trên fal.ai $0,16/s, cần URL công khai; SadTalker máy nhà $0 nhưng chưa đo tốc độ trên Mac, chất lượng kém; HeyGen/D-ID gói tháng, khó tự động.

## 2. Quyết định

**Làm thẳng bố cục `xen_ke` có lip-sync (Hedra) trong PR code đầu tiên. Người dẫn toàn màn hình ở hook và một số đầu chương rải đều, một lần chia đôi ở cảnh thứ hai (trừ bài tập), còn lại là minh hoạ như hiện nay; mặt toàn màn hình chỉ bao giờ là clip lip-sync, không bao giờ là ảnh tĩnh. Clip lip-sync chỉ được tạo khi người vận hành bấm "Tạo người dẫn nói (≈ $x)" rồi xác nhận trên Studio, hoặc chạy `demo.py --presenter-lipsync`; dựng lại thường chỉ dùng cache. Mọi job đã trả tiền được ghi sổ ngay khi tạo, nên lệnh bị ngắt không bao giờ trả tiền hai lần. Thiếu khoá, hết ngân sách tháng, lỗi, quá giờ → đường lùi `goc` (ô tròn ảnh tĩnh ở góc, $0). Người dẫn không bao giờ thêm lượt Gemini nào và không bao giờ làm hỏng dựng video.**

| # | Quyết định |
|---|-----------|
| Q-1 | Mỗi nhân vật một file `content/presenters/<id>.json` (commit). Thêm nhân vật = thêm JSON + ảnh, không sửa code. Lược đồ § 4.1 |
| Q-2 | Ảnh ở `PRESENTER_DIR` (mặc định `VIDEO_ROOT/_nguoi_dan/<id>/`), **không** commit. JSON ghi tên file + `sha256` + khung cắt. Ảnh thiếu / lệch `sha256` → không có người dẫn, `[PRESENTER_SKIPPED] <lý do>` |
| Q-3 | Cài đặt theo video: `script.json → presenter = {"id", "image", "layout", "position", "on"}`, `layout` = `xen_ke` (mặc định) \| `goc`. Video mới lấy từ `PRESENTER_AUTO` (mặc định `0` = tắt) và `applies_to`. Đổi người dẫn / bật / tắt / đổi `layout` chỉ cần dựng lại (`--render-only`), 0 TTS, 0 lượt lip-sync |
| Q-4 | Người dẫn chỉ hiện khi **giới tính khớp giọng**: sản phẩm/chủ đề/bài tập so `voice_persona` (`nu_nam` = nữ, `nam_bac` = nam); du lịch so `script.json → voice` với `audiences/<mã>.json → voices.edge.<gender>.voice`. Lệch → không có người dẫn, `[PRESENTER_SKIPPED] voice_mismatch`. Máy **không tự** đổi giọng. Riêng du lịch (giọng mặc định nam, P1 nữ): nếu người dùng đồng ý § 12 Q-5, Studio hiện nút "Đổi sang giọng nữ (miễn phí)" kèm thông báo "Đọc lại toàn bộ lời bằng giọng nữ edge, không tốn tiền"; bấm thì chạy `--render-only --revoice-all edge` với giọng `female` ($0, 0 Gemini) |
| Q-5 | Đoạn toàn màn hình, chia đôi theo từng loại video: § 2.2. Tổng lip-sync mỗi video ≤ min(`PRESENTER_LIPSYNC_MAX_S` = 12 s, 30% thời lượng video). Chọn: hook → chia đôi → đầu chương **rải đều** (lấy mỗi chương thứ k, k nhỏ nhất để tổng vừa trần, bắt đầu từ chương cuối cùng tính ngược để có mặt cả ở nửa sau video), không lấy liền các chương đầu cho tới khi hết trần. Đoạn không vừa trọn thì bỏ, không cắt ngắn dưới 1,0 s. Tất định (cùng đầu vào → cùng kế hoạch) |
| Q-6 | Trong đoạn toàn màn hình: clip phủ kín 1080×1920, **chữ phủ hiện có vẫn hiện đè lên** như clip mẫu; vị trí chữ không đổi. Khung cắt đặt sao cho **ô miệng** (`mouth`) không giao khung bao chữ nào của cảnh; không đặt được → bỏ đoạn đó, `[LIPSYNC_FALLBACK] scene=N mouth_covered`. **Nguồn khung chữ** từng bộ dựng: `video_motion` = `layer.getbbox()` từng lớp (như `render()` đang làm); `travel` = `_base_overlay` phải trả thêm danh sách hộp (`_text_block` + nhãn), **không** dùng `getbbox()` của cả PNG (dải tối 0–640 và 1200–1920 làm hộp ra cả khung); `exercise` = hộp của PNG `_overlay`. Travel: trong đoạn mặt, PNG chữ **không có dải tối** (bản thứ hai của `_base_overlay`, chỉ chữ + viền chữ), để dải tối không làm tối mặt. Chữ nhỏ "Người dẫn AI" trên mặt: chờ § 12 Q-6 |
| Q-7 | Chia đôi (sản phẩm, chủ đề, du lịch; **không** có ở bài tập vì đè clip động tác `VIDEO_BOX`): cảnh thứ hai, `PIECE_S` đầu. Ô trên 1080×864 (y 0–864) là mặt, **cắt từ chính clip 9:16 của đoạn đó** (một job, không job thứ hai), khung cắt đặt mắt/trán ở y ≥ 240 (`SAFE_TOP`); minh hoạ cảnh **thu nhỏ vừa ô y 864–1570** (giữ tỉ lệ, nền mờ hai bên). Mặt ở trên, khác clip mẫu (mặt ở dưới), vì phụ đề cụm ở `CAPTION_Y` 1270 / travel `SUB_Y` 1335 sẽ che miệng. Ô miệng giao chữ ở nửa trên → bỏ chia đôi, `[LIPSYNC_FALLBACK] scene=2 mouth_covered` |
| Q-8 | Điểm cắm, chồng clip với `enable='lt(t,L)'`, **dưới** mọi lớp chữ, không thêm lần mã hoá: `video_motion`: **một chỗ** trong lệnh nối của `render()`, trên từng luồng cảnh `[i:v]` trước `xfade` (giờ của luồng bắt đầu từ 0 nên không cần `setpts`); chỗ này đúng cho cả 3 đường mã hoá của `_render_scene` (ảnh `_shots_graph`, clip đủ dài, clip ngắn + `xfade`) và khi clip cảnh lỗi rơi về ảnh; chia đôi thu `[i:v]` vào ô dưới ngay tại đây. `travel`: trong `_render_scene` sau `[c]`, trước `_base_overlay` (giữ nối `-c:v copy`). `exercise`: sau `[base{i}]` / `[based{i}]`, trước PNG chữ. Clip phát **tốc độ 1,0** (không dùng `MAX_SLOWDOWN`), đổi fps sang fps của **bộ dựng** (`video_motion`/`travel` 25; `exercise` theo fps clip động tác, 24 với clip Gemini, `exercise.py:575`), `overlay=eof_action=pass`, bỏ tiếng của clip. Clip ngắn hơn L − 1 khung → coi là thiếu (`missing`) |
| Q-9 | Audio gửi lip-sync = **cắt từ `audio_N.mp3` đã có**, đúng đoạn sẽ phát: sản phẩm/chủ đề `[0, L]`; travel/bài tập `[s0, s0 + L]` với `s0` từ `exercise._speech_bounds` (import, không chép). 0 TTS. Ảnh gửi = ảnh cắt `portrait` (không gửi ảnh gốc). Thứ tự trong `--presenter-lipsync`: `stage` có → exit 9; `clean_gemini_audio` (như `demo.py:2483`); còn cảnh `line != audio_line` → **exit 13**, 0 lượt Hedra, Studio "Có câu vừa sửa chưa đọc lại, bấm Dựng lại video trước"; rồi mới lập kế hoạch + tính khoá cache → trả tiền → dựng. Nhờ vậy audio không bị ghi đè sau khi đã trả tiền |
| Q-10 | Provider: `PRESENTER_LIPSYNC = none` (mặc định) \| `hedra`; selfcheck dùng provider giả. Model `PRESENTER_LIPSYNC_MODEL` (không viết cứng), `PRESENTER_LIPSYNC_RES` (mặc định `720p`). Khoá cache = `sha256(sha256 ảnh gốc + portrait + sha256 byte audio_N.mp3 + s0 và L làm tròn ms + model + res)` (không băm PNG/PCM sinh ra vì Pillow/ffmpeg không ghim phiên bản). File: tải về `_cache/_tmp_<key>.mp4` → `ffprobe` số khung ≥ L × fps clip − 1 → `os.replace` thành `<key>.mp4`; khi dựng probe lại, lỗi = `missing`. Một job mỗi đoạn, trừ khi Dev-0 thấy giá tối thiểu mỗi job làm một job/video rẻ hơn |
| Q-11 | **Khi nào tốn tiền**: chỉ `demo.py --presenter-lipsync <thư mục>`. Lệnh (sau các bước Q-9): bỏ đoạn có cache → đoạn có job `pending` cùng khoá < 48 giờ trong sổ chi thì **tải về theo `job_id`, không tạo job mới** → ước giá các đoạn còn thiếu → tổng + mọi `pending` tháng này > ngân sách còn lại thì 0 job, thoát 0, `[LIPSYNC_FALLBACK] budget` → tải file lên và **gửi mọi job trước**, mỗi job ghi sổ `pending` ngay sau `POST /models` → poll chung mỗi 5–10 s, `PRESENTER_LIPSYNC_TIMEOUT_S` = 600 chỉ tính phần chờ (< `STUDIO_JOB_TIMEOUT_S` 1200) → job xong thì tải về cache và đổi sổ thành `done` (`cost` thật) → hết giờ: lưu clip đã xong, job còn lại giữ `pending` để lần bấm sau tải về → dựng như `--render-only`. `--render-only`, `--continue`, `--rerender`, `--approve`, CLI `--sheet`/`--travel`/launchd **không bao giờ** gọi provider |
| Q-12 | Số "≈ $x": `demo.py --presenter-lipsync <thư mục> --estimate` ($0, **không tải ảnh/audio lên**). Dev-0 kiểm `/estimate` có nhận chỉ thời lượng + độ phân giải không; không thì tính tại máy = giá mỗi giây từ `GET /v3/models/{model}` × số giây. Studio chạy như `--review` (`studio.py:365–398`): tiến trình riêng, khoá riêng (không chiếm slot job), timeout 30 s, kết quả lưu `script.json → presenter_estimate {keys, usd, at}` theo bộ khoá đoạn (bộ khoá đổi thì ước lại). Hiện "≈ $0,50 · còn $8,20 trong tháng". Không có khoá / không mạng → nút ẩn, chữ "Chưa dùng được người dẫn nói, video dùng ô góc" |
| Q-13 | Dựng khi thiếu clip: thiếu clip **hook** → cả video dùng `goc`, `[LIPSYNC_FALLBACK] layout`; thiếu đoạn khác → đoạn đó là minh hoạ, `[LIPSYNC_FALLBACK] scene=N missing`. Studio: chọn Xen kẽ mà đang lùi về `goc` → nhãn cố định cạnh nút Duyệt "Đang dùng ô góc vì chưa tạo người dẫn nói"; thiếu vài đoạn → "N đoạn người dẫn chưa có, bấm Tạo người dẫn nói (≈ $x)". Không bao giờ hiện mặt toàn màn hình bằng ảnh tĩnh |
| Q-14 | `goc` (đường lùi hoặc người vận hành chọn): ô tròn 300 px (220–400), viền trắng 6 px, thở nhẹ 1,00 ↔ 1,02 chu kỳ 4 s, viền sáng khi có tiếng; vị trí = ô đầu tiên trong `positions` nằm trong vùng an toàn DR-0003 và không giao khung chữ nào; hiện mọi cảnh trừ `cta` và thẻ chữ travel; không ô nào hợp → `[PRESENTER_HIDDEN] scene=N`. Tất định |
| Q-15 | Studio: ô "Người dẫn" ở trang video: Tắt / nhân vật (lọc theo loại video), ảnh, kiểu "Xen kẽ (người dẫn nói)" / "Ô góc (ảnh tĩnh, miễn phí)", nút "Tạo người dẫn nói (≈ $x)". Bấm nút → **ước lại giá ngay** → hộp xác nhận: "Sẽ trừ ≈ $x từ ví Hedra, còn $y trong tháng. Không hoàn tiền nếu lỗi giữa chừng. Có thể đợi tới 10 phút." [Tạo] [Huỷ]; trong lúc chạy hiện tiến độ "Đã xong k/n đoạn". Lưu bằng `PUT /api/studio/videos/{folder}` (trường `presenter`) + "Dựng lại video". Danh sách: `GET /api/studio/presenters`. Không tải ảnh người qua Studio (dùng skill `/nguoi-dan`) |
| Q-16 | Nhãn AI: `post.txt` có dòng `[ ] Video có người dẫn do AI tạo (<tên>): BẮT BUỘC bật nhãn 'Nội dung do AI tạo'`. Video có người dẫn hiện trong `video.mp4` (bất kỳ kiểu nào): nút Duyệt chỉ bấm được khi đã tick "Đã bật nhãn Nội dung do AI tạo khi đăng"; API approve thiếu `ai_label_ack` → 409 tiếng Việt; CLI `--approve` in nhắc (không có tick ở CLI, giống `post.txt`) |
| Q-17 | Người dẫn là **người dẫn chuyện, không chứng thực** (C-0025-1). Khi `presenter.on`: câu ngôi thứ nhất số ít nói **trải nghiệm, cảm nhận hoặc khuyên mua** bị gắn cờ `[PRESENTER_CLAIM]` → `script.json → presenter_claims`, Studio cờ "Người dẫn nói như đã trải nghiệm", Duyệt 409 / `--approve` exit 4 tới khi sửa lời. Mẫu (danh sách `CLAIM_PATTERNS` trong `presenter.py`, chữ thường, bỏ dấu câu): chủ ngữ `tôi \| mình \| em \| tui` + `đã \| từng \| hay \| rất \| cực \| vẫn \| đang \| khuyên \| thích \| mê \| xài \| dùng \| thấy \| bị`; tiếng Anh `I \| I'm \| I've \| my` + `tried \| use \| used \| love \| like \| recommend \| visited \| been \| went \| felt`. Ngoại lệ: "mình" sau danh từ chỉ người nghe (`cơ thể mình`, `nhà mình`, `da mình` khi nói chung) không tính, danh sách ngoại lệ trong code; nhầm thì sửa lời (không có nút "giữ nguyên") |
| Q-18 | Video thơ (`poetry.py`), CapCut (`capcut_export.py`), style `story` **không** có đoạn toàn màn hình; style `story` vẫn được `goc` ở cảnh không phải `story`/`cta` |

### 2.1 Nhân vật → loại video → giọng hiện có

| Nhân vật (id đề xuất) | `applies_to` | Giọng hiện có | Khớp? |
|-----------------------|--------------|---------------|-------|
| P1 `co-gai-du-lich` | `travel` | edge `en-US-AvaNeural` (`voices.edge.female`) | Mặc định travel đang `male` → luôn `voice_mismatch` tới khi đổi giọng (Q-4, § 12 Q-5) |
| P2 `chang-trai-san-pham` | `product` | `nam_bac` (Puck / NamMinh) | Chỉ khớp sản phẩm `nam_bac` (điện tử, máy móc, ô tô, thể thao). Phần lớn sản phẩm `nu_nam` không có người dẫn → § 12 Q-7 |
| P3 `co-trung-nien` | `topic` | `nu_nam` (Leda / HoaiMy) | Giới tính khớp, **tuổi lệch** → § 12 Q-8, MKTG xem E-7 trước khi bật |
| P4 `chu-khi-cong` | `exercise` | `nam_bac` | Như P3 |

### 2.2 Đoạn người dẫn theo loại video

`HOOK_S` = 3,0 s, `PIECE_S` = 1,5 s; mỗi đoạn dài min(giá trị đó, thời lượng cảnh − 0,3 s xfade). Mọi đoạn bắt đầu ở giây 0 của cảnh. Đầu chương chọn rải đều theo Q-5.

| Loại (bộ dựng) | Hook (toàn màn hình, `HOOK_S`) | Chia đôi (`PIECE_S`) | Đầu chương (toàn màn hình, `PIECE_S`) | Không bao giờ |
|---|---|---|---|---|
| Sản phẩm (`video_motion`, `segments[].kind`) | cảnh 0 (`product` hook) | cảnh 1 | cảnh `product` từ chỉ số 2 | `cta` (cần thấy ảnh hàng + giá + giỏ), `story` |
| Chủ đề (`kind: topic`) | cảnh 0 | cảnh 1 | cảnh `topic` từ chỉ số 2 | `outro` |
| Du lịch (`travel`, `beat`) | cảnh 0 (`hook`) | cảnh 1 (`bridge` hoặc `answer` đầu) | cảnh đầu của beat `b`, nếu không phải cảnh 1 | `teaser`, `outro` (`END_KINDS`), thẻ chữ khi ô miệng bị chữ thẻ che |
| Bài tập (`exercise`) | cảnh 0 (`ex_intro` / `ex_info` đầu) | **không có** | **không có** | mọi `ex_step`, `ex_end`, `ex_recap` |

Bài tập chỉ có hook: lời mỗi bước tả động tác đúng lúc clip động tác đang chạy trong `VIDEO_BOX` (y 360–920); mặt hay chia đôi đều đè lên hình mẫu. Sản phẩm không đặt mặt lên `cta` vì đó là chỗ bán hàng.

Ví dụ: video sản phẩm 5 cảnh (hook, 3 `product`, `cta`) ~35 s → 3 + 1,5 + 1,5 + 1,5 = 7,5 s lip-sync ≈ $0,38 ở 720p (giá bên thứ ba).

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| P1 | `xen_ke` + lip-sync Hedra ngay, chỉ các đoạn § 2.2, bấm tay + xác nhận mới tốn tiền, cache, sổ chi có `pending`, trần tháng, lùi về `goc` | ⭐ | Đúng kiểu người dùng chọn (clip mẫu 02); ~$0,50/video, có trần; dựng lại $0 nhờ cache; mọi lỗi vẫn ra video |
| P2 | GĐ1 `goc` ảnh tĩnh trước, lip-sync sau (bản 2026-12-06) | Loại | Người dùng đã chọn thẳng xen kẽ (2026-12-09). Giữ `goc` làm đường lùi |
| P3 | Lip-sync toàn bài | Loại | $1–2,50/video (Character 3) và không giống clip mẫu (mặt chỉ ~25%) |
| P4 | Tự gọi lip-sync khi dựng (`--render-only`, `--continue`) | Loại | Sửa chữ rồi dựng lại có thể tốn tiền mà người vận hành không biết; trái C-0025-7 |
| P5 | SadTalker máy nhà / OmniHuman fal.ai / HeyGen | Loại (lúc này) | SadTalker chưa đo trên Mac, chất lượng kém; fal cần URL công khai và đắt; HeyGen khó tự động. Provider cắm thêm được bằng DR mới |

## 4. Thay đổi cấu trúc

| Dữ liệu / file | Trước | Sau | Lý do |
|----------------|-------|-----|-------|
| `content/presenters/<id>.json` | — | cấu hình nhân vật (commit) | Q-1 |
| `PRESENTER_DIR` (ngoài repo) | — | `<id>/<ảnh>`, `_cache/<key>.mp4` (`_tmp_<key>.mp4` khi đang tải), `_spend.json` | Q-2, Q-10, Q-11, C-0025-4 |
| `script.json` | — | `presenter` `{id, image, layout, position, on}`; `presenter_pieces` `[{scene, mode: full\|split, seconds, key}]` (kế hoạch lần dựng gần nhất); `presenter_estimate` `{keys, usd, at}`; `presenter_claims` | Q-3, Q-12, Q-13, Q-17 |
| `PRESENTER_DIR/_spend.json` (một máy một sổ, không theo worktree) | — | `{"YYYY-MM": {"spent_usd", "jobs": [{at, folder, key, job_id, estimate, cost, status: pending\|done\|failed\|lost}]}}`. Đọc–kiểm–ghi trong `fcntl.flock`, ghi `_tmp_` + `os.replace`. Ngân sách còn lại = trần − `cost` của `done` − `estimate` của `pending` và `lost` | Q-11, C-0025-10 |
| `post.txt` | dòng nhãn AI chung | thêm dòng người dẫn AI | Q-16 |
| `.env` | — | `PRESENTER_DIR`, `PRESENTER_AUTO=0`, `PRESENTER_LIPSYNC=none`, `HEDRA_API_KEY`, `PRESENTER_LIPSYNC_MODEL`, `PRESENTER_LIPSYNC_RES=720p`, `PRESENTER_BUDGET_USD=10`, `PRESENTER_LIPSYNC_MAX_S=12`, `PRESENTER_LIPSYNC_TIMEOUT_S=600` | Q-3, Q-5, Q-10, Q-11 |
| Mã thoát `demo.py` | 3, 4, 5, 6, 7, 9, 12 | thêm **13**: `--presenter-lipsync` khi còn câu chưa đọc lại | Q-9 |
| File tạm trong thư mục video | — | `_presenter_*.png`, `_lip_*.wav` (bắt đầu `_`, Drive bỏ qua, xoá sau lệnh) | Q-8, Q-9 |

### 4.1 Lược đồ JSON nhân vật

```json
{
  "id": "chang-trai-san-pham",
  "name": "Người dẫn sản phẩm",
  "role": "Dẫn chuyện, không chứng thực sản phẩm",
  "gender": "male",
  "age_group": "young",
  "applies_to": ["product"],
  "images": [{"file": "IMG_6594.png", "sha256": "<64 hex>",
              "crop": [x0, y0, x1, y1], "portrait": [x0, y0, x1, y1], "mouth": [x0, y0, x1, y1]}],
  "default_image": 0,
  "shape": "circle",
  "size": 300,
  "positions": ["top_right", "mid_left", "top_left"]
}
```

`crop`: hình vuông đầu–vai cho ô `goc`. `portrait`: khung 9:16 gửi lip-sync. `mouth`: ô miệng trong ảnh gốc (kiểm Q-6, Q-7). Toạ độ pixel ảnh gốc. Không có trường giọng (Q-4).

### 4.2 Luồng

```
Người bấm "Tạo người dẫn nói (≈ $x)" → ước lại giá → hộp xác nhận → job demo.py --presenter-lipsync <thư mục>
   stage? → exit 9 · clean_gemini_audio · còn line != audio_line? → exit 13
   presenter.plan(script, loại, khung chữ)  → các đoạn § 2.2 trong trần Q-5 → khoá cache (Q-10)
   bỏ đoạn có cache · đoạn có pending < 48 h → tải theo job_id
   ước giá phần còn lại → (giá + pending) > còn lại tháng? → [LIPSYNC_FALLBACK] budget
   POST /files → POST /models (mọi đoạn) → sổ: pending (flock) → poll chung 5–10 s (≤ 600 s)
   → tải outputs (client không header, giới hạn byte) → _tmp_ → probe → _cache/<key>.mp4 → sổ: done
   → dựng (như --render-only)
Dựng thường (--render-only / --continue / --rerender):
   presenter tắt / lệch giọng / thiếu ảnh   → dựng như cũ, [PRESENTER_SKIPPED]
   xen_ke, có cache hook hợp lệ             → chồng clip ở đầu cảnh dưới lớp chữ; đoạn thiếu/hỏng → minh hoạ
   xen_ke, thiếu hook / goc                 → ô tròn ảnh tĩnh (Q-14)
```

## 5. Kế hoạch công việc

Dev-0 trước (máy nhà). Sau đó A1, A2 song song; B, C, D song song sau A1; không nhóm nào sửa chung file.

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | DR, spec L3, skill nháp, TODO.md | BA | issue #95, `/tmp/nd/brief2.md`, `/tmp/nd/reviews.md` | DR-0025, `presenter-overlay.md`, `agent/commands/nguoi-dan.md` | `docs/`, `agent/commands/` |
| 2 | Trả lời § 12; nạp tiền ví Hedra; chép ảnh vào `PRESENTER_DIR`; đọc điều khoản Hedra (Q-10) | Người dùng | § 12 | trả lời | — |
| 3 | **Dev-0 (máy nhà, ≤ 1 giờ, ≤ $1)**: header auth đúng; `GET /v3/models/...` → model id có khung dọc 9:16, `input_schema`, giá mỗi giây; `/estimate` có cần tải file lên không, giá 1,5 s và 3 s (giá tối thiểu mỗi job?); 1 job thật 3 s 720p: **thời gian chờ** (đủ cho 600 s khi gửi song song?), fps, có tiếng, `cost`, **khung đầu clip đã đang nói chưa** (giây 0); API có trả redirect không; job FAILED có bị trừ tiền không. Ghi vào § 13 | Dev | § 1.1 | lệnh + số đo | báo cáo |
| 4 | A1: `presenter.py` (JSON, hash, cắt, kế hoạch đoạn § 2.2 + trần rải đều, kiểm ô miệng theo nguồn khung chữ Q-6, vị trí `goc`, sinh filter đầy đủ / chia đôi, `CLAIM_PATTERNS`), 4 JSON mẫu, `scripts/selfcheck_presenter.py` (ảnh giả) | Dev | § 2, § 4 | code | `presenter.py`, `content/presenters/`, `scripts/` |
| 5 | A2: `presenter_lipsync.py`: stdlib HTTP; lời gọi có khoá dùng opener **không theo redirect** (như `travel._NoRedirect`, `travel.py:355`); tải `outputs[].url` bằng client không header, giới hạn byte như `MAX_MEDIA_BYTES`; lỗi chỉ in mã HTTP + host; provider `hedra` + giả; cắt audio; cache `_tmp_` + probe; ước giá (`/estimate` hoặc giá × giây); sổ chi `_spend.json` + `flock` + `pending`; gửi hết rồi poll chung | Dev + Tech Lead | Dev-0 | code | `presenter_lipsync.py` |
| 6 | B: `video_motion.render` (chèn trên `[i:v]` trong lệnh nối, chia đôi thu minh hoạ) + `demo.py` (khung chữ mỗi cảnh, cờ `--presenter-lipsync [--estimate]`, thứ tự Q-9, exit 13, `post.txt`, Q-17) | Dev | #4, #5 | code | `video_motion.py`, `demo.py` |
| 7 | C: `travel._render_scene` + `_base_overlay` trả hộp chữ và bản không dải tối; `exercise.render` (fps bộ dựng, `eof_action=pass`); `post.txt` 2 loại | Dev | #4 | code | `travel.py`, `exercise.py` |
| 8 | D: Studio `GET /presenters`, `PUT` nhận `presenter`, job `presenter_lipsync`, tiến trình `estimate` riêng (như `--review`, 30 s), hộp xác nhận + tiến độ, tick nhãn AI ở Duyệt (`ai_label_ack`), nhãn "Đang dùng ô góc…", nút đổi giọng travel (nếu Q-5 đồng ý) | Dev | #6 | code | `backend/app/api/studio.py`, `backend/app/web/studio.html` |
| 9 | Soát diff theo bảng D, C-0025-*, C-0001-1/2/3, C-0016-1 | Reviewer | diff | báo cáo | — |
| 10 | Soát: khoá/URL không lộ (log, `script.json`, `str(exception)`), không theo redirect, đường dẫn ảnh không thoát `PRESENTER_DIR`, `flock` sổ chi, không trả tiền hai lần khi bị `killpg`, timeout < 1200 s, RAM FFmpeg, travel giữ `-c:v copy` | Tech Lead | diff | báo cáo | — |
| 11 | Bảng D + E cloud bằng provider giả trên bản sao (`sandbox-render`), edge-tts | Tester | § 10 | báo cáo | thư mục tạm |
| 12 | E-7 (Hedra thật, 1 video) trên máy nhà | Người dùng + Dev | — | video thật | máy nhà |
| 13 | Xem khung hình 4 loại: mặt rõ, môi khớp, chữ không che miệng/mắt, chia đôi, so với clip mẫu 02; P3/P4 giọng–tuổi | MKTG | video bản sao + E-7 | `marketing-review.md` | — |
| 14 | Kết quả, SSoT § 8, chốt skill `/nguoi-dan` | BA | báo cáo | DR, docs | — |

Việc sau (không chặn PR đầu): (a) cắt đoạn đầu chương ở ranh giới cụm từ thay vì đúng 1,5 s (MKTG gợi ý 11), tuỳ E-7; (b) trường tuỳ chọn `eyes` trong JSON để cảnh báo "mắt bị chữ che" (chữ hook y 120–400), MKTG gợi ý 10.

## 6. Rủi ro và giả định

| ID | Nội dung | Ảnh hưởng | Xử lý |
|----|----------|-----------|-------|
| R-1 | Model Hedra không ra khung dọc 9:16, hoặc OmniHuman chỉ 16:9 | Mặt bị cắt / mờ khi phóng | Dev-0; nếu chỉ có ngang thì dừng, báo người dùng (không tự đổi provider) |
| R-2 | Giá thật khác bảng bên thứ ba; giá tối thiểu mỗi job | Ngân sách sai | Ước giá trước mỗi lần; sổ chi lấy `cost` thật |
| R-3 | Tải ảnh mặt + giọng lên bên thứ ba; điều khoản dùng thương mại API **chưa rõ** | Pháp lý / bị khoá | § 12 Q-10; chỉ gửi ảnh đã cắt + đoạn audio, chỉ sau khi người bấm (C-0025-9) |
| R-4 | Ô miệng bị chữ hook che ở nhiều cảnh | Ít đoạn người dẫn | Q-6 bỏ đoạn; MKTG xem; chỉnh `portrait` trong JSON |
| R-5 | Môi lệch tiếng do fps clip khác fps bộ dựng | Lộ AI | Q-8 tốc độ 1,0, `fps` filter theo bộ dựng; D-10 đo |
| R-6 | Hedra chậm / treo; Studio `killpg` job ở 1200 s; mất điện giữa chừng | Trả tiền hai lần hoặc mất clip đã trả | Sổ ghi `pending` ngay sau `POST /models`; lần sau tải theo `job_id` (< 48 giờ), không tạo job mới; ngân sách tính cả `pending`; gửi hết job trước rồi poll chung, chờ ≤ 600 s (Q-11, C-0025-10) |
| R-7 | TikTok coi mặt AI là AIGC phải dán nhãn | Bị gỡ / giảm phân phối | Q-16: checklist + tick bắt buộc ở Duyệt; chữ "Người dẫn AI" chờ § 12 Q-6 |
| R-8 | Giọng lệch tuổi (P3, P4); IMG_6596 khác mặt | Thiếu tin cậy | § 12 Q-8, Q-1; C-0025-3 |
| R-9 | `CLAIM_PATTERNS` bắt nhầm ("mình" chỉ người xem) hoặc lọt câu lạ | Chặn Duyệt oan / lọt chứng thực | Danh sách ngoại lệ; D-21 có ca bắt và ca không bắt; MKTG đọc lời ở E-7 |
| R-10 | Audio bị ghi đè sau khi đã trả tiền (`clean_gemini_audio`, đọc lại câu) | Clip đã trả không khớp khoá → mất | Thứ tự Q-9, exit 13; khoá băm byte `audio_N.mp3` |
| R-11 | Cache file cụt (mất mạng khi tải) | Mặt dừng hình giữa đoạn | `_tmp_` + probe + `os.replace`; probe lại khi dựng (Q-10) |
| A-1 | Số đo vùng an toàn DR-0003 còn đúng | — | Như DR-0003 R-1 |
| A-2 | Máy nhà gọi được `api.hedra.com` | — | Dev-0 kiểm |

## 7. Ràng buộc mới

| ID | Ràng buộc | Lý do | Phạm vi | Điều kiện gỡ |
|----|-----------|-------|---------|--------------|
| C-0025-1 | Người dẫn AI không nói trải nghiệm, cảm nhận cá nhân hay khuyên mua ở ngôi thứ nhất; có người dẫn thì câu như vậy (Q-17) bị gắn cờ và chặn Duyệt | Người dẫn AI chứng thực = bịa | `demo.py`, `travel.py`, `exercise.py`, Studio | Không gỡ |
| C-0025-2 | Người dẫn không tạo lượt Gemini TTS nào. Audio lip-sync cắt từ `audio_N.mp3` có sẵn; giọng lệch thì không hiện. Đọc lại bằng edge chỉ khi người vận hành bấm đổi giọng (Q-4) | Quota Gemini 10/ngày; C-0001-1 | mọi bộ dựng, `presenter_lipsync.py` | — |
| C-0025-3 | Một nhân vật một gương mặt; mọi ảnh trong một JSON được người dùng xác nhận cùng người | Nhất quán | `content/presenters/` | — |
| C-0025-4 | Không commit ảnh người, ảnh cắt, clip lip-sync, sổ chi. Chỉ commit JSON | Repo công khai | repo | — |
| C-0025-5 | Người dẫn và lip-sync không bao giờ làm dựng video thất bại; mọi lỗi → bỏ đoạn / `goc` / không người dẫn + log `[PRESENTER_` / `[LIPSYNC_` | Video là việc chính | `presenter.py`, `presenter_lipsync.py`, 3 bộ dựng | — |
| C-0025-6 | Mặt người toàn màn hình hoặc chia đôi **chỉ** bằng clip lip-sync, không bằng ảnh tĩnh; ô miệng không bị chữ che. Ô `goc` nằm trong vùng an toàn DR-0003 và không giao khung chữ | Ảnh tĩnh to lộ giả; không che chữ / nút TikTok | `presenter.py` | DR mới |
| C-0025-7 | API lip-sync trả tiền chỉ được gọi từ `--presenter-lipsync` (người bấm + xác nhận), khi `PRESENTER_LIPSYNC=hedra`, có `HEDRA_API_KEY`, và giá ước + `pending` ≤ ngân sách còn lại tháng. Không lệnh nào khác (dựng, duyệt, Sheet, launchd, `--estimate`) tạo job | Chi phí do người vận hành quyết | `demo.py`, `presenter_lipsync.py`, Studio | — |
| C-0025-8 | Tổng lip-sync mỗi video ≤ min(`PRESENTER_LIPSYNC_MAX_S`, 30% thời lượng); chỉ các đoạn § 2.2 | Chặn chi phí | `presenter.py` | DR mới |
| C-0025-9 | `HEDRA_API_KEY` chỉ ở `.env`; log, `script.json`, sổ chi, `str(exception)`, thông báo lỗi Studio không chứa khoá hay URL kết quả có chữ ký (chỉ mã HTTP + host). Lời gọi có khoá không theo redirect; tải kết quả không gửi header, có giới hạn byte. Chỉ gửi ra ngoài ảnh cắt `portrait` và đoạn audio, **chỉ sau khi người bấm** (ước giá không tải file lên) | Bảo mật, dữ liệu người | `presenter_lipsync.py`, Studio | — |
| C-0025-10 | Mỗi job trả tiền được ghi sổ `pending` (có `job_id`) ngay sau khi tạo, trong `flock`; không tạo job mới cho khoá đang có `pending` < 48 giờ; `pending`/`lost` tính vào ngân sách | Không trả tiền hai lần khi bị ngắt | `presenter_lipsync.py` | — |
| C-0025-11 | Video có người dẫn chỉ được Duyệt trên Studio khi người vận hành tick "Đã bật nhãn Nội dung do AI tạo khi đăng" | Quy định AIGC TikTok | Studio, `studio.py` | DR mới |

supersedes: không có (DR chưa duyệt, sửa tại chỗ). Giữ nguyên C-0001-1/2/3, C-0016-1, C-0015-6, C-0020-4.

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/presenter-overlay.md` (mới) | Spec L3 | ✅ 2026-12-12 (theo code) |
| `docs/specs/architecture/capabilities/video-render.md` | 1 mục trỏ sang `presenter-overlay.md` | ✅ 2026-12-12 |
| `docs/specs/architecture/capabilities/travel-content.md` | Người dẫn, `_base_overlay` không dải tối khi có mặt, đổi giọng nữ khi có P1 | ✅ 2026-12-12 (nút đổi giọng: không làm, Q-5 chưa trả lời) |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Bật người dẫn, nút "Tạo người dẫn nói", hộp xác nhận, đọc số tiền, tick nhãn AI | ✅ 2026-12-12 (mục 4f) |
| `agent/commands/nguoi-dan.md` | Bỏ "BẢN NHÁP" khi code xong | ✅ 2026-12-12 (`nguoi-dan/1`) |
| `.claude/CLAUDE.md` | Mục "Người dẫn", `--presenter-lipsync`, exit 13, dòng chi phí Hedra trong bảng AI Tools | ✅ 2026-12-12 (thêm exit 14, 15) |
| `.env.example` | 9 biến ở § 4 | ✅ (Dev A, thêm 6 biến `HEDRA_*` chờ Dev-0) |
| `TODO.md` | Quyết định đang mở, chi tiêu tháng | ✅ 2026-12-12 |

## 9. File thay đổi

Mới: `presenter.py`, `presenter_lipsync.py`, `content/presenters/*.json` (4), `scripts/selfcheck_presenter.py`. Sửa: `video_motion.py`, `demo.py`, `travel.py`, `exercise.py`, `backend/app/api/studio.py`, `backend/app/web/studio.html`, `.env.example`. Không đổi: `app.html`, `layout_rules.py`, `poetry.py`, `capcut_export.py`, `content/travel/*`.

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định cho code

Provider giả: ghi clip màu đặc có số khung = độ dài audio × fps giả (mặc định 25), đếm lượt gọi theo loại (`files`, `models`, `estimate`, `status`, tải), trả `cost` định sẵn / lỗi / 402 / treo / chậm N giây / redirect. Mọi ca trên bản sao, edge-tts, không Gemini.

| D | Loại | Điều kiện đầu vào | Mong đợi | Cách kiểm |
|---|------|-------------------|----------|-----------|
| D-1 | Bình thường | Sản phẩm `nam_bac` 5 cảnh, P2, `xen_ke`, provider giả, ngân sách $10 | `--presenter-lipsync` thoát 0; `presenter_pieces` = cảnh 0 full 3,0 s, cảnh 1 split 1,5 s, cảnh 2–3 full 1,5 s, không `cta`; 4 file cache; sổ có 4 job `done` | `jq .presenter_pieces`; `ls _cache`; `jq` `_spend.json` |
| D-2 | Bình thường | Như D-1 cho chủ đề (P3), du lịch giọng nữ (P1), bài tập (P4) | Đoạn đúng § 2.2; bài tập **chỉ cảnh 0**, không split; du lịch không `teaser`/`outro` | `jq`; selfcheck kế hoạch đoạn |
| D-3 | Bình thường | Sau D-1, `--render-only` | 0 lượt provider; khung giây 1 = màu clip giả, chữ hook hiện trên; giây 3,5 = minh hoạ cũ | đếm lượt; `review_frames.py` |
| D-4 | Bình thường | Audio clip lip-sync | Đoạn gửi đi = `[0, L]` (sản phẩm) / `[s0, s0+L]` (travel, bài tập); `sha256` mọi `audio_*.mp3` không đổi; thời lượng `video.mp4` như khi tắt (±1 khung) | provider giả lưu input; `shasum`; `ffprobe` |
| D-5 | Biên | Video 20 s (trần 30% = 6 s) | Tổng `seconds` ≤ 6; giữ hook + split, bỏ đầu chương không vừa trọn | `jq` tổng |
| D-6 | Biên | Ô miệng giao khung chữ pill cảnh 1 | Không split ở cảnh 1, `[LIPSYNC_FALLBACK] scene=2 mouth_covered`, cảnh khác vẫn có | log, `jq` |
| D-7 | Lỗi | Giá ước $0,60, sổ tháng đã `done` $9,70, trần $10; và ca `done` $9,20 + `pending` $0,50 | Cả hai: 0 job; thoát 0; `[LIPSYNC_FALLBACK] budget`; video dựng `goc` | đếm lượt `models`; log |
| D-8 | Lỗi | Không có `HEDRA_API_KEY` / `PRESENTER_LIPSYNC=none` | 0 lượt; `[LIPSYNC_FALLBACK] off`; Studio ẩn nút | log; TestClient |
| D-9 | Lỗi | Provider giả FAILED ở đoạn 3 / 402 | Đoạn lỗi không cache, sổ `failed` (cost 0 trừ khi job trả `cost`); video vẫn dựng (đoạn lỗi = minh hoạ; hook lỗi = `goc`); thoát 0; không còn tiến trình con | log; `jq` sổ; `pgrep` |
| D-10 | Bình thường | Clip giả 30 fps dài đúng L; bộ dựng 25 fps (sản phẩm) và 24 fps (bài tập clip Gemini) | Tốc độ 1,0: số khung mặt = round(L × fps bộ dựng) ±1, không `xN slower` | đếm khung đổi màu |
| D-11 | Hồi quy | `presenter` không có / `on: false` | Lệnh FFmpeg và `video.mp4` giống hệt trước DR | so chuỗi filter / hash với `main` trên bản sao |
| D-12 | Hồi quy | Travel có người dẫn | Nối vẫn `-c:v copy`; cổng `visual_ok` / `claim_check` như cũ | `grep` lệnh; `--approve` |
| D-13 | Lỗi | Thiếu clip hook trong cache (xoá file) khi `--render-only` | Cả video `goc`, `[LIPSYNC_FALLBACK] layout`, không mặt toàn màn hình | log, khung hình |
| D-14 | Biên | Sửa lời cảnh 2 rồi `--render-only` | Đoạn cảnh 2 = minh hoạ, `scene=3 missing`; Studio báo "1 đoạn người dẫn chưa có" | log; TestClient |
| D-15 | Lỗi | Ảnh thiếu / lệch hash / JSON hỏng / `id` lạ | Không người dẫn, `[PRESENTER_SKIPPED] <lý do>`, exit 0; `PUT` `id` lạ → 400 tiếng Việt | log; TestClient |
| D-16 | Lỗi | P2 trên video `nu_nam`; P1 trên travel giọng nam | `voice_mismatch`, 0 lượt provider | log; đếm lượt |
| D-17 | Bình thường | `layout: goc` | Ô tròn ở vị trí đầu tiên hợp lệ, không cảnh `cta`; không giao khung chữ | selfcheck |
| D-18 | Lỗi | Log / `script.json` / sổ chi / phản hồi lỗi Studio / `str(exception)` sau D-1, D-9, D-29 | Không chứa giá trị `HEDRA_API_KEY` hay URL `outputs`; lỗi chỉ có mã HTTP + host | `grep -r` khoá giả + đường dẫn URL giả |
| D-19 | Lỗi | `PUT` thiếu `X-Studio`; `image` có `../`; `POST` lipsync thiếu `X-Studio` | 403; 400; 403 | TestClient |
| D-20 | Bình thường | `--estimate` | 0 lượt `models` và 0 lượt `files` (không tải ảnh/audio); sổ không đổi; in số $ và còn lại; Studio chạy ở tiến trình riêng, không chiếm slot job, dừng ở 30 s | đếm lượt; TestClient khi đang có job dựng |
| D-21 | Lỗi | Có người dẫn, lời: "Mình đã dùng thử 1 tuần", "Mình hay bị khô da", "Mình từng đi Đà Lạt", "Mình rất thích món này", "Mình khuyên bạn mua", "I love this", "I recommend it", "I visited Hoi An"; cùng câu khi tắt; câu không bắt: "Giữ cơ thể mình ấm", "Bạn nên thử" | 8 câu đầu: `[PRESENTER_CLAIM]`, Duyệt 409 / exit 4. Khi tắt: Duyệt như cũ. 2 câu cuối: không cờ | TestClient + CLI + selfcheck |
| D-22 | Hồi quy | `--sheet`, `--travel --sheet`, `travel_daily.py --dry-run`, `--continue`, `--approve` | 0 lượt provider | đếm lượt |
| D-23 | Hồi quy | `selfcheck_motion.py`, `selfcheck_layout.py`, `selfcheck_travel_media.py`, `selfcheck_presenter.py`; video thơ, `--capcut` | OK; thơ/CapCut không đổi | chạy lại |
| D-24 | Bình thường | `--approve` có người dẫn | `post.txt` có dòng "Video có người dẫn do AI tạo" | `grep` |
| D-25 | Lỗi | Provider giả chậm 30 s; giết lệnh (`killpg`) sau khi đã `POST /models`; chạy lại `--presenter-lipsync` | Lần 2: 0 lượt `models` mới, tải theo `job_id` cũ, sổ `pending` → `done`; tổng tiền = 1 lần | đếm lượt; `jq` sổ |
| D-26 | Biên | Sổ có `pending` cùng khoá, `at` cũ hơn 48 giờ | Đánh `lost` (vẫn tính ngân sách), tạo job mới nếu đủ ngân sách | `jq` sổ; đếm lượt |
| D-27 | Lỗi | Sửa lời cảnh 0, chưa dựng lại, bấm Tạo người dẫn nói | Exit 13, 0 lượt provider, Studio "bấm Dựng lại video trước". Sau `--render-only` rồi `--presenter-lipsync` rồi `--render-only`: lần dựng cuối 0 `missing` (trúng cache) | exit code; log; đếm lượt |
| D-28 | Biên | Video `tts_provider: gemini` mà `clean_gemini_audio` đổi `audio_0.mp3` | Khoá tính sau khi làm sạch; `--render-only` ngay sau trúng cache | `jq .presenter_pieces[].key`; log |
| D-29 | Lỗi | Provider giả trả 302 cho lời gọi có khoá; host tải kết quả ghi lại header; kết quả lớn hơn giới hạn byte | Không theo redirect (đoạn lỗi); host tải không nhận `Authorization`; file quá lớn bị bỏ, không cache | log provider giả |
| D-30 | Lỗi | Tải kết quả cụt (đóng kết nối giữa chừng); và file cache bị cắt bớt tay trước `--render-only` | Không còn `_tmp_`, không `<key>.mp4`; dựng coi là `missing` | `ls _cache`; log |
| D-31 | Bình thường | 4 đoạn, mỗi job giả chậm 4 s; và `PRESENTER_LIPSYNC_TIMEOUT_S=5` với một job chậm 20 s | Tổng chờ < 10 s (gửi hết rồi poll chung); ca 2: 3 clip vào cache, job chậm còn `pending` | đo giờ; `jq` sổ |
| D-32 | Lỗi | Hai tiến trình ghi sổ cùng lúc (selfcheck) | Không mất mục nào | selfcheck |
| D-33 | Bình thường | Travel cảnh hook có người dẫn | Kiểm miệng theo hộp `_text_block` (không ra `mouth_covered` vì dải tối); khung giây 1: vùng mặt không bị dải tối | selfcheck; `review_frames.py` |
| D-34 | Bình thường | Chia đôi sản phẩm cảnh 1 | Ô trên y 0–864 là clip (mắt ≥ 240), minh hoạ thu vào y 864–1570, cùng một clip/job | khung hình; đếm lượt |
| D-35 | Biên | Chủ đề 10 cảnh, trần cho phép 3 đầu chương | Đầu chương rải đều (có ít nhất 1 ở nửa sau video), không phải 3 cảnh liền sau cảnh 1 | `jq .presenter_pieces` |
| D-36 | Lỗi | Duyệt video có người dẫn không có `ai_label_ack`; có tick | 409 tiếng Việt; có tick → như cũ | TestClient |
| D-37 | Biên | Clip ngắn hơn L − 1 khung | Coi `missing`, không đóng băng khung cuối | log; khung hình |

### 10.2 E2E

| E | Kịch bản | Mong đợi |
|---|----------|----------|
| E-1 | (cloud, provider giả) Studio → video sản phẩm `nam_bac` → Người dẫn P2, "Xen kẽ" → thấy "≈ $x" → "Tạo người dẫn nói" → hộp xác nhận → Tạo | Tiến độ k/n; video có mặt (màu giả) ở hook, cảnh 2 chia đôi (mặt trên), đầu cảnh 3–4; chữ hiện trên mặt; cảnh CTA không mặt |
| E-2 | Như E-1 cho chủ đề (P3), du lịch giọng nữ (P1), bài tập (P4) | Theo § 2.2 (bài tập chỉ hook) |
| E-3 | Sửa lời cảnh 3, "Dựng lại video" | Không tốn tiền; Studio báo đoạn chưa có + nút với số $ mới (chỉ đoạn đó) |
| E-4 | Đặt trần $0,10 | Bấm nút → video dùng ô góc, thông báo "Hết ngân sách tháng"; nhãn "Đang dùng ô góc vì chưa tạo người dẫn nói" cạnh Duyệt |
| E-5 | Chọn P1 cho video du lịch giọng nam | Báo lệch giọng; nếu Q-5 đồng ý: nút "Đổi sang giọng nữ (miễn phí)" |
| E-6 | Chọn "Ô góc (ảnh tĩnh, miễn phí)" | Ô tròn không che chữ/giá/phụ đề |
| E-7 | (máy nhà, Hedra thật, sau § 12 Q-4) 1 video sản phẩm | Môi khớp tiếng từ giây 0, mặt rõ ở 720p, số $ trong sổ ≈ số ước; MKTG so với clip mẫu 02 |
| E-8 | Duyệt video có người dẫn | Phải tick "Đã bật nhãn Nội dung do AI tạo khi đăng" mới bấm được |

### 10.3 Cổng chất lượng

`scripts/selfcheck_presenter.py` OK cùng self-check cũ. Reviewer, Tech Lead không còn mục chặn. MKTG không có mức "Chặn" ở E-1, E-2, E-7. Dev-0 ghi trong § 13 trước khi làm A2. P3/P4 chỉ bật cho video thật sau khi MKTG xem E-7.

## 11. Những gì KHÔNG làm

- Không tự gọi lip-sync khi dựng, duyệt, chạy Sheet hay launchd (C-0025-7). Không lip-sync toàn bài.
- Không hiện mặt to bằng ảnh tĩnh (C-0025-6). Không đổi vị trí chữ hiện có.
- Không thêm lượt Gemini TTS, không tự đọc lại giọng vì người dẫn (C-0025-2). Giọng trung niên là DR khác nếu cần.
- Không chia đôi, không đầu chương ở video bài tập.
- Không tải ảnh người lên qua Studio; không commit ảnh/clip/sổ chi; không người dẫn ở video thơ, CapCut, `app.html`.
- Không cài provider thứ hai (fal, SadTalker, HeyGen) trong DR này. Không tạo ảnh nhân vật bằng API.

## 12. Câu hỏi mở cho người dùng

| Q | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | IMG_6596 (áo khoác đen, Hội An) có cùng cô gái với IMG_6595/6605 không? | Không chắc thì bỏ khỏi P1 (C-0025-3) | |
| Q-2 | Ô `goc` (đường lùi): tròn hay vuông bo góc; trên-phải hay giữa-trái? | Tròn 300 px, trên-phải rồi giữa-trái | |
| Q-3 | Đích đến `xen_ke` (lip-sync trả tiền) hay `goc` ($0)? | — | 2026-12-09: "làm thẳng kiểu xen kẽ có lip-sync" → `xen_ke` ngay, `goc` chỉ là đường lùi |
| Q-4 | Trần $/tháng và provider? | Hedra, `PRESENTER_BUDGET_USD=10` (≈ 16–20 video ở 720p theo giá bên thứ ba), sửa được trong `.env`. **Mặc định tạm, chờ xác nhận** | |
| Q-5 | Video du lịch mặc định giọng nam nên P1 (nữ) luôn bị lệch giọng. Cho Studio hiện nút "Đổi sang giọng nữ (miễn phí)" (đọc lại cả video bằng edge, $0, có thông báo) khi chọn P1? | Có, chỉ video người vận hành chọn P1; giọng mặc định travel giữ nam | |
| Q-6 | Có thêm chữ nhỏ "Người dẫn AI" trong vùng an toàn ở đoạn hook (ngoài nhãn TikTok bắt buộc tick khi Duyệt)? | Có (MKTG khuyên; $0, minh bạch với người xem). Nếu anh không muốn thì chỉ giữ nhãn TikTok + tick | |
| Q-7 | P2 chỉ khớp sản phẩm giọng nam (điện tử, máy móc, ô tô, thể thao); phần lớn sản phẩm đọc giọng nữ không có người dẫn. Tạo thêm một nhân vật nữ trẻ cho sản phẩm? | Có: anh tạo 1–3 ảnh trong Gemini app ($0), BA/agent thêm JSON bằng `/nguoi-dan them` | |
| Q-8 | P3, P4 trung niên nhưng giọng trẻ. Chấp nhận tạm? | Chấp nhận tạm nhưng chỉ bật cho video thật sau khi MKTG xem E-7 | |
| Q-9 | `PRESENTER_AUTO` mặc định tắt (bật tay từng video)? | Có | |
| Q-10 | Anh đã đọc điều khoản Hedra về dùng thương mại video tạo bằng API và việc tải ảnh mặt AI lên chưa? (BA chưa kiểm được) | Anh kiểm trước khi nạp tiền ví | |
| Q-11 | Cho phép Dev-0 chi ≤ $1 trên máy nhà để đo model, khung dọc, giá tối thiểu, thời gian chờ? | Có | |

## 13. Kết quả

Tóm tắt (2026-12-12): người dùng duyệt DR với lựa chọn "Code, nhưng chưa chi tiền Hedra". Code xong 3 commit + vòng sửa 1 trên nhánh `claude/project-thread-p44lr7` (`e928ad9`, `ea1a0a8`, `b4e66ad`). Reviewer vòng 2 và Tech Lead: không còn mục Chặn. Mọi kiểm chạy trên cloud bằng provider giả. **Chưa có**: Dev-0, E-7 (Hedra thật), MKTG xem khung hình. Chi tiêu Hedra tới nay: $0.

### 13.1 Góp ý review 2026-12-09 (DR, trước khi code)

| Nguồn · mục | Xử lý ở |
|-------------|---------|
| TL Chặn 1 (trả tiền 2 lần khi `killpg`) | Q-11, § 4 sổ chi, R-6, C-0025-10, D-25, D-26 |
| TL Chặn 2 (audio bị ghi đè sau khi trả tiền) | Q-9 thứ tự + exit 13, Q-10 khoá, R-10, D-27, D-28 |
| TL Chặn 3 (gọi tuần tự quá 600 s) | Q-11 gửi hết rồi poll chung, Dev-0 đo thời gian, D-31 |
| TL Nên 4 (`/estimate` tải file) | Q-12, C-0025-9, Dev-0, D-20 |
| TL Nên 5 (redirect, URL lộ trong lỗi) | C-0025-9, việc #5, D-18, D-29 |
| TL Nên 6 (cache hỏng) | Q-10, R-11, D-30 |
| TL Nên 7 (khoá cache không băm dữ liệu sinh ra) | Q-10 |
| TL Nên 8 (3 đường mã hoá `video_motion`) | Q-8 chèn trong lệnh nối `render()`; Q-7 thu minh hoạ; D-34 |
| TL Nên 9 (`_base_overlay` cả khung, dải tối) | Q-6 nguồn khung chữ + bản không dải tối, D-33 |
| TL Nên 10 (sổ theo máy, `flock`) | § 4, C-0025-10, D-32 |
| TL Gợi ý 11 (`--estimate` như `--review`) | Làm luôn: Q-12, D-20 |
| TL Gợi ý 12 (fps bài tập, `eof_action`, import `_speech_bounds`) | Làm luôn: Q-8, Q-9, D-10, D-37 |
| MKTG Chặn 1 (cờ trải nghiệm quá hẹp) | Q-17, C-0025-1, R-9, D-21 |
| MKTG Nên 2 (tick nhãn AI; chữ "Người dẫn AI") | Q-16, C-0025-11, D-36, E-8; chữ nhỏ → § 12 Q-6 |
| MKTG Nên 3 (rải đầu chương) | Q-5, D-35 |
| MKTG Nên 4 (chia đôi: mắt, thu minh hoạ, cắt từ cùng clip) | Q-7, D-34 |
| MKTG Nên 5 (chia đôi đè clip bài tập) | Bỏ chia đôi bài tập: § 2.2, D-2 |
| MKTG Nên 6 (Q-4 mâu thuẫn, travel luôn lệch) | Q-4, § 2.1, § 12 Q-5, E-5 |
| MKTG Nên 7 (P2 chỉ nam; P3/P4 tuổi) | § 2.1, § 12 Q-7, Q-8, § 10.3 |
| MKTG Nên 8 (hộp xác nhận, tiến độ, ước lại giá) | Q-15, E-1 |
| MKTG Nên 9 (nhãn "Đang dùng ô góc") | Q-13, E-4 |
| MKTG Gợi ý 10 (miệng giây 0; mắt bị chữ che) | Dev-0 đo giây 0; `eyes` → việc sau (§ 5) |
| MKTG Gợi ý 11 (cắt ở ranh giới cụm từ) | Việc sau (§ 5), tuỳ E-7 |

### 13.2 Việc đã làm

| # | Việc | Kết quả |
|---|------|---------|
| 3 | Dev-0 (máy nhà) | **Chưa chạy**: người dùng chọn chưa chi tiền Hedra (2026-12-12). Code dùng mặc định chờ Dev-0, xem § 13.5 |
| 4 | A1 `presenter.py`, 4 JSON `content/presenters/`, `scripts/selfcheck_presenter.py` | Xong. `sha256` tính từ ảnh thật. P1 bỏ IMG_6596 theo đề xuất BA (Q-1 chưa trả lời). Toạ độ `crop`/`portrait`/`mouth` là **ước lượng theo mắt**, cần chỉnh khi xem E-7 |
| 5 | A2 `presenter_lipsync.py` | Xong (Hedra + provider giả `PRESENTER_LIPSYNC=fake`, chỉ chạy trong tiến trình). Vòng sửa 1: hạn chung ≤ 900 s tính từ đầu lệnh, bản ghi `submitting` trước POST, kiểm trần trong cùng `flock`, `--max-usd`, dọn file tạm |
| 6 | B `video_motion.py`, `demo.py` | Xong: `--presenter-lipsync DIR [--estimate] [--max-usd X]`, exit 13/14/15, `presenter_pieces`/`presenter_layout`/`presenter_claims`, dòng nhãn AI trong `post.txt`, tự dựng lại sau lip-sync (`[LIPSYNC_REBUILT]`). `scripts/selfcheck_presenter_render.py` |
| 7 | C `travel.py`, `exercise.py` | Xong: hộp chữ + bản không dải tối (travel), clip hook bài tập theo fps bộ dựng, ô góc, đường lùi. Vòng sửa 1: `presenter_scenes()` cho lip-sync travel/bài tập, cổng `presenter_claims`. `scripts/selfcheck_presenter_travel_ex.py` |
| 8 | D Studio | Xong: `GET /presenters`, ảnh xem trước, `PUT presenter`, `POST …/presenter/estimate` (30 s, khoá riêng), `POST …/presenter/lipsync` (bắt buộc `confirm` + `usd`), tiến độ k/n, tick nhãn AI, nhãn ô góc, cờ lời trải nghiệm, cảnh báo lệch giọng. `scripts/selfcheck_studio_presenter.py`. Nút "Đổi sang giọng nữ" (Q-5) **không làm** vì Q-5 chưa trả lời |
| 9, 10 | Reviewer, Tech Lead | § 13.3 |
| 11 | Tester | § 13.4 |
| 12, 13 | E-7, MKTG | Chưa làm (cần Hedra thật trên máy nhà) |

### 13.3 Review

Reviewer vòng 1 (3 Chặn, 3 Nên sửa, 7 Gợi ý) và Tech Lead (2 Nên sửa, 5 Gợi ý, 2 Nợ kỹ thuật). Dev sửa một vòng; Reviewer vòng 2: **không còn mục Chặn**.

| Mục | Vấn đề | Xử lý |
|-----|--------|-------|
| R Chặn 1 | `--presenter-lipsync` thoát 4 với travel/bài tập → hai loại này không bao giờ có clip | Sửa: `travel.presenter_scenes`, `exercise.presenter_scenes` dùng chung tính cảnh với bộ dựng |
| R Chặn 2 | Travel/bài tập không chặn lời trải nghiệm (C-0025-1) | Sửa: `presenter.report_claims` dùng chung; `travel.approve` exit 4; bài tập `finish` không duyệt |
| R Chặn 3 | Job lip-sync không dựng lại video nhưng Studio báo "Đã tạo xong" | Sửa: `_lipsync_rebuild`, exit **14** khi dựng lỗi; Studio chỉ báo xong khi `job.rebuilt` |
| R Nên 4 / TL 6 | `--estimate` ghi audio/`script.json` | Sửa: chỉ đọc; audio Gemini chưa làm sạch → `needs_render` |
| R Nên 5 | Studio không biết giọng travel | Sửa: đọc `voices.edge`, thêm `voice_unknown` |
| R Nên 6 / TL 1 | Ảnh `crop` sai / FFmpeg lỗi làm hỏng cả video (trái C-0025-5) | Sửa: kiểm hộp theo cỡ ảnh thật, bắt mọi lỗi, dựng lại không người dẫn ở cả 3 bộ dựng |
| TL 2 | Hạn chờ tính sau khi gửi job, không kẹp | Sửa: hạn ≤ 900 s tính từ đầu lệnh, dọn file tạm |
| TL 3, 4 | Khe trả tiền mà sổ không biết; hai tiến trình cùng vượt trần | Sửa: `submitting` trước POST, kiểm trần + ghi trong một `flock` |
| TL 5 | Xác nhận không gắn số tiền | Sửa: `usd` bắt buộc → `--max-usd`, giá tăng > 20 % → exit **15**, 0 job |
| R 7, 8, 9 | Khoá `presenter_layout`, `presenter_estimate {keys}`, `FOLDER_ARGS` | Sửa |
| R 10 / N-1 | `default_setting` (`PRESENTER_AUTO`) chưa nối; bài tập "Chỉ xem" trên Studio, không có cờ CLI bật người dẫn | **Để sau** (§ 13.5) |
| R 12 | Studio coi `PRESENTER_LIPSYNC=fake` là dùng được | Để sau: máy nhà không đặt `fake` |
| N-2 | Chữ "đợi tới 10 phút" chưa đúng (có dựng lại) | Sửa ở Studio: "có thể đợi tới 15 phút", nói rõ quá giờ thì bấm Dựng lại, không trừ tiền lần nữa |
| N-3 | CLI dựng lại khi `needs_render` có sẵn dù không tạo đoạn nào | Giữ nguyên (không sai) |
| TL 7, 8, 9 | `trim` nhánh chia đôi (+164 MB RAM, +11 % thời gian); `_alpha_bands` chép đôi; `_cache` không dọn | Nợ kỹ thuật (§ 13.5). Điều kiện bài tập theo `presenter.on`: đã sửa |

Kiểm của Reviewer: C-0001-1/2/3, C-0016-1, C-0025-7, C-0025-9 đạt; không lời gọi Gemini mới; `app.html` và `/api/creator` không đổi.

### 13.4 Kết quả test

Tester chạy trước vòng sửa 1 (cloud, provider giả, ảnh thật chép vào `PRESENTER_DIR` tạm, không mạng/Gemini/Groq/Hedra). Ghi nguyên kết luận:

| D / E | Kết quả Tester |
|-------|----------------|
| D-1, D-2 (sản phẩm, chủ đề) | PASS |
| D-2 (du lịch, bài tập) | PASS ở mức dựng (selfcheck); E2E bằng CLI không chạy được (exit 4, "chưa nối"). Đã sửa ở vòng sửa 1 (R Chặn 1), kiểm lại bằng selfcheck của Dev + Reviewer vòng 2; **Tester chưa chạy lại** |
| D-3, D-20 | PASS |
| D-11 (tắt người dẫn = `main`) | PASS (sha256 `video.mp4` = bản `origin/main`) |
| D-7, D-13, D-15, D-16, D-17, D-21, D-27 | PASS |
| D-34 | PASS (nhìn khung) |
| D-6 / D-33 | PASS |
| D-5, 9, 10, 12, 14, 18, 19, 22, 23, 24–26, 28–32, 35–37 | PASS qua selfcheck, không dựng lại E2E |
| E-1, E-2 (cloud) | PASS sản phẩm + chủ đề; du lịch/bài tập chỉ selfcheck |
| E-3..E-6, E-8, giao diện Studio | Cần người kiểm / `selfcheck_studio_presenter` OK (API), không xem giao diện |
| E-7, số $ thật, môi khớp, độ nét 720p | Cần máy nhà |
| Nghe giọng / môi (clip giả là ảnh tĩnh) | Cần người kiểm |

Selfcheck sau vòng sửa 1 (log của Dev): `selfcheck_presenter`, `selfcheck_presenter_render`, `selfcheck_presenter_travel_ex`, `selfcheck_studio_presenter`, `selfcheck_motion`, `selfcheck_layout`, `selfcheck_travel_media`, `selfcheck_travel_hook`, `selfcheck_travel_stuck`, `selfcheck_studio_labels`, `selfcheck_delete`, `selfcheck_concepts`: đều OK. `selfcheck_studio_job` có một assert (SIGKILL sau 10 s) lỗi trong sandbox cloud, không do DR này; cần chạy lại trên máy nhà.

### 13.5 Lệch so với DR, mặc định tạm, việc sau

| Mục | Nội dung |
|-----|----------|
| Bài tập | Studio vẫn "Chỉ xem" cho video bài tập, không có ô "Người dẫn AI". Lip-sync bài tập chỉ chạy bằng `demo.py --presenter-lipsync` sau khi sửa tay `script.json → presenter`. E-2 bài tập chưa qua theo luồng Studio. Việc sau: mở bài tập trên Studio (PR riêng) |
| Bật người dẫn | Chỉ bật được trên Studio (sản phẩm, chủ đề, du lịch). `PRESENTER_AUTO` / `presenter.default_setting` có trong code nhưng **chưa nối** vào tạo video mới (Reviewer N-1, R 10), không có cờ CLI bật người dẫn. Mặc định đang tắt nên chưa ảnh hưởng. Nối vào cần người dùng đồng ý |
| Dev-0 | Chưa chạy (người dùng chưa chi tiền Hedra, 2026-12-12). Các biến sau là **mặc định chờ Dev-0**: `PRESENTER_LIPSYNC_MODEL` (trống = `character-3`, chưa biết có 9:16), `HEDRA_BASE_URL`, `HEDRA_AUTH_SCHEME` (mặc định `key`), `HEDRA_INPUT_JSON` (tên trường input là phỏng đoán), `HEDRA_ESTIMATE_MODE` (mặc định `local` = giá/giây × giây, không gọi mạng), `HEDRA_PRICE_PER_S_USD` (trống = bảng bên thứ ba), `HEDRA_MIN_BILLED_S` (0, chưa rõ). Chưa biết: tên trường phản hồi, job FAILED có bị trừ tiền không (code ghi cost 0), thời gian chờ thật, miệng đã nói ở giây 0, fps clip, Hedra có khoá idempotency không |
| Q chưa trả lời | Q-1, Q-2, Q-4..Q-11 vẫn trống. Code theo đề xuất BA: bỏ IMG_6596, ô tròn trên-phải, trần $10, `PRESENTER_AUTO=0`. Q-5 (nút đổi giọng nữ) và Q-6 (chữ "Người dẫn AI" trên mặt) **không làm** |
| Mã thoát mới | `demo.py --presenter-lipsync`: **13** còn câu sửa chưa đọc lại (0 tiền); **14** đã tạo clip (đã trả tiền) nhưng dựng lại lỗi, bấm Dựng lại không trả lại; **15** giá vượt số đã xác nhận > 20 %, 0 job. 4 = thư mục không phải 4 loại / chưa lập được kế hoạch. CLI `presenter_lipsync.py` trả 4 cho travel/bài tập (dùng `demo.py`) |
| Nợ kỹ thuật | `_alpha_bands` (và trước đây `_presenter_post_line`) chép ở `travel.py` + `exercise.py`, nên chuyển vào `presenter.py`; `PRESENTER_DIR/_cache` không có chính sách dọn; `split_filter` không `trim` nhánh phụ (+164 MB RAM, +11 % thời gian với 2 đoạn, Tech Lead đo); `per_job` đặt trước = ước trung bình nên giá thật một đoạn có thể cao hơn chút (trần vẫn giữ theo ước) |
| Rủi ro | Job lip-sync travel có thể gần 1200 s khi lip-sync dùng hết 900 s rồi dựng lại; khi đó `needs_render` giữ nguyên, clip đã lưu, bấm Dựng lại (không trả tiền lại) |

### 13.6 Việc còn lại trước khi bật thật

1. Người dùng trả lời Q-4 (trần $), Q-10 (điều khoản Hedra), Q-11 (cho Dev-0 chi ≤ $1), Q-1 (IMG_6596).
2. Máy nhà: chép ảnh vào `PRESENTER_DIR/<id>/`, chạy Dev-0, ghi số đo vào mục này, chỉnh `.env` (`HEDRA_*`).
3. E-7 một video sản phẩm P2; MKTG xem khung hình (môi, mặt, chữ che miệng), chỉnh toạ độ trong JSON nếu cần.
4. Tester chạy lại E-2 du lịch/bài tập bằng CLI sau vòng sửa 1 (provider giả).

## 14. Liên quan

DR-0003 (vùng an toàn), DR-0016 (`video_motion`, C-0016-1), DR-0001 (C-0001-1/2/3), DR-0012 (giọng persona), DR-0015 (nhãn ảnh AI travel), DR-0020 (C-0020-4 timeout job). Code: `demo.py` (`choose_persona`, `clean_gemini_audio`, `_scene_plan`, `_motion_scene`, `_text_product`, `CAPTION_Y`, `render_video`, `publish_to_tiktok`), `video_motion.py` (`_render_scene`, `_shots_graph`, `_clip_scene`, `audio_filter`, `render`), `travel.py` (`_render_scene`, `_base_overlay`, `_NoRedirect`, `MAX_MEDIA_BYTES`, `render`, `END_KINDS`, `_shape_story`, `SUB_Y`), `exercise.py` (`build_script`, `render`, `_speech_bounds`, `VIDEO_BOX`), `backend/app/api/studio.py` (`STUDIO_JOB_TIMEOUT_S`, tiến trình `--review`). Clip mẫu: `/mnt/project-files/clip-mau/mau-02/cong-thuc.md`. Nghiên cứu: issue #95, `/tmp/nd/brief2.md`. Review: `/tmp/nd/reviews.md`.
