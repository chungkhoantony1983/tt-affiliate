# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## TikTok Affiliate Automation — AI Workflow Framework

> **CDD (Capability Driven Design)**: Framework theo artifact-placement-guide.
> Design specs nằm tại `docs/specs/` (L1~L4). Agent chỉ chứa AI workflow tooling.
> File này là `agent/CLAUDE.md` (`.claude` → symlink tới `agent/`).

---

## Nguyên tắc cơ bản

- **Ngôn ngữ**: Tài liệu nội bộ và docs → **tiếng Việt**. Code/log/commit → **tiếng Anh**.
- **Tiền tệ**: VND (₫) cho revenue, USD ($) cho chi phí API/SaaS.
- **Số liệu**: Chỉ dùng số có nguồn gốc rõ ràng. Không ước đoán.
- **Secrets**: Không hardcode API keys. Luôn dùng `.env` (gitignored).
- **Storage**: Video/audio/ảnh render không commit vào git (video render lưu tại `VIDEO_ROOT` ngoài repo, mặc định `~/Documents/tiktok_video`; log và file tạm đặt trong `storage/`).
- **Ưu tiên**: TikTok Shop Affiliate. Mọi việc liên quan Shopee đang tạm dừng (`SHOPEE_ENABLED=false`).
- **Tiến độ**: `TODO.md` là nơi theo dõi pipeline, milestone và quyết định đang mở. Cập nhật sau mỗi việc xong.

---

## Lệnh thường dùng

```bash
# Cài đặt (ffmpeg lấy qua imageio-ffmpeg, không cần Homebrew)
python3 -m venv .venv && .venv/bin/pip install -r requirements-demo.txt
cp .env.example .env                       # bắt buộc: GROQ_API_KEY

# Tạo video (demo.py)
.venv/bin/python demo.py --sheet                  # Google Sheet (SPREADSHEET_ID trong .env), tab "Tiktok"
.venv/bin/python demo.py --sheet-row 2            # tạo video cho 1 dòng cụ thể trên Google Sheet / CSV (dòng >= 2)
.venv/bin/python demo.py --sheet --fill-only      # chỉ điền ô trống từ link TikTok, không làm video
.venv/bin/python demo.py --csv products.csv
.venv/bin/python demo.py --product "Tên SP" --price 189000 --images a.jpg,b.jpg \
                         --points "Ý 1|Ý 2|Ý 3" --style simple
.venv/bin/python demo.py --create-json storage/studio-logs/create-input.json  # Studio: viết kịch bản video mới (kind product|topic), dừng ở bước soạn bố cục
.venv/bin/python demo.py --suggest-json FILE.json   # Studio (DR-0022): in 3 kịch bản mở đầu (1-2 lượt Groq) dạng JSON ra stdout
.venv/bin/python demo.py --rerender storage/videos/<thư mục>   # sau khi thêm canh_N.png; không gọi lại AI
.venv/bin/python demo.py --render-only storage/videos/<thư mục> [--revoice-all edge]  # Studio: đọc lại câu đã sửa + dựng
.venv/bin/python demo.py --continue storage/videos/<thư mục> [--revoice-all edge]  # Studio (DR-0014): dựng theo bố cục đã soạn; chỉ đọc giọng cảnh mới/đổi lời
.venv/bin/python demo.py --rewrite storage/videos/<thư mục>     # Studio (DR-0014): AI viết lại theo script.json → rewrite_request
.venv/bin/python demo.py --review storage/videos/<thư mục>      # Studio (DR-0024): agent review kịch bản, chỉ gắn cờ → _script_review.json; luôn exit 0 khi ghi được kết quả
.venv/bin/python script_review.py --selftest                    # tự kiểm review (CLI agent giả)
.venv/bin/python scripts/selfcheck_layout.py                    # tự kiểm luật bố cục + đổi tên file (Groq/TTS giả)
.venv/bin/python scripts/selfcheck_motion.py                    # tự kiểm bộ dựng chuyển động (DR-0016)
.venv/bin/python demo.py --presenter-lipsync storage/videos/<thư mục> [--estimate]  # DR-0025: tạo clip người dẫn nói (Hedra, TỐN TIỀN, chỉ khi người dùng bảo) rồi tự dựng lại; --estimate = chỉ in giá ($0, 1 dòng JSON)
.venv/bin/python scripts/selfcheck_presenter.py                 # tự kiểm người dẫn (kế hoạch đoạn, sổ chi, Hedra giả); thêm selfcheck_presenter_render / _presenter_travel_ex / _studio_presenter
.venv/bin/python demo.py --approve storage/videos/<thư mục>     # Studio: post.txt → Drive → status=done
.venv/bin/python demo.py --capcut storage/videos/<thư mục>       # xuất video sản phẩm sang dự án CapCut (không gọi AI; DR-0013)
# --voice edge|gemini chọn giọng cho video mới (edge = miễn phí, không tốn lượt Gemini)
# Cờ khác: --skip-approval, --keep-local, --tab <tên tab>, --output-dir <dir>, --url, --notes

# Video du lịch Việt Nam tiếng Anh (tab Travel, không bán hàng; DR-0002, DR-0008)
.venv/bin/python demo.py --travel --sheet                       # 1 video/lần → status=review
.venv/bin/python scripts/travel_daily.py --install              # launchd 07:00 mỗi ngày: 1 video tới review (bỏ qua khi ≥2 video chờ duyệt), nhắc giờ đăng từ tab "Lich dang"; --dry-run, --uninstall
.venv/bin/python demo.py --travel --refresh-facts storage/videos/<thư mục> [--confirm id1,id2]  # làm mới dữ kiện quá 30 ngày; --confirm = đã kiểm tay trang chính thức
# --approve / --render-only dùng chung lệnh trên, tự nhận thư mục travel qua topic.json

# Video bài tập (giáo trình content/exercise_curriculum.json): hình nét mực do ink_figure.py tự vẽ, $0 (DR-0036)
.venv/bin/python demo.py --exercise | --exercise-rerender <thư mục>
.venv/bin/python scripts/selfcheck_ink_figure.py                # chạy sau khi sửa 'steps' hoặc STEPS

# Video thơ Đường – Tống (không bán hàng; DR-0021): nội dung ở content/poetry/poems.json, ra VIDEO_ROOT/sport
.venv/bin/python poetry.py --list | --poem <id> | --next | --all   # --force làm lại, --still N xem trước, --voice none

# Service local: app.html (đăng nhập TikTok, gửi video vào inbox) + trang Studio /studio (tạo mới, duyệt, sửa video)
.venv/bin/uvicorn --app-dir backend app.creator_main:app --host 127.0.0.1 --port 8000
# hoặc bấm đúp scripts/mo-studio.command (bật service nếu chưa chạy, mở http://127.0.0.1:8000/studio)

# Stack backend đầy đủ (đang hoãn, xem "Kiến trúc thực tế")
docker compose -f docker/docker-compose.yml up -d
```

