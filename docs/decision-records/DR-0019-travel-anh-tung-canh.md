# DR-0019: Video du lịch: tải, thay, gỡ ảnh từng cảnh ngay trong phần sửa cảnh

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt, đã làm (dev 2 vòng, tester + reviewer không còn FAIL/Chặn; chưa merge) | 2026-12-02 | BA | Người dùng (2026-12-02, qua người điều phối: Q-1, Q-2, Q-3) |

Capability: `travel-content` (+ `video-render` § Studio) · Issue #72 · Nhánh `feat/issue-72-travel-scene-images` (worktree `.worktrees/issue-72`, từ `origin/main` sau PR #74) · Cấp M
Số DR: fetch thành công 2026-12-02; số lớn nhất trên mọi ref và worktree là DR-0018 → DR-0019. Không thấy trùng ở nhánh khác.
Bản 2 (2026-12-02): đưa vào góp ý soát DR của Tech Lead (#1–#12, trừ #13 ngoài phạm vi) và hai mục Chặn của marketing (cam kết rõ, tick mặc định tắt; hỏi giấy tờ/tên/mặt lúc tải, cảnh báo đỏ ở cảnh giấy tờ), cùng 6 mục Nên sửa và 2 Gợi ý của marketing (nguyên văn do người điều phối chuyển).
Bản 3 (2026-12-02, Phase 5): ghi trả lời Q-1..Q-3, sửa câu chữ cho khớp code (§ 4, § 4.1), điền § 12 Kết quả.
supersedes: không. Không sửa DR-0015, DR-0017. GĐ 3 của DR-0015 vẫn mở (xem § 9).

## 1. Bối cảnh

**Yêu cầu (issue #72, người vận hành 2026-12-02)**: khi sửa cảnh của video du lịch "Do Canadians need a visa for Vietnam?" không có chỗ tải ảnh cho cảnh. Muốn mọi video du lịch đều tải / thay / gỡ được ảnh từng cảnh ngay ở chỗ sửa lời, như video sản phẩm.

**Hiện trạng đã đọc trong code** (`studio.html` `travelVisualMarkup`, `studio.py` `_upload_image` / `delete_image`, `travel.py` `ai_ok` / `refused_uploads` / `build_media`):

| Có sẵn | Ở đâu |
|--------|-------|
| Mỗi cảnh du lịch đã có khối hình 9:16, ô "Chủ đề hình", nút "Tải ảnh AI cho cảnh này", "Bỏ ảnh này", "Dùng hình này" / "Hình sai, đổi hình khác" | `travelVisualMarkup` |
| Tải ảnh: `POST /videos/{f}/image?target=scene&index=N`, png/jpg/webp, 15 MB (`MAX_UPLOAD`, kiểm cả ở trình duyệt), lưu `canh_{N+1}.<ext>`, đặt `needs_render` | `studio.py` `_upload_image` |
| Gỡ ảnh: `DELETE /videos/{f}/image?target=scene&index=N` (chỉ travel) | `studio.py` `delete_image` |
| Thay ảnh: tải lại lên cùng cảnh, `_replace_image` xoá đuôi cũ | `studio.py` |
| Mọi `canh_N` của travel bị coi là **ảnh AI**: `provider: "ai"`, nhãn "AI-generated image" trên video, dòng AI trong `credits.txt`, tính vào giới hạn 4 | `travel.py build_media`, `ai_media_problem` |

**Thiếu (nguyên nhân thật của issue)**:

1. Nút tải **chỉ hiện khi `ai_ok = true`**. Cảnh có `subject` cấm AI (visa, hộ chiếu, địa danh, giấy tờ; C-0015-4) và mọi cảnh của trụ cột `ai_images: false` (`content/travel/pillars.json`: 3 trụ cột) không có ô tải. Studio trả 400, `travel.py refused_uploads` từ chối mọi `canh_N` ở cảnh đó. Video visa thuộc loại này nên **không cảnh nào tải được ảnh**. Đây là luật cố ý (ảnh AI trông như thật dễ làm hiểu sai), không phải lỗi giao diện.
2. Cảnh dùng chung hình với cảnh khác trong nhịp (`shares`) không có ô tải (trả về sớm trong `travelVisualMarkup`), dù `build_media` đã nhận `canh_N` ở cảnh đó trước khi xét `shares`.
3. Không có loại ảnh nào khác ngoài "ảnh AI": người vận hành **không có cách đưa ảnh thật do mình chụp** (ảnh hộ chiếu của mình, ảnh sân bay mình chụp) vào video.
4. Nút "Sửa bố cục" ẩn với travel (`v.kind === "travel" ? ""`), `_layout_context` trả 409 cho travel. Đây là GĐ 3 của DR-0015 (lưới ứng viên stock, `--rematch`, `script_review` cho travel), cấp L, chưa làm.

**Ràng buộc ngoài**: không đụng `app.html`, scope TikTok. Shopee dừng. Kênh chưa có quyền affiliate (không ảnh hưởng travel).

**Chi phí**: toàn bộ chạy trên máy. Tải ảnh, kiểm, băm `sha256`, dựng lại bằng FFmpeg/Pillow: **$0**. **0 lượt Gemini** (travel chỉ dùng edge-tts; ảnh AI người vận hành tự tạo trong Gemini app như DR-0015, ngoài code, không tính quota API). Groq: không thêm lượt mới; khi dựng lại vẫn có lượt soát lời DR-0018 như hiện nay nếu lời đổi (ảnh đổi không làm đổi lời).

## 2. Quyết định

**Làm phần ảnh, không làm GĐ 3. Mỗi cảnh du lịch (trừ cảnh cuối `outro`/`teaser`, đi theo hình cảnh 1) có một khối "Ảnh của cảnh" luôn hiện, kể cả cảnh dùng chung hình, với hai loại ảnh tải lên: (a) "Ảnh AI" như hiện nay: chỉ ở cảnh `ai_ok`, tối đa 4/video, có nhãn "AI-generated image", lưu `canh_{N}.<ext>`; (b) loại mới "Ảnh bạn tự chụp": được ở mọi cảnh (kể cả visa, hộ chiếu, trụ cột không dùng AI), không nhãn AI, không tính vào giới hạn 4, lưu `tu_chup_{N}.<ext>`, chỉ nhận sau khi người vận hành tự tick ô cam kết (mặc định **tắt**, nút chọn ảnh chỉ bật sau khi tick) và trả lời câu hỏi giấy tờ / tên / mặt người ngay lúc tải (§ 4.2). Studio xoay ảnh theo EXIF, thu nhỏ cạnh dài về 2160 px, bỏ EXIF/GPS, băm `sha256` từ dữ liệu đã chuẩn hoá, ghi file nguyên tử rồi ghi `segments[i].own_photo`; `travel.py` chỉ dùng file `tu_chup_N` khi băm khớp, cả ở `build_media` lẫn `render()`, rồi ghi `credits.txt` "Own photo by the operator". Mọi ảnh tải lên vẫn phải qua "Dùng hình này" (`visual_ok` theo `sha256`). Người dùng đã cho phép loại (b) (Q-1).**

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | Chỉ sửa giao diện: khối ảnh luôn hiện, mở ô tải cho cảnh dùng chung; cảnh không `ai_ok` hiện lý do | — (là phần con của B) | Không giải quyết video visa của issue: mọi cảnh vẫn không tải được |
| B | A + loại ảnh "tự chụp" có cam kết bản quyền, khoá theo `sha256` | ⭐ | Nhỏ nhất mà đáp ứng "mọi video du lịch". Không nới C-0015-4 (ảnh AI vẫn cấm ở giấy tờ, địa danh). Ảnh thật của người vận hành không gây hiểu sai như ảnh AI. Dùng lại endpoint, `_replace_image`, `visual_ok` |
| C | Làm đủ GĐ 3 DR-0015 (Soạn bố cục cho travel, lưới ứng viên stock, `--rematch`, đổi chỗ/xoá cảnh) | — | Cấp L, đụng `layout_rules.py`, `demo.py`, `travel.py`, `studio.py`, `studio.html`, rename `_rename_plan.json`. Issue chỉ cần ảnh. Để DR riêng |
| D | Cho tải "ảnh AI" ở cảnh không `ai_ok` (bỏ chặn) | — | Vi phạm C-0015-4/5: ảnh AI hộ chiếu, địa danh trông như thật |

## 4. Thay đổi cấu trúc

| Dữ liệu / file | Trước | Sau | Lý do |
|----------------|-------|-----|-------|
| Ảnh tự chụp của cảnh | Không có | `tu_chup_{i+1}.(png\|jpg\|jpeg\|webp)` trong thư mục video | Loại ảnh xác định bằng **tên file**, không bằng JSON (C-0015-5) |
| `script.json → segments[i].own_photo` | Không có | `{"file", "sha256", "at", "private_info": false}`, chỉ `studio.py` ghi. `sha256` = `hashlib.sha256(data)` của **dữ liệu đã chuẩn hoá** (sau xoay EXIF, thu nhỏ, bỏ EXIF), không đọc lại file, không dùng cache `file_sha256` | Chứng minh có người cam kết cho đúng file đó |
| Ghi ảnh tải lên (cả hai loại) | `_replace_image` xoá cũ rồi ghi đè trực tiếp | Ghi file tạm `_tmp_<tên><đuôi>` (tiền tố `_` nên Drive bỏ qua nếu còn sót), `fsync`, rồi `os.replace`; xoá các đuôi khác của cùng tên sau khi thay xong; **sau đó** mới ghi `script.json` (`own_photo`, `needs_render`) | Ngắt giữa chừng không để lại file dở |
| Chuẩn hoá ảnh tự chụp (`_clean_own_photo`, chạy trong thread pool) | Không có | Pillow `ImageOps.exif_transpose`, thu nhỏ cạnh dài về `OWN_PHOTO_SIDE = 2160` px (không phóng to ảnh nhỏ), lưu lại không EXIF/XMP (mất GPS, tên máy), **giữ `icc_profile`** để màu không nhạt. Giữ định dạng gốc (jpg/png/webp). Ảnh AI (`canh_N`) và ảnh sản phẩm lưu nguyên byte như cũ. Mọi lần tải (cả sản phẩm) qua `_sniff_image`: cạnh dài > 8000 px → 400; HEIC → 400 với câu: "Máy chưa đọc được ảnh HEIC của iPhone. Trên iPhone vào Cài đặt → Camera → Định dạng → chọn Tương thích nhất, hoặc chia sẻ ảnh dưới dạng JPG rồi tải lại. Nếu dùng máy khác, mở ảnh rồi lưu lại dưới dạng JPG." | Ảnh điện thoại dọc không bị nằm ngang; không lộ vị trí trên Drive |
| `POST /videos/{f}/image` (travel) | `target=scene` → AI | Thêm `target=own_photo` + `rights=1` + `private_info=0` bắt buộc. Thư mục travel cũ chưa có `subject` → 400 "Video cũ chưa có Chủ đề hình, chưa nhận ảnh riêng. Tạo lại video từ Sheet." (`travel.py` bỏ qua `own_photo` ở thư mục này). Tải tự chụp → xoá mọi `canh_{N}.*`. **Chiều ngược**: tải ảnh AI (`target=scene`) → xoá mọi `tu_chup_{N}.*` và bỏ `own_photo` | Một endpoint, hai loại; một cảnh một ảnh tải lên (C-0019-4) |
| `DELETE /videos/{f}/image` (travel) | Xoá `canh_N`, 404 khi không có | `target=scene` xoá `canh_N` như cũ. `target=own_photo` **idempotent**: xoá mọi `tu_chup_{N}.*` và bỏ `own_photo`; 404 chỉ khi **không có cả file lẫn trường**. Nút "Bỏ ảnh này" hiện theo file trên đĩa | Gỡ được cả khi lần tải trước bị ngắt (file có, trường chưa có) |
| Phục vụ file xem trước | `SERVED_FILE` dùng chung | Regex riêng `OWN_FILE = ^tu_chup_\d{1,3}\.(png\|jpg\|jpeg\|webp)$`, chỉ cho phép khi `is_travel(path)` (như `CLIP_FILE`/`CARD_FILE`). `SERVED_FILE` không đổi | Không mở `tu_chup_` cho thư mục sản phẩm |
| `studio_travel.SCENE_MEDIA` | `canh_`, stock, thẻ chữ | Thêm `tu_chup_\d{1,3}\.(png\|jpg\|jpeg\|webp)` | Không có thì `check_visual` 409, "Cần xem hình" không tắt, ảnh không hiện sau dựng |
| `studio_travel` luật chép từ `travel.py` | `_media_name`, `ai_image`, `has_stock`, `picture_accepted`, `unconfirmed` có nhánh `provider == "ai"` | Thêm nhánh `"own"` cùng nghĩa; hằng `UPLOAD_PROVIDERS = ("ai", "own")` trong `studio_travel.py`. Trường chi tiết mỗi cảnh (`GET /videos/{f}`): `uploaded` (tính cả `tu_chup_N`), `upload_kind` = `"ai"` \| `"own"` \| `null`, `upload_pending` (đã tải, chưa dựng vào video), `own_image` (media hiện tại là ảnh tự chụp), `document_warning` (`subject` thuộc `document_subjects`), `own_warning` (ảnh tự chụp cạnh ngắn < 720 px hoặc ngang) | Giao diện đúng loại ảnh |
| `travel.py build_media` | `canh_N` thắng | Thứ tự: `tu_chup_N` (băm khớp) → `canh_N` → stock/`shares` → thẻ chữ → thiếu. Ảnh tải lên **không** ghi vào `seg["stock"]`: gom `not in ("ai","card")` về hằng `OPERATOR_PROVIDERS = ("ai", "own", "card")` | "Bỏ ảnh này" trả về đúng stock cũ |
| `travel.py render()` | Media không phải `ai`/`card` đi qua `media_problem` (kiểm như stock) | Thêm nhánh `provider == "own"` cạnh nhánh AI: tên khớp `OWN_FILE`, nằm ngay trong thư mục video, file có thật, `own_photo.sha256` khớp, chỉ dùng ở cảnh của nó / cảnh cùng nhịp / outro. Không qua `media_problem`, `PROVIDER_DOMAIN`, `download_media` | Không có thì ảnh tự chụp bị báo "nhà cung cấp lạ", dựng dừng |
| `credits.txt` | dòng AI | thêm `- Own photo tu_chup_N.jpg (scene N): photo by the operator, rights confirmed on Studio <ngày>` | Bản quyền rõ |
| `post.txt` | Có dòng nhãn AI | Video có ≥ 1 ảnh tự chụp: thêm dòng ghi công để dán vào caption: "Some photos taken by the creator." (marketing) | Người xem biết ảnh nào là ảnh thật của kênh |
| "Hình sai, đổi hình khác" | Ẩn với ảnh AI; API 400 câu "ảnh AI…" | Ẩn với **mọi ảnh tải lên**; API 400 "Ảnh bạn tải lên thì bấm Bỏ ảnh này" | Đúng loại ảnh |
| Hồ sơ `vn.json → media_keywords.document_subjects` | Không có | Danh sách `subject` là giấy tờ (passport, visa, document, ticket, id card…), dùng để hiện cảnh báo đỏ ở § 4.2. Danh sách nằm trong hồ sơ, không trong code (C-0002-5) | Cảnh báo đúng cảnh |

### 4.1 Hợp đồng dữ liệu (chốt trước khi chia nhóm Dev 3a / 3b)

| Mục | Giá trị chốt | Ai ghi | Ai đọc |
|-----|--------------|--------|--------|
| Tên file | `tu_chup_{i+1}.(png\|jpg\|jpeg\|webp)`, regex `^tu_chup_\d{1,3}\.(png\|jpg\|jpeg\|webp)$` (cùng chuỗi ở `travel.py` và `studio_travel.py`) | `studio.py` | cả hai |
| `segments[i].own_photo` | `{"file": "tu_chup_2.jpg", "sha256": "<64 hex>", "at": "<ISO>", "private_info": false}` | chỉ `studio.py` | `travel.py`, `studio_travel.py` |
| Bản ghi `media[]` | `{"file": "tu_chup_N.<ext>", "provider": "own", "type": "image", "license": "Own photo", "author": "Own photo, operator (rights confirmed on Studio)", "page": "", "id": "tu_chup_N"}` | chỉ `travel.py` | `studio_travel.py` |
| `OPERATOR_PROVIDERS` / `UPLOAD_PROVIDERS` | `travel.py`: `OPERATOR_PROVIDERS = ("ai", "own", "card")`: không vào `seg["stock"]`, không vào `rejected_media`, không qua kiểm stock. `studio_travel.py`: `UPLOAD_PROVIDERS = ("ai", "own")` (ảnh người vận hành tải lên: "Hình sai" trả 400, không ghi `rejected_media`) | mỗi file một hằng | cả hai |
| Câu lỗi (log `❌`, Studio hiện nguyên văn; câu cho người vận hành không kèm mã C-0019-n) | Băm lệch (C-0019-2): "Cảnh N: ảnh tự chụp đã bị đổi ngoài Studio nên chưa dùng được. Việc cần làm: mở Studio, ở Cảnh N bấm Thay ảnh và tải lại ảnh (hoặc bấm Bỏ ảnh này), rồi bấm Dựng lại video." · Hai ảnh một cảnh (C-0019-4): "Cảnh N có cả ảnh AI và ảnh tự chụp. Mở Studio, bấm Bỏ ảnh này ở một trong hai rồi Dựng lại video." | `travel.py` | Studio |

Tester chạy D-5..D-7, D-15..D-17 sau khi gộp hai nhóm.

### 4.2 Giao diện "Ảnh của cảnh" (theo góp ý marketing)

- Một nút **"Thêm ảnh cho cảnh này"** (mọi cảnh trừ cảnh cuối), mở lựa chọn **"Ảnh tôi tự chụp"** / **"Ảnh AI"**. Cảnh không `ai_ok`: lựa chọn "Ảnh AI" bị khoá kèm lý do, vd "Cảnh visa, hộ chiếu, địa danh không dùng ảnh AI vì ảnh AI trông như thật dễ làm người xem hiểu sai. Dùng ảnh bạn tự chụp, hoặc để máy hiện thẻ chữ."
- Có ảnh tải lên thì hiện **"Thay ảnh"** + **"Bỏ ảnh này"**, kèm chip "Ảnh tự chụp" hoặc "Ảnh AI".
- "Thay ảnh" hỏi xác nhận: "Thay ảnh cảnh N? Ảnh cũ sẽ bị xoá và bạn phải bấm Dùng hình này lại sau khi dựng." (ảnh tự chụp vẫn qua hộp cam kết như lần đầu).
- "Bỏ ảnh này" nói rõ cảnh quay về gì, theo trạng thái trước khi tải: "Cảnh sẽ dùng lại hình tự tìm" / "Cảnh sẽ hiện thẻ chữ" / "Cảnh sẽ thành Thiếu hình".
- "Dùng hình này" bị khoá khi ảnh vừa tải chưa được dựng vào video (`needs_render` hoặc cảnh đang "Đã tải, chờ dựng lại"), kèm câu "Bấm Dựng lại video trước, rồi xem hình".
- Gợi ý (nhỏ, làm luôn): ảnh tự chụp nhỏ hơn 720 px cạnh ngắn hoặc ảnh ngang (rộng > cao) → cảnh báo vàng, không chặn: "Ảnh nhỏ/ngang sẽ bị cắt mạnh khi đưa vào khung dọc. Nên chụp dọc." Studio đọc kích thước sau khi xoay EXIF.
- Bấm "Tải ảnh bạn tự chụp" mở hộp thoại gồm:
  1. Ô tick (mặc định **tắt**): "Tôi tự chụp ảnh này (không lấy trên mạng, không lấy của người khác) và đồng ý để ảnh xuất hiện công khai trên TikTok."
  2. Câu hỏi bắt buộc chọn một: "Ảnh có số giấy tờ, tên người, mặt người nhìn rõ, tên quán hay số điện thoại không?" → "Không có" / "Có". Chọn "Có" thì không tải được, câu: "Che hoặc cắt phần đó trên điện thoại rồi tải lại."
  3. Nút "Chọn ảnh" **chỉ bật** khi đã tick ô 1 và chọn "Không có" ở câu 2.
- Cảnh có `subject` thuộc `document_subjects` (visa, hộ chiếu…): trong hộp thoại hiện cảnh báo **đỏ** "Ảnh hộ chiếu, visa thật thường có số giấy tờ, tên, ảnh mặt. Chỉ tải khi đã che hết các phần đó."
- Câu hỏi khi "Dùng hình này" cho ảnh tự chụp: "Ảnh này có số giấy tờ, tên người, mặt nhìn rõ, tên quán hay số điện thoại không? Nếu có, bấm Bỏ ảnh này, che hoặc cắt phần đó rồi tải lại. Hình có đúng với điều đang nói không?" (hỏi lại khi xem trên khung đã cắt).
- Nhắc mềm (Q-2): khi tải ảnh tự chụp thứ 5 trở lên, hộp thoại hiện "Video này đã có N ảnh tự chụp. Ảnh tĩnh nhiều thì video kém sinh động; cân nhắc giữ clip tự tìm ở cảnh này." Không chặn.
- Video có ảnh tự chụp: Studio hiện nhắc "Khi đăng, nhớ dán dòng \"Some photos taken by the creator.\" vào cuối caption."; `post.txt` có mục "GHI CÔNG ẢNH".
- Màn hẹp (≤ 720 px, kiểm ở 375 px): khối ảnh xếp dọc, các nút xếp dọc rộng hết khung, cao ≥ 40 px; ô tick và hai lựa chọn "Không có"/"Có" là `label` bấm được cả dòng, cao ≥ 40 px (dùng media query có sẵn).

**Luồng**: Studio cảnh N → "Tải ảnh bạn tự chụp" → tick + "Không có" → chọn ảnh → `POST …target=own_photo&rights=1&private_info=0` → xoay EXIF, thu nhỏ 2160 px, bỏ EXIF, băm, ghi `tu_chup_N` (`_tmp_` + replace), xoá `canh_N`, ghi `own_photo`, `needs_render` → "Dựng lại video" (`--render-only`) → ảnh vào video → "Dùng hình này" → Duyệt.

## 5. Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | Viết DR, hỏi Q-1..Q-3 | BA | Issue #72 | DR này | `docs/decision-records/` |
| 2 | Soát DR: bề mặt ghi file mới, regex tên, băm | Tech Lead | DR | Góp ý (đã nhận 2026-12-02, đã đưa vào § 4, § 4.1) | — |
| 3a | Nhóm 1: `travel.py` (`build_media`, `OPERATOR_PROVIDERS`, nhánh `own` trong `render()`, `own_photo_problem`, `refused_uploads` bỏ qua `tu_chup_`, câu lỗi C-0019-2/4, `credits.txt`, dòng ghi công trong `post.txt`, nhãn AI chỉ cho `provider: "ai"`) + `content/travel/destinations/vn.json` (`document_subjects`) | Dev | § 4, § 4.1 | Code | `travel.py`, `content/travel/` |
| 3b | Nhóm 2: `studio.py` + `studio_travel.py` (`target=own_photo`, `rights`, `private_info`, xoay EXIF + bỏ EXIF, băm từ `data`, ghi tmp + `os.replace`, hai chiều xoá loại kia, DELETE idempotent, `OWN_FILE`, `SCENE_MEDIA`, nhánh `own` ở `_media_name`/`picture_accepted`/`unconfirmed`, `uploaded`, `upload_kind`, `document_warning`, câu HEIC, 400 "Hình sai" cho ảnh tải lên) và `studio.html` (§ 4.2) | Dev | § 4, § 4.1, § 4.2 | Code | `backend/app/api/`, `backend/app/web/` |
| 4 | Soát diff theo bảng § 8 và C-0019-n, C-0015-4..7, 12..14 | Reviewer | Diff | Góp ý | — |
| 5 | Chạy E2E § 8.2 trên bản sao | Tester | Bản sao video visa + video ẩm thực | Báo cáo | thư mục tạm |
| 6 | Xem giao diện ở 1280 px và 375 px; câu chữ cho người không rành kỹ thuật; nhãn bản quyền (T bản quyền) | MKTG | Studio trên bản sao | Góp ý | — |
| 7 | Cập nhật SSoT § 7, mục Kết quả | BA | Báo cáo | Docs | — |

Nhóm 3a và 3b không sửa chung file, chạy song song được.

## 6. Ràng buộc mới

| Mã | Nội dung | Lý do | Phạm vi | Điều kiện gỡ |
|----|----------|-------|---------|--------------|
| C-0019-1 | Loại ảnh tải lên xác định bằng tên file: `canh_N` = ảnh AI (giữ C-0015-4..7, giới hạn 4, nhãn), `tu_chup_N` = ảnh tự chụp. Không có cờ JSON nào đổi loại ảnh | Không tin dữ liệu trình duyệt ghi | `travel.py`, `studio.py` | — |
| C-0019-2 | `tu_chup_N` chỉ được dựng khi `segments[N-1].own_photo.sha256` trùng băm file hiện tại, kiểm ở cả `build_media` lẫn `render()`; băm do `studio.py` tính từ dữ liệu đã chuẩn hoá, chỉ khi request có `rights=1` và `private_info=0`. Không khớp → `travel.py` từ chối như `refused_uploads` (câu § 4.1, không đổi audio) | Cam kết bản quyền gắn với đúng file | `travel.py`, `studio.py` | — |
| C-0019-6 | Ảnh tự chụp lưu trong thư mục video luôn đã xoay theo EXIF và không còn EXIF (không GPS). Ghi bằng file tạm + `os.replace`, rồi mới ghi `script.json` | Không lộ vị trí khi lên Drive; không để file dở | `studio.py` | — |
| C-0019-7 | Ảnh tải lên (`OPERATOR_PROVIDERS`) không bao giờ ghi vào `seg["stock"]`, không vào `rejected_media` | Gỡ ảnh thì stock cũ quay về đúng | `travel.py`, `studio.py` | — |
| C-0019-3 | Ảnh tự chụp không mang nhãn "AI-generated image", không tính vào 4 ảnh AI, có dòng riêng trong `credits.txt`. Vẫn phải `visual_ok` (C-0015-12) | Ảnh thật, nhưng người duyệt vẫn là cửa chốt | `travel.py` | — |
| C-0019-4 | Mỗi cảnh tối đa một ảnh tải lên, **cả hai chiều**: tải tự chụp thì xoá `canh_{N}.*`; tải ảnh AI thì xoá `tu_chup_{N}.*` và bỏ `own_photo`. Thư mục có cả hai cho một cảnh (chép tay) → `travel.py` từ chối với câu § 4.1 | Không mơ hồ ảnh nào lên video | `studio.py`, `travel.py` | — |
| C-0019-5 | Cảnh cuối (`outro`, `teaser`) không nhận ảnh tải lên, đi theo hình cảnh 1 (giữ C-0015-3) | Không đổi luật cảnh cuối | cả hai | — |

Giữ nguyên: C-0001-1/2/3 (header `X-Studio: 1`, Studio không tải mạng), C-0015-1..15, C-0017-*, C-0018-*.

## 7. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung cập nhật | Xong |
|----------|-------------------|------|
| `docs/specs/architecture/capabilities/travel-content.md` | Loại ảnh tự chụp, thứ tự chọn hình, `own_photo`, `credits.txt` | ✅ 2026-12-02 |
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Khối "Ảnh của cảnh" cho travel, `target=own_photo` | ✅ 2026-12-02 |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Bấm gì để tải / thay / bỏ ảnh tự chụp và ảnh AI, lời cam kết, khi nào phải Dựng lại; bảng chọn hình theo loại cảnh: giấy tờ (visa, hộ chiếu) → thẻ chữ (hoặc ảnh tự chụp đã che thông tin), địa danh / món ăn → ảnh tự chụp hoặc hình tự tìm, món ăn → được thêm ảnh AI; dán dòng ghi công trong `post.txt` vào caption | ✅ 2026-12-02 |
| `.claude/CLAUDE.md` § Du lịch → Hình | Một dòng về `tu_chup_N` | ✅ 2026-12-02 |
| `TODO.md` | Mục #72; GĐ 3 vẫn mở | ✅ 2026-12-02 |
| `.env.example` | Không đổi (không biến mới) | — |

## 8. Tiêu chí hoàn thành (DoD)

### 8.1 Bảng quyết định cho code

| # | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|---------|------------------|-----------|
| D-1 | Bình thường | Video visa (trụ cột `ai_images: false`), cảnh 2 `answer`, tải `tu_chup` jpg 2 MB với `rights=1` | 200; có `tu_chup_2.jpg`; `segments[1].own_photo.sha256` = `shasum -a 256` file; `needs_render: true` | `curl` + `jq` + `shasum` |
| D-2 | Lỗi | Như D-1 nhưng thiếu `rights=1`, hoặc thiếu `private_info`, hoặc `private_info=1` | 400 ("Hãy xác nhận ảnh do bạn tự chụp" / "Che hoặc cắt phần đó trên điện thoại rồi tải lại."); không file mới | `curl`, `ls` |
| D-3 | Lỗi | Thiếu header `X-Studio: 1` | 403; không file mới | `curl` |
| D-4 | Biên | File 15 MB + 1 byte; file `.gif`; file `.png` mà nội dung là text | 413/400; không file mới (dùng `_sniff_image` có sẵn) | `curl` |
| D-5 | Bình thường | Sau D-1, `--render-only` trên bản sao | exit 0; khung cảnh 2 là ảnh tự chụp; **không** có nhãn "AI-generated image" ở cảnh 2; `credits.txt` có dòng `Own photo tu_chup_2` | `review_frames.py`, `grep credits.txt` |
| D-6 | Lỗi | Thay `tu_chup_2.jpg` bằng file khác ngoài Studio (băm không khớp), `--render-only` | exit khác 0 trước khi đổi audio; log đúng câu C-0019-2 ở § 4.1 ("❌ Cảnh 2: ảnh tự chụp đã bị đổi ngoài Studio… Việc cần làm: …"); `audio_*.mp3` không đổi | so `shasum` audio trước/sau, `grep` log |
| D-7 | Biên | Cảnh 2 có cả `canh_2.png` và `tu_chup_2.jpg` (chép tay) | `--render-only` từ chối với câu C-0019-4 | log |
| D-8 | Bình thường | Cảnh 2 có `canh_2.png` (ảnh AI, cảnh `ai_ok`), tải `tu_chup` cho cảnh 2 | `canh_2.*` bị xoá, chỉ còn `tu_chup_2.*` | `ls` |
| D-8b | Bình thường | Chiều ngược: cảnh 2 (`ai_ok`) có `tu_chup_2.jpg` + `own_photo`, tải ảnh AI (`target=scene`) | Chỉ còn `canh_2.*`; `own_photo` bị bỏ; `--render-only` không lỗi C-0019-4 | `ls`, `jq`, exit code |
| D-9 | Bình thường | Thay: tải `tu_chup` lần 2 (png) cho cảnh 2 | `tu_chup_2.jpg` mất, có `tu_chup_2.png`; `own_photo.sha256` = băm file mới; `visual_ok` cũ hết hiệu lực (nhãn "Cần xem hình") | `jq`, Studio |
| D-10 | Bình thường | Gỡ: `DELETE …target=own_photo&index=1` | file và `own_photo` mất; dựng lại thì cảnh quay về stock / thẻ chữ / "Thiếu hình" như trước khi tải | `ls`, `jq`, khung hình |
| D-10b | Biên | Idempotent: (a) có `tu_chup_2.jpg` nhưng không có `own_photo` (giả lần tải bị ngắt); (b) có `own_photo` nhưng không có file; (c) không có cả hai | (a), (b): 200, cả file lẫn trường đều mất; (c): 404. Nút "Bỏ ảnh này" hiện ở (a) | `curl`, `ls`, `jq`, Studio |
| D-10c | Hồi quy | Cảnh 2 có stock `pixabay/123` → tải tự chụp → dựng → gỡ → dựng | `seg["stock"]` không đổi suốt quá trình; sau khi gỡ, cảnh 2 dùng lại đúng `pixabay/123` (C-0019-7) | `jq .segments[1].stock` trước/sau |
| D-11 | Biên | Tải `tu_chup` cho cảnh `outro`/`teaser` | 400; không file mới (C-0019-5) | `curl` |
| D-12 | Biên | Cảnh `answer` đang `shares` cảnh trước, tải `tu_chup` | 200; sau dựng cảnh có hình riêng, không còn `shares`; phải xác nhận riêng | `jq`, Studio |
| D-12b | Biên | Cảnh 2 có `tu_chup_2`, cảnh 3 cùng nhịp đang `shares` cảnh 2 | Sau dựng cảnh 3 hiện ảnh tự chụp của cảnh 2 (nhánh `own` trong `render()` nhận cảnh cùng nhịp); `uploaded` của cảnh 2 = true; một lần "Dùng hình này" phủ cả hai | `jq`, khung hình |
| D-13 | Hồi quy | Cảnh `ai_ok = false`, tải ảnh AI (`target=scene`) | Vẫn 400 như hiện nay; `refused_uploads` vẫn chặn `canh_N` chép tay (C-0015-4/5) | `curl`, log |
| D-14 | Hồi quy | 4 cảnh đã có `canh_N`, tải `tu_chup` cho cảnh thứ 5 | 200 (không tính vào giới hạn AI); tải ảnh AI thứ 5 vẫn 400 "tối đa 4 ảnh AI" | `curl` |
| D-15 | Hồi quy | Cảnh có `tu_chup` chưa bấm "Dùng hình này", `--approve` | exit 4, liệt kê cảnh đó (C-0015-12) | exit code |
| D-16 | Hồi quy | "Hình sai, đổi hình khác" ở cảnh có stock (không ảnh tải lên) | `rejected_media` thêm mục, chạy `--render-only` như cũ | `jq` |
| D-16b | Biên | `POST /visual action=reject` ở cảnh có ảnh tải lên (AI hoặc tự chụp) | 400 "Ảnh bạn tải lên thì bấm Bỏ ảnh này"; `rejected_media` không đổi; nút "Hình sai" không hiện trên Studio | `curl`, `jq`, Studio |
| D-17 | Hồi quy | Video travel `format: "story"` thuộc series (`series` khác rỗng) | D-1, D-5 chạy giống hệt; teaser/outro đi theo cảnh 1 | bản sao |
| D-18 | Hồi quy | Video sản phẩm và chủ đề: tải ảnh nhân vật / ảnh sản phẩm | Hành vi không đổi; `target=own_photo` ở video không phải travel → 400 | `curl` |
| D-19 | Hồi quy | `--approve` với Drive giả, có `tu_chup_2.jpg` | File được xử lý như `canh_N` (không bị bỏ sót, không trùng tên `_`) | Drive giả |
| D-20 | Biên | Job đang chạy, tải / gỡ ảnh | 409, không file đổi | `curl` khi đang render |
| D-21 | Biên | JPEG dọc 3000×4000 lưu ngang có EXIF `Orientation=6` + GPS | File lưu đã xoay (cao > rộng), không còn EXIF/GPS; `own_photo.sha256` = `shasum` file đã lưu; khung cảnh trên video đứng đúng chiều | `python -c "PIL.Image.open(...).getexif()"` rỗng, `exiftool`/Pillow, khung hình |
| D-22 | Lỗi | Tải file HEIC | 400 với câu hướng dẫn chọn "Tương thích nhất" / chia sẻ JPG (§ 4); không file mới | `curl` |
| D-23 | Bình thường | Sau D-5, "Dùng hình này" ở cảnh 2 | 200; `visual_ok.file = tu_chup_2.jpg`, `sha256` khớp; nhãn "Cần xem hình" tắt; ảnh hiện trong khung sau dựng (`SCENE_MEDIA`, `_media_name` nhận `tu_chup_`) | `curl`, `jq`, Studio |
| D-24 | Lỗi | `render()` nhận `media[]` `provider: "own"` có `file` = `../x.jpg`, hoặc tên không khớp `OWN_FILE`, hoặc dùng ở cảnh khác nhịp | Từ chối, không gọi `media_problem`/`download_media`, không đổi audio | log, sửa tay `script.json` trên bản sao |
| D-25 | Hồi quy | `GET /videos/<thư mục sản phẩm>/file/tu_chup_1.jpg` (file có thật) | 404 (`OWN_FILE` chỉ cho travel); `SERVED_FILE` không đổi | `curl` |
| D-26 | Bình thường (giao diện) | Mở hộp "Tải ảnh bạn tự chụp" | Ô tick mặc định tắt; nút "Chọn ảnh" bị khoá tới khi đã tick **và** chọn "Không có"; chọn "Có" → câu "Che hoặc cắt phần đó…", không chọn ảnh được | Studio, DevTools |
| D-27 | Bình thường (giao diện) | Cảnh có `subject` thuộc `document_subjects` (vd `visa`) | Hộp thoại có cảnh báo đỏ về số giấy tờ/tên/mặt; cảnh có `subject` món ăn không có cảnh báo này | Studio |
| D-28 | Bình thường | Video có `tu_chup_2`, `--approve` với Drive giả | `post.txt` có dòng "Some photos taken by the creator."; video không có ảnh tự chụp thì không có dòng này | `grep post.txt` |
| D-29 | Biên (giao diện) | Cảnh `ai_ok = false` bấm "Thêm ảnh cho cảnh này" | "Ảnh AI" bị khoá, có câu lý do; "Ảnh tôi tự chụp" bấm được | Studio |
| D-30 | Biên (giao diện) | Vừa tải ảnh, chưa Dựng lại | "Dùng hình này" bị khoá; sau dựng xong thì bật | Studio |
| D-31 | Bình thường (giao diện) | Bấm "Bỏ ảnh này" ở cảnh có stock trước khi tải / cảnh visa không stock | Câu hỏi nói đúng "dùng lại hình tự tìm" / "hiện thẻ chữ" hoặc "thành Thiếu hình" | Studio |
| D-32 | Biên | Tải ảnh tự chụp 600×800, hoặc 4000×3000 (ngang) | 200, có cảnh báo vàng "Ảnh nhỏ/ngang…"; ảnh 1080×1920 không cảnh báo | `curl` + `jq`, Studio |

### 8.2 E2E (Tester, bản sao, edge-tts, không Gemini/Drive/Sheet/TikTok thật)

| # | Kịch bản | Kết quả đạt |
|---|----------|-------------|
| E-1 | Chép thư mục video visa sang thư mục tạm, bật service với `VIDEO_ROOT` trỏ tới đó. Studio → cảnh 2 → "Tải ảnh bạn tự chụp" → tick cam kết → chọn jpg → Dựng lại video → Dùng hình này | Ảnh hiện trong khung 9:16 trước và sau dựng; video không có nhãn AI ở cảnh 2; `credits.txt` đúng |
| E-2 | Cùng video: Thay ảnh bằng png → Dựng lại → nhãn "Cần xem hình" → Dùng hình này | Video có ảnh mới, xác nhận cũ bị bỏ |
| E-3 | Bỏ ảnh → Dựng lại | Cảnh quay về thẻ chữ / "Thiếu hình" như ban đầu |
| E-4 | Video ẩm thực (trụ cột có AI), cảnh `ai_ok`: Tải ảnh AI → Dựng lại | Như cũ: nhãn "AI-generated image", dòng AI trong `credits.txt` |
| E-5 | Video story thuộc series, cảnh `answer` dùng chung hình | Có ô tải; sau tải có hình riêng |
| E-6 | Cửa sổ 375 px (DevTools) | Khối ảnh, nút, hộp cam kết không tràn ngang, bấm được bằng ngón tay (nút ≥ 40 px cao) |
| E-7 | Thư mục gốc (bản trước khi chép) | `original_unchanged: true` theo `sandbox_render` |
| E-8 | Video visa, cảnh có `subject` `visa`: mở hộp tải, thử bấm Chọn ảnh khi chưa tick; tick, chọn "Có"; rồi chọn "Không có" | Cảnh báo đỏ hiện; nút chỉ bật ở lần cuối; ảnh tải được |
| E-9 | Ảnh chụp dọc từ điện thoại (JPEG có `Orientation=6`, có GPS) → tải → Dựng lại | Ảnh đứng đúng chiều trên khung xem trước và video; file trong thư mục không còn GPS |
| E-10 | Cảnh có ảnh AI → tải ảnh tự chụp; rồi tải lại ảnh AI | Mỗi lần chỉ còn một file cho cảnh, dựng không lỗi C-0019-4 |
| E-11 | Ở 375 px: mở "Thêm ảnh cho cảnh này" → hộp cam kết → Thay ảnh (có hỏi xác nhận) → Bỏ ảnh | Mọi nút xếp dọc, bấm trúng bằng ngón tay; câu xác nhận và câu "quay về gì" hiện đủ, không bị cắt |

### 8.3 Cổng chất lượng

- `scripts/selfcheck_layout.py`, `scripts/selfcheck_motion.py` chạy qua.
- Reviewer không còn lỗi mức Bug; Tech Lead đồng ý bề mặt ghi file mới.
- MKTG xác nhận câu cam kết và nhãn bản quyền đủ rõ cho người không rành kỹ thuật.

## 9. Những gì KHÔNG làm

- GĐ 3 DR-0015: nút "Sửa bố cục" cho travel, `script_review` cho travel, lưới ứng viên stock, `--rematch`, thêm/xoá/đổi chỗ cảnh travel. Vẫn mở trong `TODO.md`.
- Nới luật ảnh AI (C-0015-4): ảnh AI vẫn cấm ở giấy tờ, địa danh, trụ cột `ai_images: false`.
- Tải clip (`mp4`/`mov`) cho cảnh travel.
- Việc sau (không làm trong #72):
  - Máy tự phát hiện chữ/mặt người trên ảnh tự chụp; tự chuyển HEIC (cần thư viện thêm).
  - Reviewer vòng 2, Gợi ý #1: `_clean_own_photo` chạy trong `_job_lock`; `upload_staging_image` (async) lấy `_job_lock` ngay trên event loop nên có thể treo service khoảng 0,5 s khi đang chuẩn hoá ảnh tự chụp.
  - Reviewer vòng 2, Gợi ý #2: ICC của ảnh xám (L/LA) vẫn được gắn vào ảnh đã đổi sang RGB.
  - Giao diện 375 px và D-26, D-27, D-29, D-30, D-31, E-6, E-8, E-11: Tester không có trình duyệt tự động, cần người vận hành kiểm trên trình duyệt thật.
  - Nợ kỹ thuật N-1 (Tech Lead): DR làm Soạn bố cục cho travel (GĐ 3 DR-0015) phải đưa `tu_chup_N` và `own_photo.file` vào `_rename_plan.json` (C-0014-1).
- Nhận ảnh lấy trên mạng: câu cam kết nói rõ chỉ ảnh tự chụp. Máy không kiểm được nguồn gốc ảnh (R-1).
- Video sản phẩm / chủ đề; giai đoạn 2 redesign Studio (#71).

## 10. Rủi ro và giả định

| Mã | Nội dung | Ảnh hưởng | Xử lý |
|----|----------|-----------|-------|
| R-1 | Người vận hành tick cam kết nhưng tải ảnh lấy trên mạng | Vi phạm bản quyền, có thể bị TikTok gỡ video | Câu cam kết rõ; `credits.txt` ghi người chịu trách nhiệm; hướng dẫn vận hành nhắc. Máy không kiểm được |
| R-2 | Ảnh hộ chiếu/visa thật lộ số hộ chiếu, tên, mặt | Lộ thông tin cá nhân | Hỏi ngay lúc tải (bắt buộc chọn, § 4.2), cảnh báo đỏ ở cảnh giấy tờ, hỏi lại khi "Dùng hình này". Máy không tự phát hiện chữ/mặt (việc sau) |
| R-4 | JPEG điện thoại có `Orientation` nhưng Pillow không xoay được (EXIF hỏng) | Ảnh nằm ngang | Người vận hành thấy ở khung xem trước, bấm "Thay ảnh"; D-21 kiểm ca thường |
| R-3 | Nhánh #71 GĐ 2 cũng sửa `studio.html` | Xung đột merge | Chạy `branch_observer report --fetch` trước khi Dev bắt đầu |
| A-1 | Ảnh tự chụp không thuộc diện "nội dung do AI tạo"; video vẫn bật nhãn AI vì giọng máy (C-0015-6 không đổi) | — | — |

## 11. Câu hỏi mở cho người dùng

| Mã | Câu hỏi | Đề xuất của BA | Trả lời |
|----|---------|----------------|---------|
| Q-1 | Cho phép loại ảnh mới "Ảnh bạn tự chụp" (ảnh thật, mọi cảnh kể cả visa/hộ chiếu/địa danh, không nhãn AI) không? Không cho thì video visa vẫn chỉ có thẻ chữ, và issue chỉ đạt một phần | Cho phép, kèm tick cam kết mỗi lần tải. Marketing: đồng ý nếu làm đủ 2 mục Chặn (§ 4.2) và có dòng ghi công trong `post.txt` (đã đưa vào DR) | **Cho phép** (người dùng, 2026-12-02) |
| Q-2 | Có giới hạn số ảnh tự chụp mỗi video không? | Không giới hạn cứng (tối đa bằng số cảnh). Marketing: nhắc mềm khi > 4 ảnh tự chụp ("Video nhiều ảnh tĩnh dễ bị lướt qua, cân nhắc giữ clip tự tìm"), không chặn | **Không giới hạn, nhắc mềm khi > 4** (người dùng, 2026-12-02) |
| Q-3 | Hỏi "Có số giấy tờ, tên người hay mặt nhìn rõ không?" ở đâu? | Marketing + BA: hỏi **ngay lúc tải** (bắt buộc chọn, chọn "Có" thì không tải được) và nhắc lại khi "Dùng hình này" (§ 4.2). DR đang viết theo đề xuất này; người dùng có thể chọn chỉ hỏi một chỗ | **Hỏi lúc tải + nhắc lại khi duyệt hình** (người dùng, 2026-12-02) |

## 12. Kết quả

### 12.1 Việc đã làm

| Việc | Trạng thái |
|------|-----------|
| 3a `travel.py` (`OPERATOR_PROVIDERS`, `own_photo_problem`, `refused_uploads`, `build_media`, nhánh `own` trong `render()`, `credits.txt`, mục "GHI CÔNG ẢNH" trong `post.txt`) + `vn.json → media_keywords.document_subjects` | ✅ (2 vòng) |
| 3b `studio.py` (`target=own_photo`, `_clean_own_photo` 2160 px + ICC, `_tmp_` + `fsync` + `os.replace`, thread pool, chặn thư mục cũ, DELETE idempotent, `OWN_FILE`), `studio_travel.py` (`UPLOAD_PROVIDERS`, `SCENE_MEDIA`, `own_warning`, `document_subjects`, trường chi tiết), `studio.html` (§ 4.2) | ✅ (2 vòng) |
| `scripts/selfcheck_travel_media.py` | ✅ cập nhật |
| Tài liệu SSoT § 7 | ✅ 2026-12-02 |

**Lệch so với bản DR trước, đã chấp nhận (reviewer)**: file tạm `_tmp_<tên>` thay cho `.tmp` (Drive bỏ qua tiền tố `_`); thêm thu nhỏ 2160 px và giữ ICC (Gợi ý reviewer vòng 1 #4, #5); thư mục travel cũ chưa có `subject` → 400 (Bug tester vòng 1, Gợi ý reviewer #3); câu HEIC áp cho mọi lần tải. BA đã sửa § 4, § 4.1 cho khớp.

### 12.2 Reviewer

Vòng 1 (nguyên văn):

**Reviewer issue #72 — Chặn 0, Nên sửa 1, Gợi ý 4**

| # | Mức | File:dòng | Vấn đề | Kịch bản lỗi | Đề xuất |
|---|-----|-----------|--------|--------------|---------|
| 1 | Nên sửa | backend/app/web/studio.html `photoBackText` (≈605) | Điều kiện đổi thành `s.has_stock && (s.upload_kind === "own" \|\| !s.ai_first)`, nhưng `travel.build_media` (≈2033, 2039) không dùng lại stock và không tìm lại khi `ai_first` đúng, bất kể loại ảnh tải lên | Video so sánh (`segs[0].compare`), cảnh món ăn `ai_ok`, có stock. Tải ảnh tự chụp → "Bỏ ảnh này": hộp ghi "Cảnh sẽ dùng lại hình tự tìm", dựng xong lại Thiếu hình/thẻ chữ. Sai D-31 | Trả về điều kiện cũ `s.has_stock && !s.ai_first` |
| 2 | Gợi ý | backend/app/api/studio.py ≈791-793 | Câu 400 thêm "Cảnh này vẫn nhận ảnh bạn tự chụp." cho mọi trường hợp, kể cả outro và index ngoài khoảng | POST target=scene index outro: câu nói nhận ảnh tự chụp nhưng own_photo ở đó trả 400 "Cảnh cuối…" | Chỉ thêm câu khi `0 <= index < len` và cảnh không thuộc `END_KINDS` |
| 3 | Gợi ý | studio.py ≈769 (nhánh own_photo) | Thư mục travel cũ (không `subject`) vẫn nhận own_photo; travel.py bỏ qua (uses_subjects sai) | Gọi API trực tiếp: 200, file nằm đó, video không đổi, file lên Drive | Trả 400 khi `not studio_travel.has_checked_pictures(script)` |
| 4 | Gợi ý | studio.py `_clean_own_photo` ≈708-735 | exif_transpose + tobytes + frombytes = 3 bản ảnh trong RAM | 8000×8000 RGBA: đỉnh ~0,75 GB trong uvicorn | Bỏ frombytes (bản sao với info rỗng) hoặc giới hạn cạnh nhỏ hơn cho ảnh tự chụp |
| 5 | Gợi ý | như #4 | Mất ICC profile, ảnh Display P3 iPhone nhạt | | Giữ `icc_profile` khi lưu |

Lệch DR dev báo: đều chấp nhận (file tạm `_tmp_` tốt hơn DR vì Drive bỏ qua `_`; BA sửa câu chữ DR). selfcheck_travel_media: OK. Hợp đồng travel.py ↔ studio_travel.py khớp; C-0019-1..7 đạt; bảo mật đạt; EXIF Orientation=6 + GPS xử lý đúng; hồi quy sản phẩm không đổi.

Vòng 2 (theo người điều phối): **0 Chặn, 0 Nên sửa, 2 Gợi ý** (#1 `_clean_own_photo` trong `_job_lock` / `upload_staging_image` async lấy `_job_lock` trên event loop → treo khoảng 0,5 s; #2 ICC xám gắn vào ảnh RGB). Cả hai ghi vào "Việc sau" § 9. Nên sửa #1 vòng 1 (`photoBackText`) đã trả về điều kiện `s.has_stock && !s.ai_first`.

### 12.3 Tester (nguyên văn `storage/review-72-tester.md`, Vòng 1 và Vòng 2)

Tester #72 (DR-0019): báo cáo

Môi trường: thư mục tạm riêng, VIDEO_ROOT trỏ vào đó, edge-tts, không Gemini/Groq/Drive/Sheet/TikTok (Drive giả bằng patch `drive_upload.upload_video_folder`). Fixture dựng từ mẫu travel cũ + thêm `subject`/`beat`: V (visa, trụ cột prep, hook passport + 2 answer visa + answer airport có stock + outro), F (food, ai_images=true), S (format story, series pho-north-south, có cảnh dùng chung, bridge, teaser, outro). API qua TestClient (Host 127.0.0.1), dựng bằng job `--render-only` thật của Studio. Wikimedia tải qua mạng ($0) cho cảnh không có stock sẵn.
Máy không có trình duyệt tự động (không playwright), nên giao diện (D-26..D-31, E-6, E-8, E-11) là "Cần người kiểm", kèm bằng chứng tĩnh từ studio.html và dữ liệu API.

#### Bảng D

| ID | Mong đợi | Bằng chứng | KQ |
|----|----------|------------|----|
| D-1 | 200, tu_chup_2.jpg, own_photo.sha256 = sha file, needs_render | 200; `tu_chup_2.jpg`; sha khớp file, khác băm byte thô (đã tái mã hoá); needs_render=true; detail: uploaded=true, upload_kind="own" | PASS |
| D-2 | 400 khi thiếu rights / thiếu private_info / private_info=1 | 400 ba thông điệp đúng ("Hãy xác nhận ảnh…", "Hãy trả lời câu hỏi…", "Che hoặc cắt phần đó…"); không file mới | PASS |
| D-3 | 403 thiếu header | 403, không file mới | PASS |
| D-4 | 413/400 | >15 MB = 413; .gif = 400; text giả png = 400; không file mới | PASS |
| D-5 | Cảnh 2 là ảnh tự chụp, không nhãn AI, credits có dòng Own photo | render exit 0; frame cảnh 2 pixel (198,81,38) = màu ảnh, xem khung: không có "AI-generated image" ở (40,170); credits: `- Own photo tu_chup_2.jpg (scene 2, 3)…` | PASS |
| D-6 | Băm lệch: exit != 0, đúng câu C-0019-2, audio không đổi | CLI exit 1 và qua Studio job state=error; log: "❌ Cảnh 2: ảnh tự chụp đã bị đổi ngoài Studio… Việc cần làm…"; sha + mtime 5 audio không đổi; thay lại qua Studio thì dựng lại OK | PASS |
| D-7 | canh_2 + tu_chup_2: từ chối C-0019-4 | exit 1: "❌ Cảnh 2 có cả ảnh AI và ảnh tự chụp. Mở Studio, bấm Bỏ ảnh này…" | PASS |
| D-8 | Tải tự chụp xoá canh_2 | F: canh_2.png -> chỉ còn tu_chup_2.jpg | PASS |
| D-8b | Chiều ngược | chỉ còn canh_2.png, own_photo bị bỏ; render sau đó không lỗi C-0019-4 (E-10) | PASS |
| D-9 | Thay bằng png: jpg mất, sha mới, visual_ok cũ hết hiệu lực | còn `tu_chup_2.png`, sha khớp; sau thay: visual_ok=false, "Dùng hình này" 409 tới khi dựng lại; sau dựng unconfirmed=[2]; visual_ok mới != cũ | PASS |
| D-10 | Gỡ: file + own_photo mất; dựng lại về thẻ chữ/stock | 200; ls rỗng; render: cảnh 2,3 = card, cảnh 4 = wikimedia 31964081 (stock cũ); credits hết dòng Own | PASS |
| D-10b | (a),(b) 200 xoá cả hai; (c) 404; nút hiện ở (a) | (c) 404 "Cảnh này chưa có ảnh tự chụp"; (a) 200, file+field mất, detail trước đó uploaded=true/upload_kind=own; (b) 200. Nút trên giao diện: Cần người kiểm | PASS (dữ liệu), UI Cần người kiểm |
| D-10c | seg["stock"] không đổi suốt tải-dựng-gỡ-dựng | F cảnh 2: stock id 31821804 trước, khi tải, sau dựng, sau gỡ + dựng: không đổi, cảnh quay lại wikimedia; rejected_media None; V cảnh 4 stock 31964081 giữ nguyên qua tải/gỡ | PASS |
| D-11 | 400 cho outro/teaser | 400 "Cảnh cuối dùng lại hình của cảnh 1…" cho outro V, outro S, teaser S; không file mới | PASS |
| D-12 | Cảnh `shares` nhận ảnh riêng, bỏ shares | S cảnh 4: upload 200, dựng: shares None, media riêng (frame (38,92,188) khác cảnh 3 (198,81,38)); cần xác nhận riêng (unconfirmed [1,3,4]) | PASS |
| D-12b | Cảnh cùng nhịp hiện ảnh của cảnh 2; một lần "Dùng hình này" phủ cả hai | S: cảnh 4 shares=2, frame y hệt cảnh 3; V: cảnh 2,3 cùng media; ok một cảnh -> unconfirmed rỗng cho cả hai; uploaded cảnh chủ = true, cảnh share = false | PASS |
| D-13 | AI ở cảnh ai_ok=false vẫn 400; canh_N chép tay vẫn bị chặn | API 400 (không file); chép canh_2.png vào V: render-only exit 1 "ảnh canh_2.png không dùng ảnh AI được…" | PASS |
| D-14 | 4 AI + tự chụp thứ 5 = 200; AI thứ 5 = 400 | clone 8 cảnh: AI idx0..3 = 200, idx4 = 400 "tối đa 4 ảnh AI"; tự chụp ở cảnh thứ 6, 7 = 200 | PASS |
| D-15 | --approve exit 4 liệt kê cảnh | CLI `--approve` exit 4 "Còn cảnh 4 chưa xác nhận hình"; `--skip-approval` cũng exit 4 ("2, 3, 4"); API approve 409; post.txt không tạo | PASS |
| D-16 | Reject stock: ghi rejected_media + render-only | F hook: 200, job done, rejected_media [["wikimedia","30083147"]], stock mới 138097988 | PASS |
| D-16b | reject ở ảnh tải lên: 400 | 400 "Ảnh bạn tải lên thì bấm Bỏ ảnh này"; rejected_media None. Nút ẩn trên UI: Cần người kiểm | PASS (API), UI Cần người kiểm |
| D-17 | Story + series: D-1, D-5 giống hệt, teaser/outro theo cảnh 1 | S: tải cảnh 3, dựng: cảnh 3,4 own, bridge/teaser/outro vẫn media 0 (stock hook); credits "Own photo tu_chup_3.jpg (scene 3, 4)"; frame cảnh 3 đúng ảnh | PASS |
| D-18 | Video sản phẩm không đổi; own_photo ở sản phẩm 400 | fixture sản phẩm tối thiểu (không có mẫu thật): own_photo 400 "Chỉ video du lịch…"; target=scene lưu canh_1.jpg; target=product lưu anh_sp_1.jpg + product.json; DELETE own_photo 400; detail 200 | PASS (fixture tự dựng, không có video sản phẩm thật) |
| D-19 | --approve Drive giả xử lý tu_chup_N như canh_N | danh sách giả: V có `tu_chup_2.jpg`, F có `canh_2.png`; `_the_*`, `img_*` bị bỏ như cũ; `_tmp_tu_chup_1.jpg` bị bỏ (tiền tố _) | PASS |
| D-20 | Job đang chạy: 409, không file đổi | POST và DELETE trong lúc render: 409, 409; tu_chup* không đổi | PASS |
| D-21 | JPEG 4000x3000, Orientation=6 + GPS | file lưu 3000x4000, getexif() rỗng, GPS IFD rỗng, không còn "SecretCam"/"Exif" trong byte; sha khớp; frame video: dải magenta (đánh dấu cạnh trái của ảnh lưu) nằm ở ĐẦU khung, ảnh đứng đúng chiều | PASS |
| D-22 | HEIC 400 + câu hướng dẫn | 400 đúng câu "Máy chưa đọc được ảnh HEIC…Tương thích nhất…" | PASS |
| D-23 | Dùng hình này: visual_ok.file=tu_chup_2.jpg, sha khớp; "Cần xem hình" tắt; ảnh hiện | 200; visual_ok file + sha khớp; unconfirmed []; detail visual_ok=true; own_image=true, media_file hiện sau dựng (SCENE_MEDIA nhận tu_chup_) | PASS |
| D-24 | render() từ chối media own sai tên/../khác nhịp | gọi `travel.render` trên bản sao: `../x.jpg`, `tu_chup_2.gif`, `page` khác rỗng: ValueError C-0019-2 "tên file hoặc cảnh không hợp lệ"; dùng ở cảnh khác nhịp: "ảnh của cảnh khác" | PASS |
| D-25 | /files/tu_chup_1.jpg ở thư mục sản phẩm 404 | 404 (file có thật); đối chứng canh_1.jpg và anh_sp_1.jpg = 200; ở travel tu_chup_2.jpg = 200 image/jpeg | PASS |
| D-26 | Hộp tick mặc định tắt; Chọn ảnh khoá tới khi tick + "Không có" | Mã studio.html 640-658: checkbox không `checked`, `pick` có `disabled`, `sync` chỉ bật khi rights.checked && priv==="0". Chưa chạy trên trình duyệt | Cần người kiểm |
| D-27 | Cảnh báo đỏ ở cảnh visa; món ăn không có | API: document_warning = true cho cảnh passport/visa (V idx0,1,2), false cho airport và mọi cảnh food; mã dùng `banner bad`. Hiển thị thật chưa xem | Cần người kiểm |
| D-28 | post.txt có "Some photos taken by the creator." khi có ảnh tự chụp, không có khi không | V có tu_chup: post.txt có mục "GHI CÔNG ẢNH" + câu; F không có ảnh tự chụp: không có câu, có dòng nhãn AI | PASS |
| D-29 | Cảnh ai_ok=false: "Ảnh AI" khoá | API: ai_ok=false ở cảnh visa; khoá UI chưa xem | Cần người kiểm |
| D-30 | "Dùng hình này" khoá khi chưa dựng | Server: ok trước dựng = 409; mã có `locked && !s.visual_ok` + hint. UI chưa xem | PASS (server), UI Cần người kiểm |
| D-31 | Câu hỏi "Bỏ ảnh này" nói đúng quay về đâu | Mã 610-612 có ba câu; dữ liệu has_stock/ai_ok đúng. Chưa bấm thật | Cần người kiểm |
| D-32 | Cảnh báo vàng ảnh nhỏ/ngang; 1080x1920 không | 600x800: own_warning=true; 4000x3000: true; 1080x1920: false | PASS |

#### Bảng E

| ID | Kết quả | Ghi chú |
|----|---------|---------|
| E-1 | PASS phần API/dựng; UI Cần người kiểm | tải jpg -> dựng lại -> Dùng hình này -> duyệt (fake Drive); video không nhãn AI ở cảnh 2; credits đúng. Khung 9:16 trước/sau dựng trong Studio chưa xem trên trình duyệt |
| E-2 | PASS | Thay bằng png (frame cảnh 2 = xanh (27,90,196) đúng ảnh mới), xác nhận cũ bị bỏ, "Cần xem hình" (unconfirmed [2]) cho tới khi ok |
| E-3 | PASS | Bỏ ảnh -> dựng: quay về thẻ chữ (cảnh 2,3) và stock cũ (cảnh 4) như ban đầu |
| E-4 | PASS | F: ảnh AI -> frame có nhãn "AI-generated image" ở góc trái trên; credits có dòng AI; post.txt có dòng ảnh AI |
| E-5 | PASS (API) | S: cảnh answer dùng chung hình nhận upload (200), sau dựng có hình riêng; ô tải trên giao diện: Cần người kiểm |
| E-6 | Cần người kiểm | 375 px cần trình duyệt |
| E-7 | PASS | `sandbox_render.py` trên mẫu travel thật: `original_unchanged: true`, status review, exit 0 |
| E-8 | Cần người kiểm | Phần dữ liệu (document_warning, ràng buộc server khi private_info=1/thiếu rights) PASS; thao tác trên hộp thoại chưa chạy |
| E-9 | PASS | = D-21, kể cả khung video |
| E-10 | PASS | AI -> tự chụp -> AI: mỗi lần chỉ còn 1 file; dựng không lỗi C-0019-4; khung tự chụp không nhãn AI, khung AI có nhãn |
| E-11 | Cần người kiểm | 375 px |

#### Ca thêm ngoài DR
- Ảnh webp, PNG RGBA, PNG palette, JPEG CMYK: 200 hết, định dạng gốc giữ. Cạnh 10000 px: 400 "cạnh dài tối đa 8000". Body rỗng: 400. Index -1: 400. Không còn `_tmp_*` sau các ca này.
- 4 upload đồng thời cùng cảnh: cả 4 trả 200, kết quả còn 1 file và own_photo.sha256 khớp file (không có file mồ côi).
- Thư mục emoji/traversal trong URL: 404.
- Selfcheck: `selfcheck_layout.py` ALL OK, `selfcheck_motion.py` ALL OK, `selfcheck_travel_media.py` OK.
- Hồi quy: `/api/creator/videos` 200; `/api/studio/videos` liệt kê đủ 5 thư mục, nhãn đúng.
- Không có file lạ trong worktree: chỉ xoá `storage/travel_cache` (cache tìm ảnh do chính lần chạy test tạo, gitignored).

#### Bug / lưu ý
1. (Nhẹ) Thư mục travel cũ không có `subject` (đúng mẫu `20261120_151111_travel_vn_en-us_do-americans-need-a-visa-for-vietnam`) vẫn nhận `POST …target=own_photo` (200, ghi `tu_chup_2.jpg` + `own_photo`, needs_render=true). Dựng lại thì `build_media` bỏ qua cả thư mục (không `uses_subjects`), ảnh KHÔNG vào video, credits không có dòng Own photo, không báo gì. Ảnh AI ở thư mục cũ bị chặn 400 (ai_ok không true). Tái hiện: chép mẫu cũ vào VIDEO_ROOT/travel, `POST /api/studio/videos/<f>/image?target=own_photo&index=1&rights=1&private_info=0` với JPEG, rồi `demo.py --render-only <f>`: `media[]` không có provider `own`. Đề xuất: Studio trả 400/409 cho thư mục không có subject (giống `legacy_pictures`), hoặc giao diện ẩn nút.
2. Không có mẫu video sản phẩm thật nên hồi quy D-18/D-25 dùng fixture tự dựng tối thiểu (không dựng video sản phẩm).

#### Vòng 2 (sau sửa: thu nhỏ 2160 px, threadpool, fsync, chặn thư mục cũ, câu lỗi mới)

Môi trường như vòng 1 (thư mục tạm, edge-tts, Drive giả bằng patch `upload_video_folder`, không Gemini/Groq/Sheet/TikTok). Fixture: mẫu travel cũ + thêm `subject` cho thư mục mới; bản không có `subject` cho ca thư mục cũ.

| ID | Bằng chứng | KQ |
|----|-----------|----|
| Bug vòng 1 (thư mục cũ) | own_photo ở thư mục không subject: 400 "Video cũ chưa có Chủ đề hình, chưa nhận ảnh riêng. Tạo lại video từ Sheet."; không có file tu_chup nào | PASS (đã sửa) |
| Index ngoài khoảng | -1 và 99: 400 "Số cảnh không hợp lệ" | PASS |
| D-2/D-3/outro | thiếu rights / private_info=1 / -1: 400; thiếu X-Studio: 403; outro: 400 câu cũ | PASS |
| D-21/E-9 | JPEG 4000x3000, Orientation=6, GPS: lưu 1620x2160 (cạnh dài 2160), getexif() rỗng, GPS rỗng, không còn "SecretCam"/"Exif"/xmp; sha khớp byte đã lưu. Ảnh có dải magenta ở mép trái sensor: sau dựng, magenta nằm ở ĐẦU khung 1080x1920, phần còn lại xanh: đúng chiều | PASS |
| Thu nhỏ | 3000x2000 có ICC: 2160x1440, icc_profile còn; 600x800: không phóng to; PNG/WEBP RGBA 5000x2500: 2160x1080, giữ định dạng; rác/rỗng: 400; không còn `_tmp*` | PASS |
| D-5 | render-only exit 0; media cảnh 2 provider `own` (tu_chup_2.jpg); credits "Own photo tu_chup_2.jpg (scene 2)…"; audio sha+mtime không đổi | PASS |
| D-6 | đổi byte tu_chup_2.jpg: exit 1 "❌ Cảnh 2: ảnh tự chụp đã bị đổi ngoài Studio… Việc cần làm: …"; audio không đổi; khôi phục thì dựng lại exit 0 | PASS |
| D-7 | canh_2.png + tu_chup_2.jpg: exit 1 "❌ Cảnh 2 có cả ảnh AI và ảnh tự chụp. Mở Studio, bấm Bỏ ảnh này…" | PASS |
| Luồng chính | tải -> render-only -> API approve 409 (liệt kê cảnh 1,2,3) -> "Dùng hình này" cảnh 1..3 (200, visual_ok.sha = sha file) -> `--approve` (Drive giả) exit 0, post.txt có "GHI CÔNG ẢNH / Some photos taken by the creator." | PASS |
| D-19 | danh sách Drive giả: có `tu_chup_2.jpg`, không có `_the_*`, `img_*`, `_scene_*` | PASS |
| Hồi quy sản phẩm | target=scene (canh_1) và product (anh_sp_1) với JPEG 5000x4000 có EXIF/GPS: file lưu GIỐNG HỆT từng byte, vẫn 5000x4000, không bị thu nhỏ; own_photo ở sản phẩm 400 | PASS |
| X-Studio/traversal | thiếu header 403; `..%2F..%2Fetc`, `%2e%2e`, `sp1%2F..%2Fsp1`, files/..%2Fscript.json: 404; /api/creator/videos 200; /api/studio/videos 200 | PASS |
| Đồng thời | 4 upload cùng cảnh: 200 x4, còn 1 file, sha trong script.json khớp file | PASS |
| threadpool / fsync | có trong code studio.py; TestClient không đo được độ phản hồi event loop | Cần người kiểm (chỉ đọc code) |
| Selfcheck | layout ALL OK, motion ALL OK, travel_media OK | PASS |
| UI (D-26..D-31, E-6, E-8, E-11) | chưa có trình duyệt tự động; không đổi so với vòng 1 | Cần người kiểm |

Không có FAIL mới. Hồi quy sản phẩm dùng fixture tối thiểu (không có video sản phẩm thật). Thư mục tạm đã dọn.

### 12.4 Còn mở

- Giao diện (D-26, D-27, D-29, D-30, D-31, E-6, E-8, E-11) và màn 375 px: "Cần người kiểm" trên trình duyệt thật.
- Hồi quy sản phẩm (D-18, D-25) mới chạy trên fixture tối thiểu, chưa có video sản phẩm thật.

## 13. Liên quan

- DR-0015 (§ 4.3 luật AI, § 4.5 GĐ 3, § 4.9 `visual_ok`), DR-0017 (thẻ chữ), DR-0014 (Soạn bố cục), DR-0018 (soát lời).
- Code: `backend/app/api/studio.py` (`_upload_image`, `delete_image`, `check_visual`, `SERVED_FILE`), `backend/app/api/studio_travel.py`, `backend/app/web/studio.html` (`travelVisualMarkup`, `pickImage`, `removeSceneImage`), `travel.py` (`ai_ok`, `refused_uploads`, `build_media`, `ai_media_problem`, credits), `demo.py` (`_scene_image_file`).
- Issue #72; #71 (redesign Studio).
