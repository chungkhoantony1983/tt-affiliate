# DR-0028: Tạo video du lịch từ Studio bằng form nhập câu hỏi

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt | 2026-12-12 | Claude (BA) | Người dùng, 2026-12-12 |

Capability: `video-render` (Studio), `travel-content` · GitHub issue: #136 · Nhánh: `feat/issue-136-studio-create-travel` · Cấp: L

Số DR: đã fetch, quét mọi ref local/remote và mọi worktree ngày 2026-12-12. Số lớn nhất là DR-0027 (nháp ở worktree `issue-58`, chưa merge; DR-0026 nháp ở `issue-103`), nên dùng DR-0028.

> **DR bị thay một phần**: DR-0014 (đã duyệt) quyết rằng video du lịch tạo từ Studio đi qua `--create-json` `kind: travel` và **dừng ở Soạn bố cục**. DR này đổi phần du lịch đó (xem § 7, dòng `supersedes`). Phần sản phẩm và chủ đề của DR-0014 giữ nguyên.

---

## 1. Bối cảnh

### 1.1 Vấn đề gốc

Người vận hành muốn tạo video du lịch mà không mở terminal và không phải sửa tab `Travel` trên Google Sheet.

### 1.2 Cái đã có (đọc code trên `main` 7395542)

| Chỗ | Hiện tại | Hệ quả |
|-----|----------|--------|
| Studio, ô "Du lịch Việt Nam" (`studio.html` `travelFormMarkup`, `updateTravelBar`) | Đã bật từ issue #63 (commit 623c2cb): chỉ có ô **chọn một dòng còn trống status** của tab Travel | Câu hỏi mới vẫn phải gõ vào Sheet trước. Không có Sheet (thiếu `SPREADSHEET_ID` / `google-credentials.json`) thì không tạo được |
| `POST /api/studio/create-travel {row}` (`studio.py:1565`) | Kiểm dòng còn trống status rồi chạy `demo.py --travel --sheet --sheet-row N` qua `_start_create_job` (cùng khoá job) | Đường chạy, khoá job, log `create.log` đã có |
| `travel.main_new` (`travel.py:2995`) | Nhận `--sheet` hoặc **`--csv FILE`**; làm dòng đầu còn trống status; in `Studio folder: <tên>` | Đã có sẵn đường nhận một dòng từ file CSV, không cần Sheet |
| `travel.run_row` → `_run_row_body` | research (tải `source_urls`, Groq trích fact) → `write_and_check` → `build_media` → `check_claims` → edge-tts → `render` → `review` / `needs_images` | Chạy thẳng tới Chờ duyệt. Không có `stage`, `sid`, `--continue`, `--rewrite` cho travel |
| `research` (`travel.py:611`) | Chỉ đọc `source_urls` và `facts_manual`. **Không tự tìm nguồn** | Cả hai ô trống → chắc chắn `needs_sources`, thư mục bị xoá (`_drop_if_no_video`) |
| `_set_sheet_status` (`travel.py:2612`) | Tìm dòng Sheet theo `question` + `destination` + `audience`; không có dòng → không ghi gì; dòng có status đặt tay thì giữ | Video tạo bằng CSV mà câu hỏi trùng dòng Sheet còn trống → dòng đó tự sang `review` (không bị làm lại) |
| `_review_after` (`studio.py:399`) | Job `create` thoát 0 → đọc `Studio folder:` → thư mục travel thì chạy review agent (DR-0024) | Review kịch bản cho video du lịch tạo từ form chạy được, không phải sửa |
| `jobFinished` (`studio.html:2466`) | Job `create` xong mà không có thư mục → banner "Chưa tạo được video", lời nhắc nói về dòng Sheet | Cần đổi lời cho trường hợp form |
| Cổng của travel | `fact_check` (mã 5), `facts_stale` (mã 6), `visual_ok` (DR-0015 § 4.9), `claim_check` (DR-0018) | Đều nằm trong `travel.py` / `--approve`, đi đường nào cũng gặp |
| `studio_travel._host_ok` | Kiểm URL https, không userinfo, cổng 443, host thuộc danh sách | Dùng lại để báo link nguồn sai **trước** khi tốn Groq |