- **Không có test suite hay linter.** Kiểm tra thay đổi bằng cách chạy chính pipeline (`simple` là mặc định, nhanh vì không cần ảnh nhân vật).
- `scripts/test_*.py`, `scripts/run_perfume.py`, `scripts/run_suitcase.py` là script Shopee, `raise SystemExit` ngay khi chạy, không phải test.

---

## Kiến trúc thực tế

### Hai lớp code

1. **MVP đang chạy**: script ở root `demo.py` + `product_sources.py` (Google Sheet, đọc trang TikTok Shop) + `drive_upload.py`. **Không import gì từ `backend/`.** Render bằng FFmpeg qua `subprocess` + Pillow (không dùng moviepy).
2. **`backend/`** (FastAPI + Celery + Postgres + Redis + N8N, thiết kế trong `docs/specs/`): **đang hoãn** đến khi M1–M3 trong `TODO.md` chứng minh có đơn. Chỉ một phần đang dùng thật: `backend/app/creator_main.py` + `app/api/creator.py` + `app/services/tiktok/`, phục vụ `app.html`; `app/api/studio.py` + `app/web/studio.html` cho trang Studio. Phần còn lại (`app/main.py`, Celery tasks) mới kiểm tra import, chưa test với Postgres/Redis/API thật.

### Luồng `demo.py`

```
input (Sheet / CSV / CLI)
 → autofill_row        chỉ điền ô trống: product_sources.fetch_tiktok_product + Groq extract_product_facts
 → generate_script     Groq, JSON "segments" (kind: story | product | cta), style simple (mặc định, tự động hoàn toàn) | story (chỉ khi cần: cột `style`/`--style story`, cần ảnh nhân vật)
 → choose_persona + generate_voiceovers   Gemini TTS mặc định; hết quota → cả video chuyển edge-tts
 → generate_story_images   IMAGE_PROVIDER=manual (mặc định) → ghi prompts.txt, status=needs_images
 → render_video        1080×1920, 25fps; VIDEO_MOTION=1 (mặc định) → video_motion.py (DR-0016): cú máy ≤ 3,5 s,
                       hoà tan giữa cảnh, phụ đề cụm, chữ phủ sau khi nối, clip canh_{i+1}.mp4/.mov;
                       VIDEO_SFX=1 bật tiếng "vút" (mặc định tắt); VIDEO_MOTION=0 = kiểu ảnh tĩnh cũ
 → duyệt               APPROVAL_MODE=web (mặc định): dừng, status=review → duyệt trên Studio (demo.py --approve)
                       APPROVAL_MODE=terminal: approval_step mở video, hỏi y/n
 → publish_to_tiktok   STUB: chỉ ghi post.txt (caption + checklist đăng tay)
 → move_to_drive       nếu có DRIVE_FOLDER_ID: upload rồi XOÁ thư mục local (trừ khi --keep-local)
 → sheet status=done
```

- **Thư mục output**: `VIDEO_ROOT/<product|sport|travel>/<YYYYmmdd_HHMMSS>_<slug>/` (mặc định `~/Documents/tiktok_video`, cấu hình qua biến `VIDEO_ROOT`; `storage/videos/` cũ vẫn được đọc fallback) gồm `video.mp4`, `post.txt`, `script.json`, `product.json`, `audio_N.mp3`, `prompts.txt`. `--rerender` dùng lại `script.json` + `product.json` + audio, nhận ảnh `canh_N.png`. Clip `canh_{i+1}.mp4`/`.mov` ưu tiên hơn ảnh của cảnh đó; clip hỏng → dùng ảnh, `[CLIP_SKIPPED]` + `segments[i].clip_warning` (DR-0016).
- **Cột `status`** (Sheet/CSV): trống = cần làm; `done`, `skip`, `needs_images`, `review` bị bỏ qua. Danh sách cột: `product_sources.SHEET_COLUMNS`.
- **Lưu ý**: `api/creator.py` liệt kê thư mục có `video.mp4` từ cả `VIDEO_ROOT` (`product/`, `sport/`, `travel/`) và `storage/videos/` cũ. Khi bật Drive, thư mục đã duyệt bị xoá nên không còn hiện trên `app.html` (dùng `--keep-local` nếu cần); trước khi xoá, máy ghi hồ sơ chữ vào `VIDEO_ROOT/_approved/<tên>/`, xem lại trên Studio với nhãn "Đã lưu trên Drive" (DR-0026). `_approved/` không bị `video_dirs()` quét nên `app.html` không đổi.
- **Prompt script** có ràng buộc chống bịa thông số, bịa trải nghiệm cá nhân. Ràng buộc riêng cho từng sản phẩm (vd sản phẩm sức khỏe) nằm ở cột `notes`.

### Studio (DR-0001, DR-0007, DR-0014)

- Trang `http://127.0.0.1:8000/studio`, tiếng Việt, cho người vận hành: **tạo video sản phẩm mới** (`+ Tạo video mới` từ link TikTok Shop hoặc dòng Google Sheet `>= 2`, xem trước thông tin, sửa giá có đọc số bằng chữ tiếng Việt, tải tối đa 10 ảnh sản phẩm đầu vào, nút "+ Thêm ô ảnh") và **duyệt / sửa video**. **Không** đụng `app.html` (đang xét duyệt).
- `api/studio.py` chỉ đọc/ghi JSON, ảnh, rồi chạy `demo.py --create-json` / `--render-only` / `--approve` bằng subprocess (C-0001-2). Một job một lúc; log ở `storage/studio-logs/`, ảnh chuẩn bị tạo mới ở `storage/studio-logs/staging/`.
- Giá & ảnh người dùng nhập/tải trên Studio luôn ưu tiên hơn dữ liệu tự đọc từ Sheet/TikTok (C-0007-1); chỉ nhận giá `0` (ẩn giá) hoặc `>= 1000` VND (C-0007-2); ảnh sản phẩm tải lên lưu thành `anh_sp_{1..10}.<ext>` trong thư mục video (C-0007-3).
- Sửa lời đọc: chỉ đọc lại câu có `line != audio_line`, bằng `script.json → tts_provider` của video. Lỗi thì không đổi audio nào (exit 3), Studio đưa lựa chọn `--revoice-all edge`. Không trộn 2 bộ giọng (C-0001-1).
- **Gợi ý kịch bản mở đầu (DR-0022)**: nút "Gợi ý 3 kịch bản mở đầu" (`POST /suggest-concepts`, 1-2 lượt Groq) → chọn thẻ + ảnh mở đầu (AI không nhìn ảnh) → `concept` đi cùng `POST /create` vào prompt kịch bản.
- **Hàng tôi đã mua (DR-0029, đợt 1a)**: màn tạo video sản phẩm nhận tối đa 10 ảnh/clip tự quay → `tu_quay_{n}.*` (không bao giờ đổi tên), nhãn + ghi chú, 3 ô xác nhận bắt buộc (C-0029-2). `product.json → own_media` (băm), `segments[i].own_media = n` ở cảnh `product` và `story`, không ở `cta` (DR-0035; story: ảnh nhân vật `canh_*` vẫn thắng); hình: clip `canh_*` → `own_media` → `image_slot` → `anh_sp_*`. Chỉ nhắc khi thiếu, không chặn. Clip không lên Drive. Tự kiểm: `scripts/selfcheck_own_media.py`, `selfcheck_own_media_api.py`. Đợt 1b (ô trải nghiệm thật): chưa làm. File iPhone tự đổi khi tải (DR-0034): HEIC → JPEG (`sips`), clip HDR hoặc > 15 MB → H.264 SDR giữ 20 giây đầu, trần 1 GB.
- API ghi bắt buộc header `X-Studio: 1`, không mở qua CORS (C-0001-3). Thư mục không có `product.json` → "Chỉ xem".
- **Khoá job + Dừng (DR-0027)**: mỗi job ghi `storage/studio-logs/job.pid` (pid, pgid, action, started_at) nên restart Studio không cho job chồng (C-0027-1). Nút "Dừng" trên banner job (không có khi Duyệt) → `POST /job/cancel`: SIGTERM nhóm, 10 s sau SIGKILL, không đụng file video (C-0027-2). Thư mục không `video.mp4`, không `stage`, không đổi > 20 phút → nhãn "Tạo lỗi", chỉ xem/xoá được (C-0027-3).
- **Hồ sơ đã duyệt (DR-0026)**: Duyệt có Drive → upload OK → `video_paths.archive_approved()` chép file chữ (danh sách trắng) + `approved.json` (`drive_link`, `approved_at`, `kind`) vào `VIDEO_ROOT/_approved/<tên>/`; chỉ xoá thư mục khi ghi xong, lỗi → `[ARCHIVE_FAILED]`, giữ thư mục (C-0026-1). Studio: nhãn `archived` "Đã lưu trên Drive" trong tab "Đã duyệt", chỉ xem (mọi route khác 404, C-0026-3). Video duyệt trước 2026-12-12 không có hồ sơ.
- **Soạn bố cục (DR-0014)**: video tạo từ Studio (`--create-json`, `kind` = `product` | `topic`) chỉ gọi Groq rồi dừng ở `script.json → stage = script_review` (nhãn "Đang soạn bố cục", 0 TTS, chưa dựng; Sheet ghi `script_review`). Người sửa/thêm/xoá/đổi chỗ cảnh (`PUT /layout`), AI viết lại (`--rewrite`, theo `sid`), rồi "Dựng video theo bố cục này" (`--continue`). Video đã dựng quay lại bằng "Sửa bố cục". CLI (`--sheet`, `--csv`, `--product`, `--travel`, `--exercise`) chạy như cũ, không dừng.
- Bố cục: mỗi cảnh có `sid` (`^s[1-9]\d{0,3}$`, chỉ máy cấp) + `brief`; luật ở `layout_rules.py` (dùng chung Studio và `demo.py`). Sau mỗi lệnh thành công `basename(audio_path) == audio_{i}.mp3` và `canh_{i+1}.*` thuộc cảnh `i`; chỉ `demo.py` đổi tên file, theo nhật ký `_rename_plan.json` (bị ngắt thì `--continue` làm tiếp). Cảnh xoá → `_bo_*`, xoá khi `--approve`; Drive bỏ qua mọi file tên bắt đầu `_`.
- Khi có `stage`: `--render-only`/`--approve`/`--rerender`/`--capcut` exit **9**; API render/approve/capcut/PUT video/tải ảnh → 409. `--rewrite` hết 3 lần thử → exit **12** (kịch bản không đổi).
- **Review kịch bản (DR-0024)**: `SCRIPT_REVIEW_AGENT` trong `.env` (trống = tắt; `on` = `claude`, model mặc định `haiku`; `agy` chưa kiểm A-2). Job `create`/`rewrite` (và tạo du lịch) thoát 0 → `demo.py --review` chạy nền **ngoài** slot job, agent không công cụ, env/cwd cô lập, không MCP, quá `SCRIPT_REVIEW_TIMEOUT_S` (300) → `killpg`. Chỉ gắn cờ trên cảnh, không sửa `script.json`, không chặn dựng/duyệt (C-0024-1). Nút "Review lại" (`POST /videos/{f}/review`); lệnh `/script-review`. 0 lượt Gemini/Groq; quota `claude -p`/`agy`: chưa rõ. Tạo ảnh bằng agent (GĐ 2): bỏ.
- Video chủ đề (`product.json → kind: "topic"`, ô "Bài tập, mẹo, kiến thức"): sườn 2–12 dòng = 2–12 cảnh, cảnh cuối `outro`, không giỏ hàng/giá, không xuất CapCut, giọng mặc định edge. Du lịch từ Studio: `+ Tạo video mới` → "Du lịch Việt Nam" (`POST /create-travel`), không qua bước soạn bố cục.
- **Bố cục giao diện (DR-0030)**: 3 cột (danh sách · video · chi tiết), chi tiết chia tab theo loại video (Cảnh / Chữ đăng kèm / Nguồn & hình / Người dẫn), khung "Việc cần làm trước khi duyệt" gom mọi lý do Duyệt bị tắt (bấm mục → nhảy tới tab/khối), lọc danh sách theo loại. `GET /videos` có thêm trường `kind` (chỉ đọc; product|topic|travel|khác). Không đổi route, `app.html`. CSS trong `studio.html` phải hợp hook SL-028/029: không `box-shadow`, không `font-size` px (dùng `--fs-tiny`/`--fs-title`/`--fs-input`), không `gap: 0;`.
- **iPhone qua Tailscale (DR-0031)**: uvicorn vẫn chỉ `127.0.0.1`; `tailscale serve --bg 8000` (không Funnel). `HostGate` (ASGI ngoài cùng, `creator_main.py`) chỉ nhận Host local hoặc `STUDIO_REMOTE_HOST` kèm `Tailscale-User-Login` ∈ `STUDIO_REMOTE_USERS`; từ xa chỉ `/studio`, `/api/studio/*`, manifest + icon (còn lại 404), kiểm `Sec-Fetch-Site`/`Origin`. `STUDIO_AWAKE_IDLE_MIN` (90) giữ Mac thức bằng `caffeinate`. Tạo người dẫn nói (Hedra) chỉ làm trên Mac (403 từ xa, ẩn nút). Biến trống = như cũ (Host lạ vẫn 403). Hướng dẫn: mục 3b của `huong-dan-van-hanh-hang-ngay.md`.
- Chi tiết: `docs/specs/architecture/capabilities/video-render.md` § Studio, `DR-0014`.