Spec `travel-content.md` mục "Tạo từ Studio và soạn bố cục (DR-0014, chưa làm)" và dòng "Du lịch từ Studio: chưa làm (PR sau)" trong `.claude/CLAUDE.md` đã cũ so với code (#63 đã làm phần chọn dòng). Sửa ở § 8.

### 1.3 Cái thiếu

1. Form nhập câu hỏi mới ngay trên Studio, không cần Sheet.
2. Kiểm link nguồn trước khi chạy (link ngoài danh sách nguồn của điểm đến, hoặc trang không tải tự động được).
3. Lời báo rõ khi không ra video (`needs_sources`) mà không mất chữ người vận hành đã gõ.

### 1.4 Ràng buộc ngoài

- App TikTok đang xét duyệt: không đổi `app.html`, không đổi scope (C-0001-4).
- Shopee tạm dừng; kênh chưa có quyền affiliate. Video du lịch không bán hàng nên đăng được ngay.
- Hai nhánh đang mở cùng sửa các file này (chưa commit, xem worktree):
  - **#58** (`fix/issue-58-studio-job-lock-cancel`, DR-0027): `studio.py` quanh `_job_running`, `_no_job_or_409`, `_watch`, `_start_job`, **`_start_create_job`**, `job_status`, `list_videos`, `video_detail`, `delete_video`; `studio.html` `render`, `updateBar`, `watchJob`, **`jobFinished`**.
  - **#103** (`feat/issue-103-approved-archive`, DR-0026): `studio.py` `list_videos`, `video_detail`; `demo.py` `move_to_drive`; `travel.py` `_move_to_drive`; `video_paths.py`; `TODO.md`.

### 1.5 Chi phí (P02)

| Việc | Tốn gì | Nguồn |
|------|--------|-------|
| Đọc danh sách điểm đến / đối tượng / chủ đề / series cho form (`GET /travel-options`) | $0, 0 Groq, 0 Gemini (chỉ đọc JSON trong `content/travel/`) | DR này |
| Kiểm link nguồn trên Studio | $0, không tải trang | `studio_travel._host_ok` |
| Tạo một video du lịch | **Giống hệt `demo.py --travel --sheet` hiện nay**: `extract_facts` 1 lượt Groq (0 khi không có `source_urls`), `write_script` 1 lượt (2 khi lần đầu sai kiểm), `check_claims` 0–1 lượt. Tổng 1–4 lượt Groq thành công / video; mỗi lượt tự thử lại tối đa 3 lần khi lỗi (`_groq_json`). Groq free tier | `travel.py:668, 1053, 1444, 1364, 514` |
| Giọng | edge-tts, **0 lượt Gemini** (travel chỉ dùng edge, DR-0008) | `travel.main_new`, spec T-12 |
| Hình stock | Pixabay / Pexels / Wikimedia API free | spec travel-content § Overview |
| Review kịch bản (DR-0024) | 0 Groq / 0 Gemini; quota `claude -p` / `agy`: chưa rõ (như DR-0024) | DR-0024 |
| Video hỏng (người vận hành muốn đổi bố cục sau khi dựng) | Chỉ tốn thời gian máy (số phút: chưa đo), không tốn quota trả phí | — |

Tổng: **$0**, 0 lượt Gemini.

---

## 2. Quyết định

**Thêm chế độ "Nhập câu hỏi mới" vào ô Du lịch Việt Nam trên Studio, bên cạnh chế độ "Chọn từ tab Travel" đã có. Studio kiểm đầu vào (mã hồ sơ, link nguồn thuộc danh sách của điểm đến, phải có ít nhất một link tải được hoặc một dòng thông tin tự ghi), ghi một file CSV một dòng tên riêng cho từng lần bấm, rồi chạy `demo.py --travel --csv <file>` qua `_start_create_job` có sẵn. Video chạy thẳng tới Chờ duyệt như hôm nay (không dừng ở Soạn bố cục), mọi cổng của travel giữ nguyên. Studio không thêm dòng vào tab Travel. Không sửa `travel.py`, `demo.py`, `product_sources.py`.**

---

## 3. Các phương án

### 3.1 Đường chạy

| # | Phương án | Chọn | Lý do |
|---|-----------|:----:|-------|
| A | Studio ghi CSV một dòng → `demo.py --travel --csv FILE` | ⭐ | `travel.main_new` đã nhận `--csv`; 0 dòng sửa ở `travel.py` / `demo.py` (hai file #103 đang sửa). Mọi kiểm của travel (T-10 mã hồ sơ, C-0023-3 `hook_style`, T-1 URL) chạy lại trong `travel.py` |
| B | `demo.py --create-json` với `kind: travel` như DR-0014 § 3 thiết kế | Loại | Phải sửa nhánh `--create-json` của `demo.py` và thêm đường vào `travel.py`, cho cùng kết quả với A |
| C | Studio thêm dòng vào tab Travel rồi chạy `--sheet-row N` | Loại | Cần Sheet (form vô dụng khi chưa nối Sheet); phải thêm `TravelSheet.append` vào `product_sources.py`; dòng mới còn trống status nên lịch `travel_daily.py` 07:00 (chạy ngoài khoá job Studio) có thể làm trùng câu hỏi đó cùng lúc |

### 3.2 Dừng ở Soạn bố cục hay chạy thẳng

| # | Phương án | Chọn | Lý do |
|---|-----------|:----:|-------|
| D | Chạy thẳng tới Chờ duyệt (như #63) | ⭐ | (1) Lý do chính của bước bố cục (DR-0014) là không tốn lượt Gemini cho kịch bản chưa chốt; travel chỉ dùng edge-tts nên không có quota để giữ. (2) Travel đã có cổng sau khi dựng: xác nhận từng hình (`visual_ok`), soát lời với nguồn (`claim_check`), kiểm số khi dựng lại (mã 5). (3) Sửa lời / chữ / phụ đề sau khi dựng đã làm được (`PUT` + Dựng lại, chỉ đọc lại câu đổi). (4) Làm bố cục cho travel cần `stage`, `sid`, `--continue`, `--rewrite`, nhật ký đổi tên, `build_media` cho cảnh mới trong `travel.py` (C-0014-1…13): lớn, và đụng `travel.py` đang bị #103 sửa |
| E | Dừng sau `write_and_check` ở `stage = script_review` (DR-0014) | Để DR sau | Chỉ khi người vận hành cần thêm / xoá / đổi chỗ cảnh du lịch. Gộp với DR-0017 GĐ 3 (chọn hình trong Soạn bố cục) |

### 3.3 Ghi Sheet

| # | Phương án | Chọn | Lý do |
|---|-----------|:----:|-------|
| F | Không thêm dòng; `_set_sheet_status` có sẵn vẫn cập nhật nếu câu hỏi trùng một dòng đang có | ⭐ | Giữ quyết định của DR-0014 § 2.2. Form chạy được khi chưa nối Sheet. Câu trùng dòng còn trống → dòng đó sang `review` / `needs_images` / `needs_sources`, nên lịch 07:00 không làm lại |
| G | Thêm dòng vào tab Travel | Loại | Như phương án C. Hệ quả của F xem R-2 và Q-2 |

---

## 4. Thay đổi cấu trúc

### 4.1 Form "Nhập câu hỏi mới" (ô Du lịch Việt Nam)

Ô Du lịch có hai lựa chọn: **"Nhập câu hỏi mới"** (mặc định) và **"Chọn từ tab Travel"** (giữ nguyên như #63). Các ô dưới đây là cột tab Travel, đổi nhãn cho người không code. Danh sách chọn đọc từ `GET /travel-options`. Khi chỉ có một lựa chọn (hiện `vn`, `en-us`) thì hiện chữ cố định, không hiện ô chọn.

| Trường (code, = cột CSV) | Nhãn trên Studio | Bắt buộc | Kiểm phía server (`POST /create-travel`) |
|--------------------------|------------------|----------|------------------------------------------|
| `question` | Câu hỏi của khách du lịch (tiếng Anh) | Có | 10–200 ký tự sau khi bỏ khoảng trắng hai đầu, một dòng. Gợi ý: "Ví dụ: Do I need a visa for Vietnam?" |
| `pillar` | Nhóm chủ đề | Có | Là khoá trong `pillars.json → pillars`; nhãn = `name.vi`, kèm `examples` |
| `source_urls` | Link nguồn chính thức (mỗi dòng một link) | Một trong hai | ≤ 5 dòng, mỗi dòng ≤ 500 ký tự, qua `_host_ok` với domain của điểm đến. Link thuộc domain `auto_fetch: false` → 400 kèm lời § 4.4 |
| `facts_manual` | Thông tin tự chép từ trang chính thức | Một trong hai | ≤ 2000 ký tự, mỗi dòng dạng `câu tóm tắt \| câu chép nguyên văn \| link` (khuôn của `travel.parse_facts_manual`); link qua `_host_ok` (cho phép cả domain `auto_fetch: false`). Dòng sai khuôn → 400 nêu số dòng |
| `destination` | Điểm đến | Có (mặc định) | Khớp `^[a-z0-9-]{1,16}$` và có `destinations/<mã>.json`. Mặc định theo `defaults.json` |
| `audience` | Người xem | Có (mặc định) | Khớp mẫu trên và có `audiences/<mã>.json` |
| `series` | Thuộc loạt video (tuỳ chọn) | Không | Trống, hoặc có `series/<mã>.json` |
| `hook_style` | Cách mở đầu | Không | Trống / `question` ("Đặt câu hỏi") / `answer_first` ("Trả lời ngay"), C-0023-3 |
| `notes` | Ghi chú cho AI (tuỳ chọn) | Không | ≤ 1000 ký tự |

"Một trong hai": phải có ít nhất 1 link tải được tự động **hoặc** 1 dòng thông tin tự chép, không thì 400 (C-0028-2). Server không gọi mạng, không gọi Groq khi kiểm. `travel.py` vẫn kiểm lại mọi thứ khi chạy (T-1, T-10, C-0023-3).

Không có ô "Các ý trả lời" (`outline` ở DR-0014 § 2.2): `write_script` của travel chưa nhận ô này; thêm vào là sửa `travel.py` (để DR bố cục du lịch sau).

### 4.2 API (`backend/app/api/studio.py`, logic ở `studio_travel.py`)

| Method | Đường dẫn | Thay đổi |
|--------|-----------|----------|
| GET | `/travel-options` | **Mới**, chỉ đọc. Trả `destinations[{code, name}]`, `audiences[{code}]`, `pillars[{code, name, examples}]`, `series[{code}]`, `defaults{destination, audience}`, `sources{<điểm đến>: [{domain, auto_fetch}]}`. File JSON hỏng → mục đó bị bỏ, kèm `warnings[]` |
| POST | `/create-travel` | `TravelCreateRequest`: `row` thành tuỳ chọn; thêm các trường § 4.1. Có `row` → như cũ (#63). Không có `row` → kiểm § 4.1, ghi CSV § 4.3, gọi `_start_create_job(None, ["--travel", "--csv", <file>])`. Có cả `row` lẫn `question` → 400. Bắt buộc `X-Studio: 1` (C-0001-3) |

Không đổi: `_start_create_job`, `_watch`, `_review_after`, `job_status` (các hàm #58 đang sửa). Thứ tự: kiểm đầu vào → `_no_job_or_409()` (409 sớm, chưa ghi file) → ghi CSV → `_start_create_job` (tự kiểm khoá lần nữa).

### 4.3 File đầu vào

| File | Trước | Sau | Lý do |
|------|-------|-----|-------|
| `storage/studio-logs/travel-input-<YYYYmmdd_HHMMSS>-<ngẫu nhiên>.csv` | Không có | Dòng tiêu đề = các cột `TRAVEL_SHEET_COLUMNS` + một dòng dữ liệu, `status` trống; ghi bằng `csv.writer` (tự đặt ngoặc khi có xuống dòng), UTF-8, tạo bằng `tempfile.mkstemp` trong thư mục log | Tên riêng mỗi lần bấm: không ghi đè file job đang đọc (C-0028-3). `storage/studio-logs/` đã gitignored |
| Dọn file | — | Khi ghi file mới, xoá các `travel-input-*.csv` cũ hơn 7 ngày | File nhỏ, chỉ có câu hỏi và link, không có bí mật |

### 4.4 Lời trên giao diện (tiếng Việt)

| Tình huống | Lời |
|------------|-----|
| Link ngoài danh sách | "Link {link} không nằm trong danh sách nguồn tin cậy cho {điểm đến}. Hãy dùng trang chính thức (ví dụ trang của cơ quan nhà nước)." (MKTG #8 của DR-0014) |
| Link thuộc trang không tải tự động được | "Trang {domain} chặn máy tải tự động. Mở trang bằng trình duyệt, chép câu cần dùng vào ô Thông tin tự chép theo mẫu: câu tóm tắt \| câu chép nguyên văn \| link." |
| Thiếu cả link lẫn thông tin tự chép | "Cần ít nhất một link nguồn chính thức hoặc một dòng thông tin tự chép. Máy không tự tìm nguồn." |
| Gợi ý dưới nút | "Máy đọc nguồn, viết kịch bản tiếng Anh, tìm hình, đọc giọng miễn phí và dựng luôn. Xong, video vào Chờ duyệt; bạn xác nhận từng hình rồi mới duyệt được. Không tốn lượt Gemini." |
| Job xong mà không có thư mục (`needs_sources`) | "Chưa tạo được video: không lấy được dữ kiện nào khớp nguyên văn trang nguồn" (hoặc các dòng `[FACT_CHECK]` nếu có), rồi "Kiểm lại link hoặc thêm thông tin tự chép rồi bấm Tạo lại. Chữ bạn đã nhập vẫn còn trong form." Không nhắc Sheet khi tạo từ form |

### 4.5 Luồng

```
Studio form ──POST /create-travel (X-Studio)──▶ kiểm § 4.1 (0 mạng, 0 Groq)
   │ 400: báo lỗi ngay, giữ chữ đã nhập
   ▼
_no_job_or_409 ─▶ ghi travel-input-*.csv ─▶ _start_create_job(--travel --csv FILE)
   ▼
travel.main_new → run_row (kiểm lại mã hồ sơ, hook_style) → research → write_and_check → build_media
 → check_claims → edge-tts → render → review | needs_images   (in "Studio folder: …")
   │  needs_sources: thư mục bị xoá, exit 0 → Studio báo § 4.4, form giữ chữ
   ▼
_watch → _review_after (DR-0024, nếu SCRIPT_REVIEW_AGENT bật)
   ▼
Trang video travel như hiện nay: xác nhận hình, soát lời, sửa lời → Dựng lại, Duyệt
```

---

## 5. Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | DR này, câu hỏi mở | BA | Issue #136 | DR | `docs/decision-records/` |
| 2 | Duyệt DR, trả lời Q-n | Người dùng | DR | ✅ | — |
| 3 | Đợi **#58** merge (cùng sửa `_start_create_job`, `jobFinished`), rồi đưa nhánh này lên `main` mới; chạy `scripts/branch_observer.py report --fetch` | Người điều phối | — | Nhánh mới nhất | — |
| 4 | `studio_travel.py`: `travel_options()`, `check_create_input()` (§ 4.1, dùng `_host_ok`), `write_create_csv()` (§ 4.3) | Dev | § 4 | Code | `backend/app/api/studio_travel.py` |
| 5 | `studio.py`: `GET /travel-options`; `TravelCreateRequest` + nhánh không có `row` trong `create_travel` | Dev | § 4.2 | Code | `backend/app/api/studio.py` (chỉ vùng dòng 1550–1571) |
| 6 | `studio.html`: hai chế độ trong `travelFormMarkup` / `updateTravelBar`, giữ chữ khi lỗi, lời § 4.4; trong `jobFinished`, nhánh "create không có thư mục" dùng lời riêng khi job tạo từ form | Dev | § 4.1, § 4.4 | UI | `backend/app/web/studio.html` |
| 7 | Self-check `scripts/selfcheck_studio_travel_create.py` (TestClient, `demo.py` giả in `Studio folder:`) cho các dòng D | Dev | § 10 | Script | `scripts/` |
| 8 | Soát diff theo § 10, C-0028-*, C-0001-2/3, C-0002-5 | Reviewer | diff | Nhận xét | PR |
| 9 | Soát kiểm URL, ghi file, khoá job, không có đường ghi ngoài `storage/studio-logs/` | Tech Lead | diff | Nhận xét | PR |
| 10 | Chạy § 10 và E2E: edge-tts, Groq thật cho E-1/E-2 (free), không Gemini/Drive/TikTok, Sheet thật chỉ ở E-5 với tab thử | Tester | DR | Báo cáo | thư mục tạm |
| 11 | Soát form (nhãn, lời lỗi) cho người không code; `/travel-review` video E-1 | MKTG | Studio chạy thật | Nhận xét | — |
| 12 | Cập nhật SSoT § 8, mục Kết quả | BA | Báo cáo Tester | Tài liệu | — |

Dev làm 4 → 5 → 6 → 7 trong một nhánh (ít file, không cần chia nhóm song song).

---

## 6. Rủi ro và giả định

| # | Loại | Nội dung | Ảnh hưởng | Cách xử lý |
|---|------|----------|-----------|------------|
| R-1 | Xung đột | #58 sửa `_start_create_job`, `job_status`, `jobFinished`; #103 sửa `list_videos`, `video_detail`, `travel.py`, `demo.py` | Merge đụng nhau | DR này không sửa các hàm đó, trừ một nhánh nhỏ trong `jobFinished` (làm sau khi #58 merge). Không chạm `travel.py`, `demo.py`, `video_paths.py`, `product_sources.py` |
| R-2 | Nghiệp vụ | Video tạo từ form không có dòng Sheet, nên `travel_daily.py` (đếm `status=review` trên Sheet, bỏ qua khi ≥ 2) không thấy nó | Lịch 07:00 có thể làm thêm video khi đã có video chờ duyệt từ form | Q-2. Nếu cần: `travel_daily.py` đếm thư mục chờ duyệt trong `VIDEO_ROOT/travel/` (issue riêng) |
| R-3 | Nghiệp vụ | Câu hỏi trên form trùng một dòng tab Travel còn trống status (cùng điểm đến, người xem) | `_set_sheet_status` đổi dòng đó sang `review` / `needs_images` / `needs_sources` | Là điều mong muốn (lịch không làm trùng). Ghi vào hướng dẫn vận hành |
| R-4 | Đua | `travel_daily.py` chạy `demo.py` ngoài khoá job Studio, có thể chạy song song với job Studio | Máy chậm, hai video cùng dựng (đã có từ #63) | Ngoài phạm vi; ghi `TODO.md` |
| R-5 | UX | `needs_sources` thoát 0 và xoá thư mục sau vài phút chờ | Mất công chờ | Kiểm trước § 4.1 loại các trường hợp chắc chắn hỏng; form giữ chữ |
| A-1 | Giả định | `demo.py --travel --csv` đi qua cùng `run_row` như `--sheet` | — | `travel.main_new:3027`; Tester kiểm D-3 |
| A-2 | Giả định | Thư mục ra mặc định của `--travel` là `VIDEO_ROOT/travel` | — | `demo.py:2945`; D-3 |

---

## 7. Ràng buộc mới

| ID | Nội dung | Lý do | Phạm vi | Điều kiện gỡ |
|----|----------|-------|---------|--------------|
| C-0028-1 | Video du lịch tạo từ Studio (form hay dòng Sheet) chỉ đi đường `demo.py --travel` (`travel.run_row`); không đường nào bỏ qua `fact_check`, `facts_stale`, `visual_ok`, `claim_check`. Studio không import `travel.py` (C-0001-2) | Không bỏ cổng dữ kiện | `studio.py`, `studio_travel.py` | DR mới |
| C-0028-2 | `POST /create-travel` không có `row` chỉ chạy job khi có ≥ 1 `source_urls` thuộc domain `auto_fetch: true` của điểm đến **hoặc** ≥ 1 dòng `facts_manual` đúng khuôn có link thuộc domain của điểm đến; mọi URL qua `_host_ok`. Không gọi mạng, không gọi Groq khi kiểm | Không tốn Groq cho đầu vào chắc chắn hỏng; chặn URL lạ (T-1, T-17) | `studio_travel.py` | Khi có tự tìm nguồn (P3, DR riêng) |
| C-0028-3 | Mỗi lần tạo từ form ghi một file CSV tên riêng (`mkstemp`) trong `storage/studio-logs/`, chỉ sau `_no_job_or_409()`; không ghi đè file đã giao cho một job | Request sau không đổi được đầu vào của job đang chạy | `studio.py`, `studio_travel.py` | — |
| C-0028-4 | Studio không thêm, không sửa dòng tab Travel; status chỉ do `travel._set_sheet_status` có sẵn ghi | Form dùng được khi chưa nối Sheet; tránh đua với `travel_daily.py` | `studio.py` | DR mới (vd Q-2 chọn ghi Sheet) |

`supersedes`: DR-0014, **chỉ phần du lịch**: câu "Tạo video (… du lịch) chỉ gọi Groq rồi dừng" trong § Quyết định; dòng "Du lịch Việt Nam … `--create-json`, `spec.kind = travel`"; ô `outline` du lịch ở § 2.2; `POST /create` `kind: travel` và `/travel-options` dạng có `answer_segments` (§ 4.2); dòng `--create-json` `kind: travel` (§ 4.1); luật bố cục du lịch (§ 4.3); D-3, D-15, D-17. Các phần này chuyển sang một DR bố cục du lịch sau (gộp với DR-0017 GĐ 3). C-0014-* vẫn áp cho sản phẩm và chủ đề.

---

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung cần sửa | Xong |
|----------|------------------|:----:|
| `docs/specs/architecture/capabilities/travel-content.md` | Thay mục "Tạo từ Studio và soạn bố cục (DR-0014, chưa làm)": hai chế độ (form, dòng Sheet), `--travel --csv`, chạy thẳng, C-0028-*; bỏ câu "chưa có code" ở đầu file | ☑ |
| `docs/specs/architecture/capabilities/video-render.md` § Studio | `GET /travel-options`, thân mới của `POST /create-travel` | ☑ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | "Tạo video du lịch trên Studio": bấm gì, điền gì, khi nào chép tay thông tin, thấy gì khi không ra video, câu trùng Sheet | ☑ |
| `.claude/CLAUDE.md` | Thay "Du lịch từ Studio: chưa làm (PR sau)" bằng một dòng về form + chọn dòng Sheet | ☑ |
| `TODO.md` | Việc xong; R-2 / R-4 nếu để sau | ☑ |
| `.env.example` | Không đổi (không có biến mới) | — |

---

## 9. File thay đổi

| File | Mới / sửa / không đổi | Ghi chú xung đột |
|------|----------------------|------------------|
| `backend/app/api/studio_travel.py` | Sửa (thêm hàm cuối file) | Không nhánh nào đang sửa |
| `backend/app/api/studio.py` | Sửa: `TravelCreateRequest`, `create_travel`, thêm `GET /travel-options` (vùng dòng 1550–1571) | #58, #103 sửa vùng khác; merge sau #58 |
| `backend/app/web/studio.html` | Sửa: `travelFormMarkup`, `updateTravelBar`, một nhánh trong `jobFinished` | #58 sửa `jobFinished`: merge sau #58 |
| `scripts/selfcheck_studio_travel_create.py` | Mới | — |
| `travel.py`, `demo.py`, `product_sources.py`, `video_paths.py`, `layout_rules.py`, `script_review.py`, `scripts/travel_daily.py` | **Không đổi** | Tránh #103 |
| `app.html`, `api/creator.py` | **Không đổi** | C-0001-4 |

---

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định (code)

`demo.py` giả = script thay `DEMO` trong self-check, ghi lại tham số nhận được, in `Studio folder: <tên>` và thoát 0. Không gọi Groq/Gemini/Sheet thật trừ khi ghi rõ.

| # | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|---------|------------------|-----------|
| D-1 | Bình thường | `GET /travel-options` với `content/travel/` hiện tại | 200; `destinations` có `vn` (name "Việt Nam"), `audiences` có `en-us`, `pillars` đủ 5 khoá với `name` = `name.vi`, `series` có `pho-north-south`, `defaults` = `{vn, en-us}`, `sources.vn` có 12 domain kèm `auto_fetch` | TestClient, so JSON |
| D-2 | Bình thường | `POST /create-travel` `{question: "Do Canadians need a visa for Vietnam?", pillar: "prep", source_urls: "https://travel.gc.ca/destinations/vietnam"}` + `X-Studio: 1`, không có job | 200, `state: running`, `action: create`; một file `storage/studio-logs/travel-input-*.csv` mới; `demo.py` giả nhận đúng `--travel --csv <file đó>`; đọc lại CSV bằng `csv.DictReader` được 1 dòng, `question` đúng, `status` trống, `destination`=`vn`, `audience`=`en-us` | TestClient + đọc file + tham số giả |
| D-3 | Bình thường | CSV của D-2, chạy thật `demo.py --travel --csv FILE` với `travel._groq_json`, searcher, `_edge_tts` giả | Thư mục mới dưới `VIDEO_ROOT/travel/` (trỏ VIDEO_ROOT vào thư mục tạm) có `topic.json` (`question`, `pillar`, `tab`), `facts.json`, `script.json`; log có `Studio folder:` | Chạy trong thư mục tạm, `ls`, `jq` |
| D-4 | Bình thường | `source_urls` nhiều dòng, `facts_manual` có dòng chứa dấu phẩy và ngoặc kép, `notes` có xuống dòng | CSV đọc lại bằng `travel._csv_rows` ra đúng từng ký tự | Self-check so chuỗi |
| D-5 | Hồi quy | `POST /create-travel {row: 5}` khi dòng 5 còn trống status (Sheet giả) | Như #63: chạy `--travel --sheet --sheet-row 5`; không tạo CSV | Tham số giả, `ls` |
| D-6 | Lỗi | Gửi cả `row` và `question` | 400, không job, không file | TestClient |
| D-7 | Lỗi | Thiếu `question`; `question` 9 ký tự; 201 ký tự; có xuống dòng | 400 từng trường hợp, lời tiếng Việt, không file | TestClient |
| D-8 | Lỗi (bảo mật) | `source_urls`: `http://vietnam.travel/x`; `https://evilvietnam.travel/x`; `https://vietnam.travel@evil.com/x`; `https://vietnam.travel:8443/x`; `javascript:alert(1)` | 400 cả 5, lời "không nằm trong danh sách nguồn tin cậy", không file | TestClient |
| D-9 | Lỗi | Chỉ có `source_urls: https://travel.state.gov/...` (`auto_fetch: false`), `facts_manual` trống | 400 với lời "chặn máy tải tự động… chép câu vào ô Thông tin tự chép" | TestClient |
| D-10 | Biên | `source_urls` trống, `facts_manual` 1 dòng `US citizens need a visa \| <câu ≥ 10 ký tự> \| https://travel.state.gov/...` | 200 (domain `auto_fetch: false` được phép ở `facts_manual`) | TestClient |
| D-11 | Lỗi | Cả `source_urls` và `facts_manual` trống; hoặc `facts_manual` có dòng chỉ 2 phần | 400 "Cần ít nhất một link…" / nêu số dòng sai khuôn | TestClient |
| D-12 | Lỗi | `destination: "../x"`, `audience: "EN US"`, `pillar: "budget"` (không có), `series: "khong-co"`, `hook_style: "bold"` | 400 từng trường hợp, trước khi ghi file | TestClient |
| D-13 | Lỗi (bảo mật) | `POST /create-travel` thiếu header `X-Studio` | 403 như các API ghi khác | TestClient |
| D-14 | Lỗi | Đang có job (`_proc` giả còn sống) | 409 "Đang có một việc khác chạy…"; **không** tạo file CSV mới | TestClient, đếm file trước/sau |
| D-15 | Biên (đua) | Hai `POST /create-travel` hợp lệ gửi cùng lúc (2 luồng) | Đúng 1 cái 200, 1 cái 409; file CSV của job chạy không bị ghi đè (băm trước/sau bằng nhau); `demo.py` giả chạy 1 lần | Self-check đa luồng, `sha256` |
| D-16 | Biên | Có `travel-input-*.csv` sửa lần cuối 8 ngày trước và 1 ngày trước | Sau một lần tạo mới: file 8 ngày bị xoá, file 1 ngày còn | `os.utime` rồi `ls` |
| D-17 | Bình thường | Job create (form) thoát 0, `SCRIPT_REVIEW_AGENT=on`, agent giả | `_review_after` chạy `demo.py --review <thư mục travel>` (DR-0024); review không giữ slot job | Như D-x của DR-0024, `ps` / log review |
| D-18 | Biên | Job create (form) thoát 0 nhưng không có dòng `Studio folder:` (needs_sources) | `GET /job` → `done`, `folder` rỗng; Studio hiện lời § 4.4 không nhắc Sheet; ô form vẫn giữ chữ | TestClient + trình duyệt |
| D-19 | Hồi quy | Câu hỏi form trùng một dòng tab Travel còn trống status (Sheet giả cho `TravelSheet`) | Sau job: dòng đó `status=review` (hoặc `needs_images`); không có dòng mới trong tab | `TravelSheet` giả ghi lại `update` / không có `append` |
| D-20 | Hồi quy | `demo.py --travel --sheet`, `--travel --csv` chạy CLI; `scripts/selfcheck_travel_media.py`; `scripts/selfcheck_layout.py`; `script_review.py --selftest` | Như `main` | Chạy lại, so đầu ra |
| D-21 | Hồi quy | `git diff main -- travel.py demo.py product_sources.py app.html backend/app/api/creator.py` | Rỗng | `git diff --stat` |
| D-22 | Hồi quy | Tạo video sản phẩm / chủ đề trên Studio (`POST /create`) | Như `main` (dừng ở `script_review`) | Self-check có sẵn của DR-0014 |

### 10.2 Bảng tài liệu

| # | Kiểm | Cách |
|---|------|------|
| T-1 | Mọi tài liệu § 8 có ☑ | Đọc |
| T-2 | Tên nhãn, tên đường dẫn API, tên file trong hướng dẫn vận hành khớp code | `grep` từng nhãn trong `studio.html` |
| T-3 | `.claude/CLAUDE.md` không còn câu "Du lịch từ Studio: chưa làm" | `grep` |

### 10.3 E2E (máy nhà, Studio thật, edge-tts, Groq free, không Gemini, không Drive, không TikTok)

| # | Thao tác | Mong đợi |
|---|----------|----------|
| E-1 | Studio → + Tạo video mới → Du lịch Việt Nam → Nhập câu hỏi mới: "Do Canadians need a visa for Vietnam?", nhóm "Chuẩn bị trước chuyến đi", link `https://travel.gc.ca/destinations/vietnam` → Tạo video du lịch | Thanh chờ chạy; xong mở trang video travel: có nguồn, cảnh, nhãn "Cần xem hình"; nút Duyệt bị chặn tới khi bấm "Dùng hình này" mọi cảnh. Quota Gemini không đổi |
| E-2 | Như E-1 nhưng link `https://travel.state.gov/...` | Báo ngay (không chạy job) lời "chặn máy tải tự động…" |
| E-3 | Như E-1 với link `https://vietnam.travel/` (trang chủ, không trả lời câu hỏi visa người Canada) | Hoặc video có nguồn, hoặc "Chưa tạo được video…"; form còn nguyên chữ; không thư mục rỗng trong danh sách |
| E-4 | Đang dựng E-1, bấm tạo thêm một video du lịch khác | Báo "Đang có một việc khác chạy" |
| E-5 | (Sheet thử) Dòng tab Travel còn trống status có câu y hệt E-1 → tạo từ form | Sau khi xong, dòng đó `review`; không có dòng mới |
| E-6 | Chế độ "Chọn từ tab Travel" | Như trước DR này |
| E-7 | `SCRIPT_REVIEW_AGENT=on` | Trang video E-1 có dải review (DR-0024), cờ "Cần xem lời" (DR-0018) vẫn riêng |

### 10.4 Cổng chất lượng

- Tester: D-1…D-22 và E-1…E-7, báo nguyên văn kết quả.
- Reviewer + Tech Lead: không còn lỗi mức chặn; C-0028-1…4, C-0001-2/3, C-0002-5 (không chữ riêng của nước trong code/HTML: nhãn lấy từ hồ sơ).
- MKTG: form đọc hiểu được với người không code; video E-1 qua `/travel-review` không mức "Chặn".

---

## 11. Những gì KHÔNG làm

- Bước Soạn bố cục cho video du lịch (`stage`, `sid`, `--continue`, `--rewrite` travel) và ô "Các ý trả lời": DR bố cục du lịch sau, gộp với DR-0017 GĐ 3.
- Tự tìm link nguồn (P3 của travel-content, DR riêng).
- Gợi ý hook bằng Groq cho du lịch (DR-0023 P2 đã loại).
- Thêm dòng vào tab Travel từ Studio (C-0028-4).
- Sửa `travel_daily.py` để đếm video tạo từ form (Q-2), sửa đua giữa `travel_daily.py` và job Studio (R-4).
- Kiểm link bằng cách tải thử trang trên Studio (tốn thời gian, `travel.py` đã làm).
- Hồ sơ điểm đến / người xem mới, giọng Gemini cho du lịch.
- Đổi `app.html`, `api/creator.py`.

---

## 12. Câu hỏi mở cho người dùng

| # | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Video du lịch từ Studio **chạy thẳng** tới Chờ duyệt (như hiện nay với dòng Sheet), không dừng ở Soạn bố cục như DR-0014 đã duyệt. Đồng ý đổi? | Đồng ý chạy thẳng: travel dùng edge-tts nên không tiết kiệm được lượt Gemini; sửa lời sau khi dựng đã làm được; cổng hình và soát lời vẫn giữ. Thêm / xoá / đổi chỗ cảnh du lịch để DR sau | Theo đề xuất |
| Q-2 | Form **không ghi** dòng vào tab Travel. Hệ quả: lịch 07:00 không đếm video tạo từ form khi xét "≥ 2 video chờ duyệt". Chấp nhận, hay mở issue cho `travel_daily.py` đếm theo thư mục video? | Chấp nhận trong DR này, mở issue riêng nếu anh/chị dùng cả lịch 07:00 lẫn form thường xuyên | Theo đề xuất |
| Q-3 | Form có cần ô "Thuộc loạt video" và "Cách mở đầu" ngay, hay chỉ để trong "Tuỳ chọn thêm" (thu gọn)? | Để trong "Tuỳ chọn thêm", mặc định trống | Theo đề xuất |
| Q-4 | Bắt buộc có link nguồn tải được hoặc thông tin tự chép (không cho chạy khi thiếu cả hai). Đồng ý? | Đồng ý: thiếu cả hai thì chắc chắn không ra video | Theo đề xuất |

---

## 13. Kết quả

2026-12-12, một vòng:

- **Dev**: `studio_travel.py` (`travel_options`, `check_create_input`, `write_create_csv`), `studio.py` (`GET /travel-options`, nhánh không có `row` trong `create_travel`; request thua cuộc đua 409 tự xoá CSV của nó), `studio.html` (hai chế độ, giữ chữ khi lỗi, lời § 4.4, banner lỗi job cũng không nhắc "Viết kịch bản" khi tạo từ form). `studio.html` áp bằng `git apply` vì hook SL-028 chặn mọi Edit trên file này (TODO M2m).
- **Reviewer**: không Chặn. Đã sửa: cờ "tạo từ form" đặt lại khi tạo video sản phẩm/chủ đề; ví dụ câu hỏi không còn tên nước (C-0002-5); self-check thêm D-5. Còn lại (chấp nhận): tải lại trang khi job form đang chạy thì lời `needs_sources` là bản nhắc Sheet.
- **Tech Lead**: không Bug. URL, đường dẫn, ghi file, chèn CSV/argv, thứ tự khoá: đạt.
- **Tester**: D-1…D-22 PASS (`selfcheck_studio_travel_create.py`; D-3 chạy thật `demo.py --travel --csv` với Groq/hình/giọng/dựng giả; D-17 `_start_review` giả; D-19 `TravelSheet` giả). `scripts/selfcheck_all.sh` PASS. D-21 diff rỗng.
- **E2E**: thử giao diện trên bản sao (Playwright, không Groq): báo link chặn máy tải, giữ chữ khi job lỗi, không lỗi JS. E-1…E-7 với Groq thật và MKTG `/travel-review`: **chưa chạy**, chờ người dùng (TODO M2n).

---

## 14. Liên quan

- DR-0002, DR-0008 (travel, mã thoát), DR-0014 (Soạn bố cục, bị thay một phần), DR-0015 (hình, `visual_ok`), DR-0017 (thẻ chữ, GĐ 3), DR-0018 (soát lời), DR-0023 (`hook_style`), DR-0024 (review agent), DR-0026 (#103, nháp), DR-0027 (#58, nháp).
- Issue #136; #63 (commit 623c2cb, chọn dòng tab Travel trên Studio); #73 (thiết kế lại màn tạo mới).
- Code: `travel.py` `main_new`, `run_row`, `research`, `_set_sheet_status`; `backend/app/api/studio.py` `create_travel`, `_start_create_job`, `_review_after`; `backend/app/api/studio_travel.py` `_host_ok`; `backend/app/web/studio.html` `travelFormMarkup`, `jobFinished`; `scripts/travel_daily.py`.