### Người dẫn AI (`presenter.py`, `presenter_lipsync.py`, capability `presenter-overlay`, DR-0025)

- Nhân vật ở `content/presenters/<id>.json` (commit); ảnh, cache clip `_cache/`, sổ chi `_spend.json` ở `PRESENTER_DIR` (mặc định `VIDEO_ROOT/_nguoi_dan/`, không commit). Thêm nhân vật: skill `/nguoi-dan`.
- Bật theo video: `script.json → presenter {id, image, layout: xen_ke|goc, position, on}`, chỉ qua Studio (ô "Người dẫn AI": sản phẩm, chủ đề, du lịch). Bài tập: Studio "Chỉ xem", chỉ sửa tay JSON. `PRESENTER_AUTO` chưa nối. Giới tính nhân vật phải khớp giọng, lệch → `[PRESENTER_SKIPPED] voice_mismatch`.
- `xen_ke`: mặt toàn màn hình (clip lip-sync) ở hook + đầu chương rải đều, chia đôi cảnh 2 (bài tập chỉ hook), trần min(12 s, 30 %). Thiếu clip hook → ô tròn ảnh tĩnh `goc` ($0). Tắt người dẫn → lệnh FFmpeg giống hệt trước DR.
- **Tốn tiền duy nhất ở** `demo.py --presenter-lipsync` (Studio "Tạo người dẫn nói (≈ $x)" + hộp xác nhận, gửi `--max-usd`). Dựng, duyệt, Sheet, launchd không gọi Hedra (C-0025-7). Sổ chi `flock`, job `submitting`/`pending` không tạo lại, trần `PRESENTER_BUDGET_USD`. Mã thoát: **13** câu sửa chưa đọc lại · **14** đã trả tiền nhưng dựng lại lỗi (bấm Dựng lại) · **15** giá vượt số đã xác nhận > 20 % · 4 thư mục không hỗ trợ.
- Có người dẫn: câu ngôi thứ nhất kể trải nghiệm/khuyên mua → `presenter_claims`, Duyệt 409 / `--approve` exit 4 (C-0025-1); Duyệt trên Studio phải tick "Đã bật nhãn Nội dung do AI tạo khi đăng" (C-0025-11).
- Cloud không gọi được `api.hedra.com`: test bằng `PRESENTER_LIPSYNC=fake` (provider giả trong tiến trình). Dev-0 (header auth, model 9:16, giá, thời gian chờ) **chưa chạy**: biến `HEDRA_*` trong `.env.example` là mặc định chờ kiểm.
- Chi tiết: `docs/specs/architecture/capabilities/presenter-overlay.md`, `DR-0025`.

### Du lịch (`travel.py`, capability `travel-content`)

- Video trả lời 1 câu hỏi của du khách về Việt Nam (EN + phụ đề VI), mọi câu có nguồn trích dẫn. Thư mục output có `topic.json`, `facts.json`, `credits.txt` (không có `product.json`). Hồ sơ điểm đến / đối tượng / trụ cột ở `content/travel/` (thêm nước = thêm JSON, không sửa code); câu hỏi đầu vào: `content/travel/seed-questions.csv` → tab `Travel`.
- Mã thoát: 3 đọc lại giọng lỗi · 4 chưa sẵn sàng · **5** số không khớp nguồn (`fact_check`) · **6** dữ kiện dễ đổi quá 30 ngày (`facts_stale`, chạy `--refresh-facts`) · **7** tải Drive lỗi (`drive_failed`, không `done`, thư mục còn).
- Studio hiện thư mục travel (nguồn, ảnh/bản quyền, checklist); chỉ edge-tts (không tốn Gemini); không tải `clip_*` / `img_*` lên Drive.
- **Hình (DR-0015)**: mỗi cảnh có `subject`; stock chỉ nhận khi khớp `subject` (truy vấn không bao giờ chỉ là tên nước), câu so sánh (`compare`) dùng ảnh AI trước. Thiếu hình → thẻ "Thiếu hình", `prompts.txt`, Sheet `needs_images`; người vận hành tạo ảnh trong Gemini app ($0) và tải lên Studio (`canh_{i+1}.*`, tối đa 4 ảnh AI/video, nhãn "AI-generated image"). Luật được dùng AI chỉ xét `subject` (`ai_ok`, tính lại trong `travel.py`). Hồ sơ `vn.json → media_keywords` (`local_subjects`, `region_words`, `foreign_places`, `homographs`…).
- **Xác nhận hình (DR-0015 § 4.9)**: `--approve` exit 4 khi còn cảnh chưa có `segments[i].visual_ok` khớp `sha256` file hiện tại (outro theo hook), hoặc thư mục travel cũ không có `subject`. Studio: "Dùng hình này" / "Hình sai, đổi hình khác" (`POST /videos/{f}/visual`; `reject` ghi `rejected_media` rồi chạy `--render-only`, mục đã loại không bao giờ chọn lại), nhãn "Cần xem hình". Không có đường xác nhận bằng CLI (`--skip-approval` cũng bị chặn).
- **Ảnh từng cảnh (DR-0019)**: mỗi cảnh (trừ `outro`/`teaser`) có "Thêm ảnh cho cảnh này" → "Ảnh tôi tự chụp" (`tu_chup_{i+1}.*`, mọi cảnh kể cả visa/hộ chiếu, không nhãn AI, không tính vào 4 ảnh AI, `credits.txt` + mục "GHI CÔNG ẢNH" trong `post.txt`) hoặc "Ảnh AI" (`canh_{i+1}.*`, chỉ cảnh `ai_ok`). Ảnh tự chụp: bắt buộc `rights=1&private_info=0`, Studio xoay EXIF, bỏ EXIF/GPS, thu nhỏ cạnh dài 2160 px, ghi `_tmp_` + `os.replace`, băm vào `segments[i].own_photo`; `travel.py` chỉ dùng khi băm khớp (`build_media` và `render()`). Mỗi cảnh một ảnh tải lên; ảnh tải lên không vào `seg["stock"]`/`rejected_media` (`OPERATOR_PROVIDERS`). Thư mục travel cũ chưa có `subject` không nhận ảnh tự chụp.
- **Câu chuyện + series (DR-0015 GĐ 2)**: `format: "story"` (hook → bridge → answer nhịp a/b → teaser → outro), bridge/teaser không mang dữ kiện; series ở `content/travel/series/<mã>.json`, chọn bằng cột tuỳ chọn `series` của tab Travel. Dissolve hoãn sang DR-0016.
- **Thẻ chữ (DR-0017)**: cảnh thiếu hình mà `ai_ok = false` (visa, hộ chiếu…) → `_the_{i+1}.png`; `answer` tối đa 2 thẻ/video, chữ `card_text` kiểm số với quote (sai → dùng lời đọc), hook có thẻ câu hỏi. Vẫn phải bấm "Dùng thẻ chữ này" (cổng `visual_ok`).
- **Soát lời (DR-0018)**: 1 lượt Groq (sau viết kịch bản, và khi dựng có chữ đổi) so cảnh `answer` + caption với quote → `claim_check` / `caption_check` `{hash, status ok|flag|unchecked|kept, problems}`. Chỉ gắn cờ, không sửa, không chặn tạo; còn `flag` → Duyệt 409 / `--approve` exit 4. Gỡ: sửa lời (caption phải dựng lại) hoặc "Đúng rồi, giữ nguyên". Groq lỗi = `unchecked`, không chặn.
- Chi tiết: `docs/specs/architecture/capabilities/travel-content.md`, `DR-0002`, `DR-0008`, `DR-0015`, `DR-0017` (GĐ 3 chọn hình trong Soạn bố cục: chưa làm).

### CapCut (`capcut_export.py`, `tools/capcut-mcp/`, capability `capcut-edit`, DR-0013)

- Xuất video **sản phẩm** (có `product.json`) sang dự án nháp CapCut, giữ giọng đọc đã có; không gọi Groq/Gemini (C-0013-1). Tự chạy sau khi dựng nếu `CAPCUT_AUTO_EXPORT=1` và đã `pip install -e tools/capcut-mcp`; lỗi chỉ cảnh báo. Studio có nút "Xuất sang CapCut".
- `tools/capcut-mcp` là MCP server cho Claude Desktop (hiệu ứng chọn theo danh mục, edge-tts theo cảnh, công cụ `affiliate_*` đọc `TT_AFFILIATE_DIR`). Khung dự án CapCut 9.8 (`skeleton_v9`) **không commit** (repo công khai), để ở `~/.capcut-mcp/skeleton_v9`.
- Chi tiết: `docs/specs/architecture/capabilities/capcut-edit.md`.
- Chỉ còn một MCP server CapCut là `tools/capcut-mcp`. Bản `tools/capcut_mcp/` (PR #35) đã gộp và xoá ngày 2026-11-28, xem `TODO.md`. Server đăng ký trong Claude phải cài editable từ chính thư mục này (`bash tools/capcut-mcp/install_mac.sh`), không từ bản sao ngoài repo.

### TikTok

- App chỉ xin `user.info.basic` + `video.upload`: video vào **inbox nháp** của creator, **không** dùng Direct Post (`video.publish`).
- Content Posting API không gắn được sản phẩm TikTok Shop → gắn giỏ hàng luôn làm tay trong app.
- `app.html` (GitHub Pages) gọi `http://localhost:8000/api/creator`. CORS theo `CREATOR_WEB_ORIGIN`, middleware `PrivateNetworkAccess` cho Chrome. Token chỉ lưu trong bộ nhớ service.
- Các file `tiktok*.txt` ở root là file xác minh domain/URL prefix của TikTok, không xoá.

### Tự đăng qua Buffer (`buffer_publish.py`, DR-0037)

- App TikTok riêng bị từ chối (12/2026). Video **không bán hàng** (du lịch, chủ đề, bài tập, thơ) vào lịch đăng của Buffer: `demo.py --buffer DIR`, nút trên Studio (`POST /videos/{f}/buffer`), hoặc tự động khi duyệt nếu `BUFFER_AUTO_POST=1`. Video sản phẩm không bao giờ gửi (C-0037-1).
- `_buffer.json` = trạng thái; `submitting` = không rõ kết quả, không gửi lại nếu chưa có `--buffer-force` (C-0037-3). Gửi lỗi → `[BUFFER_FAILED]`, giữ thư mục; `--buffer` lỗi exit **16**.
- Test luôn đặt `BUFFER_API_KEY=` rỗng. Kiểm kết nối: `python buffer_publish.py --check`. Tự kiểm: `scripts/selfcheck_buffer.py`.

### Credentials ở root (gitignored)

- `google-credentials.json`: service account đọc/ghi Google Sheet (cần quyền Editor trên sheet).
- `google-oauth-client.json` + `google-drive-token.json`: OAuth tài khoản Google của người vận hành, để upload Drive (service account không có dung lượng Drive). Cách tạo: đầu file `drive_upload.py`.

---

## Git & hooks

Hook trong `agent/settings.json` chặn các thao tác sau:

- Push thẳng lên `main` → phải qua PR.
- `git checkout` / `git switch` ở repo root → dùng worktree: `git worktree add .worktrees/<tên> -b <branch> origin/main`.
- Bộ 17 skill SSoT tiếng Nhật trong `agent/skills/` đã được xoá (và tắt bắt lệnh trong `workflow_prompt_guard.py`) để không kích hoạt `workflow_step.py init` gây kẹt ở bước commit. Với dự án này, dùng các lệnh trong `agent/commands/` (`/feature`, `/bug`, `/merge-pr`, `/video-review`… xem dưới).
- `CLAUDE.md` ở repo root chỉ được chứa bảng PJ固有パス設定 (GL-006, `claude_md_guard.py`). Hướng dẫn cho dự án đặt ở file này.

### Làm song song & merge (observer)

Nhiều cửa sổ Claude (VS Code, terminal) hoặc nhiều người có thể làm cùng lúc, mỗi bên một worktree. `scripts/branch_observer.py` theo dõi mọi worktree, nhánh và PR:

- **Hook tự chạy** (`agent/settings.local.json`): đầu phiên báo nếu có nhánh đụng cùng file, `main` ở máy có commit chưa lên GitHub, hoặc còn nhánh đã merge chưa xoá. Trước mỗi lần Write/Edit, cảnh báo (không chặn) nếu file đó cũng đang bị sửa ở worktree hoặc nhánh khác. Mỗi file chỉ cảnh báo một lần mỗi phiên. Gặp cảnh báo này thì báo người dùng.
- `report --fetch`: nhánh nào đụng file nào, có xung đột thật không (`git merge-tree`), thứ tự merge gợi ý.
- `prune [--yes]`: xoá worktree + nhánh local + nhánh GitHub đã merge (nhận ra cả squash merge qua PR), kéo `main` ở máy lên nếu chỉ bị chậm.
- Merge PR bằng **`/merge-pr`** (quan sát → chọn thứ tự → merge → tự dọn nhánh). Không merge nhánh vào `main` ở máy: đó là nguyên nhân lệch nhánh ngày 2026-11-12.

Hook và lệnh này nằm ngoài `skills/`, `scripts/`, `hooks/`, `settings.json` của `agent/` vì sync ghi đè các chỗ đó.

`agent/scripts/sync.sh` (chạy từ SSoT bên ngoài) ghi đè `.claude/CLAUDE.md` và chạy `rsync --delete` trên `skills/`, `references/`. Nếu chạy `/sync`, kiểm tra lại nội dung file này. **Không đặt skill riêng của dự án trong `agent/skills/`** vì sẽ bị xoá. Agent và lệnh riêng của dự án nằm ở `agent/agents/` và `agent/commands/` (sync không đụng tới).

---

## Đội vai trò (agents) & workflow

Subagent trong `agent/agents/` (gọi bằng Agent tool, `subagent_type` = tên):

| Agent | Vai trò | Sửa được gì |
|-------|---------|-------------|
| `ba` | Phân tích yêu cầu, chi phí, viết DR (bảng quyết định, DoD), cập nhật tài liệu SSoT sau khi xong. Skill: `dr-draft` | DR, docs, `TODO.md` |
| `dev` | **Dev full stack**: pipeline `demo.py` + FFmpeg/Pillow, backend FastAPI, Studio HTML/JS, script, Docker. Code theo DR đã duyệt, sửa lỗi do reviewer/tester/techlead báo hoặc từ GitHub issue. Làm trong worktree. Skill: `dev-selfcheck`, `sandbox-render`, `audio-check`, `voice-rules` | Code |
| `reviewer` | Soát diff so với DR: lỗi, bảo mật service local, hồi quy, ràng buộc `C-XXXX`. Skill: `voice-rules` | Chỉ đọc |
| `techlead` | Review và đề xuất tối ưu: hạ tầng, backend, bộ nhớ/hiệu năng, bảo mật, kiến trúc. Review DR/diff hoặc audit một vùng code; phân loại Bug / Tối ưu / Nợ kỹ thuật. Skill: `tech-audit`, `voice-rules` | Chỉ đọc |
| `tester` | Test theo bảng quyết định trên **bản sao** video, edge-tts, không Gemini/Drive/Sheet/TikTok thật. Skill: `sandbox-render`, `audio-check`, `voice-rules` | Chỉ thư mục tạm |
| `marketing` | (1) Review video trước khi đăng: hook 3s, không bịa, ràng buộc ngành hàng, CTA, vùng an toàn, caption → `marketing-review.md` + đề xuất sửa cho Studio. (2) Review độ dễ dùng giao diện/tài liệu cho người vận hành. (3) Review video du lịch Việt Nam tiếng Anh: dữ kiện có nguồn, bản quyền clip, tiếng Anh, phụ đề Việt (skill `travel-review`). (4) Phân tích hiệu quả bài đăng, tiếp cận người xem (skill `post-analytics`). Chế độ (1) dùng thêm skill `audio-check` (đo tiếng nổ, chép lời bằng Groq Whisper qua `scripts/transcript_check.py`) | `marketing-review.md`, `storage/analytics/` |

Model của từng agent khai báo ở trường `model:` / `effort:` trong frontmatter: `ba`, `techlead`, `reviewer` (phân tích, đề xuất, review) dùng `opus` + `effort: medium`; `dev`, `tester`, `marketing` (làm theo DR/checklist) dùng `sonnet` để tiết kiệm token. Alias `opus`/`sonnet` tự trỏ tới bản mới nhất. Đổi model = sửa frontmatter, không cần sửa lệnh.

Quy trình chung (`/feature`, `/bug`): **1 issue GitHub = 1 nhánh = 1 PR** (`Fixes #N`). Nhánh `feat/issue-N-<slug>`, `fix/issue-N-<slug>`, `chore/<slug>`. Issue tạo trước (mẫu `.github/ISSUE_TEMPLATE/feature.md` hoặc `bug.md`). Nhánh tạo bằng `gh issue develop <N> --name <nhánh> --base main` để gắn vào mục **Development** của issue; PR gắn qua `Fixes #N`. Chỉ `/feature` và `/bug` tạo worktree; làm video không bao giờ tạo worktree. Hook vẫn chặn `git checkout`/`switch` ở repo gốc, merge bằng `/merge-pr`.

Người điều phối chọn **cấp** ở Phase 0, báo người dùng một dòng (người dùng đổi được) để không gọi thừa agent:

| Cấp | Khi nào | Vai trò | DR / cổng duyệt | Vòng sửa tối đa |
|-----|---------|---------|-----------------|-----------------|
| S | ≈ ≤3 file, không hành vi mới, không bảo mật | dev + tester | Không DR; nêu kế hoạch 2 dòng rồi làm | 1 |
| M | Hành vi mới trong một mảng | ba (DR ngắn) + dev + reviewer + tester; marketing chỉ khi có UI/video; techlead chỉ khi backend/hạ tầng/bảo mật | DR ngắn, dừng chờ duyệt | 1 |
| L | Nhiều mảng, bảo mật, kiến trúc, nhiều nhánh mở | Toàn bộ quy trình bên dưới | DR đầy đủ, dừng chờ duyệt | 2 |

Tiết kiệm token: một vòng Dev gom hết góp ý; chỉ chạy lại agent đã báo lỗi; dùng lại worktree/nhánh của issue; không gọi agent cho câu hỏi đọc file là trả lời được; giữa các agent chỉ chuyển đường dẫn (DR, spec), không dán tóm tắt dài; agent nền ghi kết quả ra file và trả tóm tắt ngắn.

Lệnh trong `agent/commands/`:

- `/feature <yêu cầu>` (cấp L đầy đủ; S/M cắt bớt vai trò theo bảng trên): issue → worktree + nhánh → **ba** viết DR (thêm **marketing** nếu người dùng/người xem thấy kết quả) → **dừng chờ người dùng duyệt** → **dev** → **reviewer + tester + marketing** song song, thêm **techlead** khi chạm backend/hạ tầng/bảo mật/hiệu năng/kiến trúc (tối đa 2 vòng sửa; bug không sửa trong vòng → issue qua `/bug`) → **ba** cập nhật tài liệu → báo cáo, hỏi trước khi commit/PR.
- `/bug <mô tả> | #<số>`: ghi bug thành **GitHub issue** (mẫu `.github/ISSUE_TEMPLATE/bug.md`, nhãn `bug` + `role:dev` + `role:tester` + `role:ba`, assignee là người dùng) → hỏi người dùng → **dev** sửa trong worktree `fix/issue-<số>-…` → **tester** (+ **reviewer**, **techlead** theo cấp) → **ba** ghi `TODO.md` → comment kết quả vào issue → hỏi trước khi commit/PR (`Fixes #<số>`). Bug tìm thấy trong `/feature` mà không sửa trong vòng đó cũng đi đường này.
- `/video-review [thư mục…]`: **marketing** review từng video (bỏ trống = mọi video Chờ duyệt) → bảng tổng hợp → người dùng chọn đề xuất → áp dụng qua API Studio (`PUT` + `render`), **không** tự duyệt.
- `/tech-audit <vùng>`: **techlead** audit hạ tầng, backend, bộ nhớ, bảo mật, kiến trúc → Bug thì ghi issue qua `/bug`, Nợ kỹ thuật thì **ba** ghi `TODO.md`.
- `/travel-review [thư mục…] | studio`: **marketing** review video du lịch (T1–T12) hoặc chức năng travel trên Studio.
- `/post-analytics [file số liệu]`: **marketing** phân tích số liệu TikTok Studio (người vận hành nhập, API không đọc được) → `storage/analytics/` → **ba** ghi điều rút ra vào `TODO.md`.
- `/clip-mau <file .mp4 | link TikTok> [--for product|topic|travel]`: học **cấu trúc** một clip mẫu (không dùng lại hình/nhạc/lời): `scripts/reference_clip.py` đo chỗ cắt, khung hình hook, độ lớn âm, chép lời (1 lượt Groq) → `storage/reference-clips/<tên>/` (gitignored) → hồ sơ edit → bố cục Studio, so với `video_motion.py`, spec CapCut. Link cần `yt-dlp` trên máy nhà.
- `/dev-selfcheck`: sổ tay tự kiểm theo lớp của **dev** (agent tự dùng).
- `/sandbox-render <storage/videos/<thư mục>> [--revoice-all-edge] [--keep]`: dựng lại một video trên **bản sao** trong thư mục tạm (`scripts/sandbox_render.py`): không gọi Gemini, không duyệt, không Drive/Sheet, không ghi giáo trình bài tập; in JSON có `original_unchanged`. Dùng chung cho dev, tester, và người điều phối khi chuẩn bị bản sao cho marketing.
- `/audio-check <storage/videos/<thư mục>> [--scenes 1,2]`: khung hình + đo tiếng nổ ở chỗ nối (`scripts/audio_seams.py`, $0) + chép lời bằng Groq Whisper (`scripts/transcript_check.py`, 1 lượt Groq/cảnh) → `storage/review-frames/<thư mục>/`. Chỉ là tín hiệu: câu bị gắn cờ → "Cần người kiểm" (C-0004-3).
- Skill của agent khai báo ở trường `skills:` trong frontmatter, trỏ tới lệnh trong `agent/commands/` (không đặt ở `agent/skills/` vì `/sync` xoá). Ngoài các lệnh trên còn 2 skill chỉ để agent nạp: `voice-rules` (quy tắc giọng đọc, chỗ có thể gọi Gemini) và `dr-draft` (giữ số DR khi nhiều phiên song song, khung DR). Mỗi skill có dòng `Mã nạp: <tên>/<phiên bản>` ngay sau frontmatter để kiểm nạp sẵn; không đặt `disable-model-invocation: true`; agent luôn có câu "đọc `.claude/commands/<tên>.md` nếu chưa có trong ngữ cảnh" (C-0004-1). Các skill SSoT (`review`, `survey`, `fix`…) không gán cho agent vì cần `workflow_step.py` đang hỏng.
- Skill cộng đồng (chép nguyên văn, có ghi nguồn + giấy phép ở đầu file): `/humanizer` (bớt giọng văn AI), `/caveman` (trả lời cực ngắn, tiết kiệm token), `/grill-me` → `grilling` (hỏi dồn để làm rõ kế hoạch). Skill tạo skill: dùng `skill-creator` có sẵn của Anthropic, không chép vào repo.
- Khung hình cho review: `.venv/bin/python scripts/review_frames.py storage/videos/<thư mục>` → `storage/review-frames/<thư mục>/` (gitignored).

---

## Cách làm việc với Capabilities

### Chạy một task

```
/task capability:<tên> <mô tả việc cần làm>
```

Ví dụ:
- `/task capability:script-gen Tạo script video cho sản phẩm "Máy lọc không khí Xiaomi"`
- `/task capability:video-render Rerender storage/videos/<thư mục>`
- `/task capability:social-publish Gửi video <thư mục> vào inbox TikTok`

### Quy trình mỗi task

1. **Đọc spec L3** của capability: `docs/specs/architecture/capabilities/<tên>.md`
2. **Xác nhận inputs** (product data, thư mục output, v.v.)
3. **Thực thi** theo workflow trong spec
4. **Cập nhật status** trong Sheet / `products.csv` (cột `status`)
5. **Cập nhật `TODO.md`** khi xong việc hoặc có quyết định mới

---

## Môi trường thực thi

| Môi trường | Hiện tại | Ghi chú |
|------------|----------|---------|
| **Local Dev / chạy thật** | `.venv` trên máy desktop nhà | `demo.py` + service `creator_main` |
| **CI/CD** | Không có (MVP) | Chưa cần trong phase đầu |
| **Docker Compose + N8N** | Hoãn đến sau M1–M3 | `docker/docker-compose.yml`, N8N ở `http://localhost:5678`, workflow trong `n8n/workflows/` |

---

## AI Tools & Cost Strategy

### LLM (Script generation)

| Ưu tiên | Tool | Chi phí | Dùng cho |
|---------|------|---------|---------|
| 1 | **Groq API** (`GROQ_MODEL`, mặc định `qwen/qwen3.8-27b`) | Free | Script + trích thông tin sản phẩm trong `demo.py`. Không dùng `openai/gpt-oss-120b` (sai chính tả tiếng Việt) |
| 2 | **Claude API** (Haiku 3.5) | ~$0.80/1M | Quality-sensitive tasks (chưa dùng trong code) |
| 3 | **Claude.ai Pro** | $20/tháng | Complex reasoning, review thủ công |

> **Quan trọng**: Claude.ai Pro ($20/month) là **web interface**, KHÔNG phải API.
> Không thể gọi từ code/N8N. Dùng để review output chất lượng cao thủ công.

### TTS (Voiceover)

| Ưu tiên | Tool | Chi phí | Ghi chú |
|---------|------|---------|---------|
| 1 | **Gemini TTS** (`GEMINI_TTS_MODEL`, mặc định `gemini-3.8-flash-tts`) | Free tier 10 lượt/ngày (4 lượt/video) | Mặc định khi có `GEMINI_API_KEY` (`TTS_PROVIDER=gemini`) |
| 2 | **edge-tts** (Microsoft) | Free | Fallback; nhiều nhân vật bằng chỉnh pitch/tốc độ (`VOICES` trong `demo.py`) |
| 3 | **OpenAI TTS** / **ElevenLabs** | Trả phí | Chưa dùng |

### Lip-sync người dẫn AI (DR-0025)

| Tool | Chi phí | Ghi chú |
|------|---------|---------|
| **Hedra API** (`PRESENTER_LIPSYNC=hedra`) | Trả trước USD; ≈ 5 ¢/s ở 720p theo giá bên thứ ba (chưa kiểm, chờ Dev-0), ≤ 12 s/video | Chỉ khi người bấm "Tạo người dẫn nói"; trần `PRESENTER_BUDGET_USD` (tạm $10/tháng). Mặc định `none` = chỉ ô góc $0. 0 lượt Gemini/Groq |

Giọng narrator tự chọn theo danh mục/tên sản phẩm (`choose_persona`): điện tử, máy móc, ô tô, thể thao → nam Hà Nội; còn lại → nữ Sài Gòn. Ép một giọng: `GEMINI_TTS_PERSONA=nu_nam | nam_bac`.

### Ảnh nhân vật (style `story`)

- `IMAGE_PROVIDER=manual` (mặc định): người dùng tạo ảnh trong Gemini app theo `prompts.txt` → tải lên từng cảnh trên Studio → Dựng lại (hoặc lưu `canh_N.png` → `--rerender`).
- `IMAGE_PROVIDER=gemini` (`gemini-2.5-flash-image`) cần bật billing (free tier quota ảnh = 0). Pollinations không dùng được (xem `TODO.md` §5).

### Video AI (optional, Phase 3+)
- **Kling AI**: ~$10-50/tháng cho AI video clips
- Chỉ dùng khi kênh đã ổn định và cần nâng quality

---

## Context Lock

Mỗi chat session làm việc với **một capability** tại một thời điểm.
Nếu cần làm nhiều capability → mở chat mới cho mỗi capability.

---

## Cấu trúc tài liệu (CDD)

```
docs/                          ← Tài liệu thiết kế (CDD L1~L4)
├── manual/                    ← Framework guides (generic, reusable)
│   ├── design-process-guide.md    ← L1~L5 設計プロセス (SSoT)
│   ├── development-guide.md       ← GitHub + coding norms
│   ├── artifact-placement-guide.md ← File placement rules
│   ├── pj-process-guide.md        ← PJ management
│   ├── mock-prototype-guide.md    ← UI prototype guide
│   ├── driver-pattern.md          ← Driver pattern
│   └── templates/                 ← Doc templates
├── specs/                     ← Project-specific design artifacts
│   ├── strategy/              ← L1: Strategy + CRC
│   ├── requirements/          ← L2: Capabilities + BPM
│   ├── architecture/          ← L3: Cap detail + cross-cutting
│   │   └── capabilities/          ← script-gen, video-render, social-publish,
│   │                                ecommerce-sync (Shopee tạm dừng), analytics, n8n-orchestration
│   └── implementation/        ← L4: Implementation specs
├── decision-records/          ← DR (immutable after accept)
└── operations/                ← Hướng dẫn vận hành, quay demo app review

agent/                         ← AI Agent tooling (NOT design specs): references, hooks, skills, scripts
backend/  dashboard/  docker/  n8n/   ← L5 (đang hoãn, trừ phần creator)
```

---

## Tham chiếu nhanh

| Cần gì | Đọc ở đâu |
|--------|-----------|
| Tiến độ, quyết định đang mở | `TODO.md` |
| Vận hành hằng ngày (cho người không code) | `docs/operations/huong-dan-van-hanh-hang-ngay.md` |
| Quy trình app review TikTok | `docs/operations/tiktok-demo-recording.md` |
| Biến môi trường | `.env.example` |
| Capability cụ thể | `docs/specs/architecture/capabilities/<tên>.md` |
| Design process (CDD) | `docs/manual/design-process-guide.md` |
| Rules tổng quát | `agent/references/rules/learned-rules.yaml` |
| Company values / AI personas | `agent/references/config/teams.yaml` → `company.principles` / `personas` |
| Style guide | `agent/references/guides/document-style-guide.md` |
| Export guide | `agent/references/guides/export-standard.md` |
| Feasibility & Cost | `FEASIBILITY.md` |
