# DR-0029: Hàng tôi đã mua (GĐ 1): video sản phẩm dựng từ ảnh/clip tự quay

| Mục | Nội dung |
|-----|----------|
| Trạng thái | ✅ Đã duyệt (bản 2, đã gộp review MKTG + Tech Lead ngày 2026-12-23) |
| Ngày | 2026-12-23 |
| Đề xuất | BA (issue #144, cấp M) |
| Duyệt | Người dùng, 2026-12-23 (Q-1…Q-11 theo đề xuất BA) |

Số DR giữ theo skill `dr-draft` ngày 2026-12-23 (fetch thành công, số lớn nhất mọi ref/worktree: DR-0028).

**Phụ thuộc (chặn #144).** DR này chỉ triển khai **sau hoặc cùng lúc** với hai lỗi có từ trước, người dùng quyết sửa riêng hay gộp (Q-11):

| Issue | Lỗi | Vì sao chặn |
|-------|-----|-------------|
| #145 | `demo.py` tìm staging ở `VIDEO_ROOT/studio-logs/staging` thay vì `storage/studio-logs/staging`: ảnh tải ở màn Tạo mới bị mất, staging không được dọn | `tu_quay_*` đi qua đúng kho staging này |
| #146 | Toạ độ GPS của clip cảnh 1 lọt vào `video.mp4` (Tech Lead đã đo: `location +10.7769+106.7009` còn), thiếu `-map_metadata -1` ở bước nối | Clip tự quay là nguồn GPS chính |

Phần làm sạch metadata **lúc tải** `tu_quay_*` (remux, C-0029-1) vẫn thuộc DR này.

## 1. Bối cảnh

**Vấn đề gốc.** Định hướng mới (2026-12-21): kênh chỉ giới thiệu hàng người vận hành **đã mua**, tự chụp/quay khi cầm, mặc, bóc hàng; AI chỉ lo kịch bản, giọng, phụ đề, dựng. Video sản phẩm hiện chỉ dùng ảnh nền tảng (issue #144: 3/3 video trên máy, 0 clip).

**Đã có sẵn** (dùng lại):

| Có sẵn | Ở đâu | Dùng cho DR này |
|--------|-------|-----------------|
| Làm sạch ảnh tự chụp: xoay EXIF, bỏ EXIF/GPS, thu về 2160 px | `studio.py` `_clean_own_photo` (DR-0019, chỉ travel) | Mọi ảnh sản phẩm tải lên |
| Clip theo cảnh `canh_{i+1}.mp4/.mov`, 15 MB, đọc thử 1 khung | `POST /videos/{f}/clip` (DR-0020) | Giữ nguyên; kiểm clip dùng chung `probe_clip` |
| Clip trong cảnh: lấy từ đầu clip đúng bằng độ dài cảnh, ngắn quá thì chậm tối đa 1,6× (`MAX_SLOWDOWN`), tiếng gốc bỏ | `video_motion.py` | Clip tự quay dựng y như vậy |
| Chọn ảnh cho cảnh trong bước soạn bố cục | `segments[i].image_slot`, `_scene_plan` (DR-0014) | Mẫu cho `own_media` |
| Kho ảnh chờ khi tạo mới | `storage/studio-logs/staging/`, `_localize_images` (DR-0007) | Thêm file tự quay (sau #145) |
| Hộp tick lúc Duyệt | C-0025-11 (nhãn "Nội dung do AI tạo") | Dùng lại cho video có trải nghiệm (Q-7) |

**Thiếu** (sự thật đã kiểm):

1. `demo._load_image` mở ảnh không `ImageOps.exif_transpose` → ảnh dọc điện thoại (EXIF Orientation 6) ra nằm ngang; `Image.open` không đóng file. Ảnh sản phẩm (`target=product`, `/staging-image`) không bỏ GPS.
2. Clip chỉ tải được **sau** khi dựng lần đầu (409 khi có `stage`, C-0014-9) → kịch bản viết trước, hình lắp sau, lời không khớp hình.
3. AI không nhìn hình: chỉ biết nhãn + ghi chú người vận hành gõ.
4. Prompt `generate_script` cấm "mình đã dùng/đã thử" trừ khi Ghi chú nói rõ; `suggest_concepts` và review DR-0024 coi mọi trải nghiệm là bịa → không có chỗ nhập trải nghiệm thật có cấu trúc.
5. `video_motion.py:224` chạy `delogo` (`GEMINI_MARK`) với **mọi** clip 720×1280 → clip tự quay nén 720p bị nhoè góc dưới phải.
6. `_scene_plan` (`demo.py` ~1947): `canh_{i+1}.*` ảnh chỉ dùng cho cảnh `story`; clip `canh_{i+1}.mp4/.mov` thắng mọi thứ ở bước dựng.
7. Bấm "Xem trước" lại gọi `_clear_staging` (`studio.py:139`) → xoá file đã tải, `/create` sau đó trỏ file không còn.

**Ràng buộc ngoài.** Không đụng `app.html` hay scope TikTok (đang xét duyệt). Kênh chưa có quyền affiliate (`TODO.md`). Nguồn bên thứ ba, **chưa đối chiếu văn bản chính thức TikTok**: TikTok Shop VN siết video chỉ có sản phẩm tĩnh, không người thật (phunuonline.com.vn); AIGC không được đổi kích thước/màu/công dụng sản phẩm (digitalshaheens.com). Người dùng đối chiếu trước khi đầu tư GĐ 2 (R-7, Q-9); không chặn GĐ 1. DR này không cho AI vẽ lại sản phẩm hay tạo cảnh dùng giả.

**Chi phí.**

| Việc | Tốn gì | Nguồn |
|------|--------|-------|
| Tải, làm sạch ảnh, remux/kiểm clip, dựng | $0 (Pillow, FFmpeg trên máy) | code |
| Viết kịch bản có danh sách hình đã quay | Groq: **không thêm lượt**; prompt dài thêm tối đa 12 dòng + trải nghiệm ≤ 500 ký tự | `generate_script` |
| Gợi ý mở đầu (DR-0022), review (DR-0024) | Như hiện nay (1-2 lượt Groq; review dùng `claude -p`, quota chưa rõ) | DR-0022, DR-0024 |
| Giọng đọc | Không đổi (edge $0 hoặc Gemini 10 lượt/ngày) | `CLAUDE.md` |
| Drive | Đề xuất **không** tải `tu_quay_*` (Q-3) → 0 thêm. Nếu tải: tới 150 MB/video (10 × 15 MB); Tech Lead ước ≈ 450 MB/ngày ở 3 video/ngày mức tối đa, 15 GB miễn phí đầy sau ~1 tháng (chưa đo) | Q-3 |

Tổng: **$0, 0 lượt Gemini thêm, 0 lượt Groq thêm**. Clip 15 MB dài bao nhiêu giây: chưa rõ, Tester đo ở E-3 (4K và 1080p).

## 2. Quyết định

**Thêm khối "Hàng tôi đã mua (hình/clip tôi tự quay)" vào màn tạo video sản phẩm: tải tối đa 10 ảnh/clip trước khi viết kịch bản, mỗi file một nhãn + ghi chú ngắn, lưu thành `tu_quay_N.*` (tên không theo vị trí cảnh), ảnh được làm sạch EXIF/GPS, clip được remux bỏ metadata ngay lúc tải; phải tick 3 ô xác nhận (tự quay / tự bỏ tiền mua / không lộ thông tin riêng). Groq gán file cho cảnh qua `segments[i].own_media`, người vận hành đổi ở bước soạn bố cục. Ô "Trải nghiệm thật" là nguồn duy nhất cho câu ngôi thứ nhất và không bao giờ nới ràng buộc ở `notes`. Thiếu hình tự quay ở mở đầu chỉ nhắc (bố cục + hộp xác nhận lúc Duyệt), không chặn.**

Chia hai đợt merge (cùng nhánh hoặc 2 PR, Q-10):

- **1a** "Hình tự quay": tải + làm sạch, 3 ô xác nhận, `own_media`, gán cảnh, bố cục, cảnh báo. Không đổi luật ngôi thứ nhất.
- **1b** "Trải nghiệm thật": 3 ô trải nghiệm, luật prompt/review C-0029-3, luật "điểm chưa ưng", tick nhãn AI lúc Duyệt, (tuỳ Q-5) đổi HEIC bằng `sips`.

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | File tự quay `tu_quay_N.*` + `segments[i].own_media = N`, tải ở màn tạo mới | ⭐ | Tên file không đổi khi đổi thứ tự cảnh → không phá C-0014-1, `--continue` không đổi tên file này; mẫu giống `image_slot` đã chạy |
| B | Cho tải `canh_N.mp4` ngay lúc soạn bố cục (gỡ C-0014-9 cho clip) | | Phải thêm clip vào `_rename_plan.json`, rủi ro ghép sai hình khi bị ngắt; trái C-0014-1/9 |
| C | Giữ nguyên luồng, chỉ sửa EXIF + hướng dẫn "dựng xong rồi tải clip từng cảnh" | | Ít code nhất nhưng kịch bản vẫn viết mù (vấn đề 2, 3 còn nguyên) |
| D | AI nhận diện clip (vision) để tự viết | | Ngoài phạm vi; quota chưa rõ; AI không được đoán trải nghiệm |

## 4. Thay đổi cấu trúc

### 4.1 Dữ liệu

| Chỗ | Trước | Sau | Lý do |
|-----|-------|-----|-------|
| `product.json → own_media` | Không có | Tối đa 10 `{n, file, type: image\|clip, label, note, sha256}`. `label` ∈ `boc_hang`, `cam_tay`, `mac_dung`, `can_chat_lieu`, `kich_thuoc`, `chua_ung`, `khac` (hiển thị: "Bóc hàng", "Cầm trên tay", "Mặc / dùng thử", "Cận chất liệu", "Kích thước (đặt cạnh vật quen)", "Điểm chưa ưng", "Khác"). `note` 1 dòng ≤ 80 ký tự. **`file` và `sha256` do server tự đặt**, client chỉ gửi `n`, `label`, `note` | Có `own_media` không rỗng = chế độ "Hàng tôi đã mua"; chặn chép file tuỳ ý (Tech Lead #6) |
| `product.json → own_media_ack` | Không có | `{self_shot, self_bought, no_private_info: true, at}` | 3 ô xác nhận (C-0029-2) |
| `product.json → experience` (1b) | Không có | `{duration, liked, disliked}` mỗi ô ≤ 200 ký tự, tổng ≤ 500; `experience_true: true` khi có ô nào | Nguồn duy nhất cho câu ngôi thứ nhất (C-0029-3) |
| `segments[i].own_media` | Không có | Số `n` có trong `own_media`, hoặc không có | Gán hình; đi theo cảnh khi đổi thứ tự; tính vào `layout_hash` |
| File `tu_quay_{1..10}.{jpg,png,webp,mp4,mov}` | Không có | Staging lúc tạo (đường tuyệt đối trong spec, sau #145), `demo.py` chép vào thư mục video. Server chỉ nhận tên khớp `^tu_quay_([1-9]\|10)\.(jpg\|png\|webp\|mp4\|mov)$`; thêm vào `SERVED_FILE` | Tên cố định theo `n` |

Thứ tự hình của một cảnh không phải `cta` (khớp code `_scene_plan` + `video_motion`): clip `canh_{i+1}.mp4/.mov` (tải sau khi dựng, DR-0020) → `own_media` (băm khớp) → `image_slot` → xoay vòng `anh_sp_*`. Ảnh `canh_{i+1}.png` vẫn chỉ cho cảnh `story` như cũ. Khi clip `canh_{i+1}` đang che `own_media` của cảnh đó, Studio ghi trên cảnh: "Cảnh này đang dùng clip tải sau khi dựng, không dùng hình tự quay N" (Tech Lead #5).

### 4.2 Luồng

```
Studio "+ Tạo video mới" (sản phẩm) → Xem trước
 → khối "Hàng tôi đã mua": "Chọn hình/clip" (chọn nhiều / kéo thả), mỗi file: xem trước trong trình duyệt,
   nhãn, ghi chú (gợi ý mờ + đếm ký tự), "Bỏ file này"; một file lỗi không làm mất file khác
   tải: stream có trần → _tmp_<rand> → ảnh: _clean_own_photo; clip: magic + probe_clip + remux bỏ metadata
   (probe/remux ngoài khoá) → os.replace dưới _job_lock + _no_job_or_409
 → 3 ô xác nhận; (1b) 3 ô trải nghiệm + tick "Những điều trên là thật"
 → [tuỳ chọn] Gợi ý 3 kịch bản mở đầu: Groq nhận nhãn + ghi chú (+ trải nghiệm ở 1b), bọc _fence
 → POST /create → demo.py --create-json: chép tu_quay_* + băm, Groq viết cảnh theo danh sách, trả own_media mỗi cảnh
 → stage=script_review: mỗi cảnh "Hình cho cảnh này: [Hình tự quay 2 – Cầm trên tay] / [Ảnh từ link]"; PUT /layout
 → --continue dựng; clip tự quay không qua delogo
 → Duyệt: hộp xác nhận nếu cảnh 1 không dùng hình tự quay; (1b) tick nhãn AI nếu có trải nghiệm
```

Bấm "Xem trước" lại: giao diện xoá các ô tự quay cùng lúc server dọn staging; `/create` trả 400 "File tự quay N không còn, hãy tải lại" nếu thiếu file (Tech Lead #4).

## 5. Kế hoạch công việc

| # | Việc | Vai trò | Đợt | Vị trí |
|---|------|---------|-----|--------|
| 0 | Sửa #145, #146 (issue riêng hoặc gộp, Q-11) | Dev | trước 1a | `demo.py`, `video_motion.py` |
| 1 | DR này, trả lời Q-1…Q-11 | BA, người dùng | — | `docs/decision-records/` |
| 2a | Ảnh: `/staging-image` `target=product` qua `_clean_own_photo`; `_load_image` dùng `with Image.open(...) as im: exif_transpose(im).convert("RGB")`, giữ 2160 px | Dev | 1a | `studio.py`, `demo.py` |
| 2b | API `POST/DELETE /staging-own-media?n=` (stream có trần, `_tmp_<rand>`, remux clip `-map 0:v:0 -c copy -map_metadata -1 -map_chapters -1` giữ displaymatrix xoay, `os.replace` dưới khoá); `CreateVideoRequest` thêm `own_media` (n, label, note), `own_media_ack`; 400 nêu đúng ô thiếu; `/create` 400 khi thiếu file; `PUT /layout` chỉ đổi `own_media` khi trường có trong `model_fields_set`; `SERVED_FILE`; cảnh báo trong `video_detail` | Dev | 1a | `studio.py` |
| 2c | `demo.py`: chép `tu_quay_*` + băm; prompt danh sách hình (bọc `_fence` ở cả 4 prompt: `generate_script`, `--rewrite`, `suggest_concepts`, review), luật cảnh 1 ưu tiên `cam_tay`/`can_chat_lieu`/`kich_thuoc`, `boc_hang` để cảnh 2; kiểm/điền `own_media`; `_scene_plan` dùng `own_media`; cờ `own` bỏ `delogo` cho `tu_quay_*`; `layout_rules` + `layout_hash` gồm `own_media` | Dev | 1a | `demo.py`, `video_motion.py`, `layout_rules.py` |
| 2d | Giao diện khối tải, huy hiệu từng cảnh, tối đa 1 dòng cảnh báo/cảnh kèm nút việc tiếp, hộp xác nhận Duyệt, chữ "chỉ lấy đoạn đầu clip bằng độ dài cảnh, tiếng trong clip tắt" | Dev | 1a | `studio.html` |
| 2e | Trải nghiệm: 3 ô + tick "là thật", luật C-0029-3 trong prompt + `script_review.py`, luật "điểm chưa ưng", tick nhãn AI lúc Duyệt (Q-7), HEIC→JPEG bằng `sips` (Q-5) | Dev | 1b | `demo.py`, `script_review.py`, `studio.py`, `studio.html` |
| 3 | Soát diff theo C-0029-*, C-0014-1, C-0001-3 | Reviewer | 1a, 1b | — |
| 4 | Soát tải lên (trần, file rác, metadata, khoá job, đường dẫn) | Tech Lead | 1a | — |
| 5 | Bảng D-n, E-n trên bản sao, Groq giả hoặc 1 lượt thật, edge-tts | Tester | 1a, 1b | thư mục tạm |
| 6 | Xem giao diện + hướng dẫn với người không code | MKTG | 1a, 1b | — |
| 7 | SSoT § 8, mục Kết quả; ghi nhật ký `own_media` / có-không "điểm chưa ưng" vào `TODO.md` §4 để so khi ≥ 3 video mỗi nhóm | BA | sau mỗi đợt | — |

2a, 2b, 2c, 2d không sửa chung file (2a và 2b cùng `studio.py` nhưng khác hàm; nếu chạy song song thì gộp 2a phần `studio.py` vào 2b).

## 6. Rủi ro và giả định

| Mã | Nội dung | Ảnh hưởng | Xử lý |
|----|----------|-----------|-------|
| R-1 | Clip iPhone mang toạ độ | Riêng tư | Remux lúc tải (C-0029-1) + #146 ở bước nối (C-0029-5); D-12 kiểm cả `tu_quay_*` và `video.mp4` |
| R-2 | Clip bóc hàng trúng nhãn vận đơn (tên, SĐT, địa chỉ) | Riêng tư | Ô xác nhận (3) bắt buộc; hướng dẫn: bóc/úp nhãn trước khi quay. Máy không tự nhận ra |
| R-3 | Giọng AI đọc "mình dùng 2 tuần" trên hình thật | Người xem hiểu là người thật nói | Chỉ đọc điều có trong ô trải nghiệm; tick nhãn AI lúc Duyệt (Q-7); có người dẫn AI thì C-0025-1 vẫn chặn |
| R-4 | Groq gán sai/thiếu `own_media` | Hình không khớp lời | C-0029-4; người vận hành đổi ở bố cục |
| R-5 | 15 MB quá ngắn với clip 4K | Phải cắt clip | Hướng dẫn quay 1080p 30 fps, cắt 5–10 s; Q-2; E-3 |
| R-6 | CapCut bỏ qua clip (#124) | Bản CapCut thiếu hình tự quay | Ngoài phạm vi; ghi phụ thuộc trong spec `capcut-edit` |
| R-7 | Chính sách TikTok Shop VN về video "không người thật"/AIGC chưa đối chiếu văn bản chính thức | Có thể ảnh hưởng cả chiến lược ngách | Việc của người dùng (Q-9), không chặn Dev GĐ 1 |
| R-8 | Ô trải nghiệm bị dùng để hứa công dụng ("hết đau lưng") | Gỡ video / khoá affiliate | C-0029-3: `experience` không nới `notes`; review gắn cờ; chữ nhắc dưới ô |
| R-9 | Clip HDR/Dolby Vision iPhone ra màu nhạt | Video xấu | Q-6; kiểm ở E-1 với clip HDR thật |
| A-1 | iPhone mặc định HEIC/HEVC 4K. Hướng dẫn: Cài đặt > Camera > Định dạng > "Tương thích nhất"; Quay video > 1080p HD 30 fps; tắt "Video HDR". AirDrop tự đổi HEIC sang JPEG: **chưa kiểm**, Tester thử trước khi ghi vào hướng dẫn | — | HEIC bị từ chối với câu chỉ cách sửa, trừ khi Q-5 = có |
| A-2 | Groq đọc được nhãn tiếng Việt và trả `own_media` dạng số | — | Kiểm ở D-6, D-7 |

## 7. Ràng buộc mới

| Mã | Ràng buộc | Lý do | Phạm vi | Gỡ khi |
|----|-----------|-------|---------|--------|
| C-0029-1 | Mọi ảnh người vận hành tải cho video sản phẩm (`anh_sp_*`, `tu_quay_*`, staging) qua `_clean_own_photo` trước khi ghi đĩa; mọi clip `tu_quay_*` được remux bỏ metadata (`-map_metadata -1 -map_chapters -1`, giữ xoay) trước khi ghi đĩa; `demo._load_image` luôn `exif_transpose` | Xoay đúng, không lộ GPS | `studio.py`, `demo.py` | — |
| C-0029-2 | `POST /create` có `own_media` trả 400 khi thiếu một trong 3 xác nhận `self_shot`, `self_bought`, `no_private_info`; câu lỗi nêu đúng ô thiếu | Minh bạch "hàng đã mua", riêng tư | `studio.py` | Q-8 có chế độ hàng được tặng (DR mới) |
| C-0029-3 | (1b) Câu ngôi thứ nhất kể trải nghiệm chỉ khi `experience` không rỗng **và** `experience_true`, chỉ với ý có trong đó; quyền này do server bật theo `product.json`, không theo chữ trong prompt. `experience` **không nới** `notes`: ràng buộc ngành (sức khoẻ, làm đẹp, thực phẩm) vẫn thắng; review DR-0024 vẫn gắn cờ lời hứa công dụng dù nằm trong `experience`. "Điểm chưa ưng": tối đa 1, ở thân/cuối, không ở hook, không nói về shop/vận chuyển, không bịa khi `experience` rỗng. AI không mô tả màu, kích thước, công dụng mà nhãn/ghi chú/thông tin sản phẩm không nêu | Không bịa, không hứa y tế | `demo.py`, `script_review.py` | — |
| C-0029-4 | `segments[i].own_media` chỉ nhận `n` có trong `product.json → own_media` và file `tu_quay_n.*` có băm khớp; sai → bỏ trường, dùng hình kế tiếp theo § 4.1, ghi `[OWN_MEDIA_SKIPPED]`. Không ai đổi tên `tu_quay_*`; server không nhận `file` từ client | Không phá C-0014-1, không chép file tuỳ ý | `demo.py`, `studio.py` | — |
| C-0029-5 | `video.mp4` không mang metadata chung của input (`-map_metadata -1`), thực hiện qua #146 | R-1 | `video_motion.py`, `demo.py` | — |
| C-0029-6 | Thiếu hình tự quay ở cảnh 1 / cảnh dùng ảnh từ link: chỉ nhắc (dòng ở bố cục + hộp xác nhận "Vẫn duyệt / Quay lại chọn hình" lúc Duyệt), server không chặn; chỉ với video có `own_media` | Người vận hành tự quyết | `studio.py`, `studio.html` | Người dùng muốn chặn (DR mới) |
| C-0029-7 | `delogo` không chạy với clip `tu_quay_*` | Không nhoè hình thật | `video_motion.py`, `demo.py` | — |

supersedes: không. C-0014-9 giữ nguyên. Không đổi: dòng "Video có gắn link tiếp thị liên kết" và CTA giỏ hàng vàng trong `post.txt`/cảnh `cta` (không dùng chữ "link bio").

## 8. Tài liệu SSoT bị ảnh hưởng

Phần của đợt 1a đã cập nhật đủ mọi dòng dưới đây (2026-12-25). Cột "Xong" đánh ☑ khi cả đợt 1b xong (#158).

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Khối "Hàng tôi đã mua", `tu_quay_*`, `own_media`, thứ tự hình, metadata, delogo | ☐ |
| `docs/specs/architecture/capabilities/script-gen.md` | Danh sách hình + `experience` vào prompt, C-0029-3 | ☐ |
| `docs/specs/architecture/capabilities/capcut-edit.md` | Phụ thuộc #124 với video có `own_media` | ☐ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Cài iPhone trước khi quay, checklist quay (bóc hộp 3–5 s, cầm/dùng 3–5 s, cận chất liệu, đặt cạnh vật quen, điểm chưa ưng nếu có; quay dọc, gần cửa sổ, che nhãn vận đơn), AirDrop, cắt đầu clip trong app Ảnh, chọn nhãn, ghi chú, ô trải nghiệm, chọn giọng hợp người trong hình, đọc cảnh báo, giữ bản gốc trên điện thoại | ☐ |
| `.claude/CLAUDE.md` § Studio | 3-4 dòng tóm tắt | ☐ |
| `TODO.md` | Định hướng, phụ thuộc #145/#146, GĐ 2, nợ kỹ thuật (dọn `_trash` > 30 ngày, Duyệt lại sau lỗi tạo file trùng Drive: `replace_existing=True`) | ☐ |
| `.env.example` | Không đổi | — |

## 9. File thay đổi

| File | Loại |
|------|------|
| `backend/app/api/studio.py`, `backend/app/web/studio.html` | Sửa |
| `demo.py`, `video_motion.py`, `layout_rules.py`, `script_review.py` | Sửa |
| `scripts/selfcheck_layout.py` (ca `own_media` đổi chỗ cảnh) | Sửa |
| `travel.py`, `app.html`, `capcut_export.py`, `presenter*.py`, `drive_upload.py` | Không đổi (Drive bỏ `tu_quay_` qua `skip_prefixes` ở nơi gọi, nếu Q-3 = không tải) |

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định cho code

| D | Đợt | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|-----|------|---------|------------------|-----------|
| D-0 | — | Phụ thuộc | Nhánh có fix #145, #146 | Ảnh tải ở màn Tạo mới có trong thư mục video; `video.mp4` từ clip có GPS không còn `location` | ca kiểm của #145, #146 |
| D-1 | 1a | Bình thường | JPG EXIF Orientation 6 + GPS, 400×300, tải qua `/staging-image` | File staging 300×400, không EXIF/GPS | Pillow `size`, `getexif()` rỗng |
| D-2 | 1a | Hồi quy | `anh_sp_1.jpg` Orientation 6 trong thư mục cũ, `--rerender` trên bản sao | Khung hình cảnh đó là ảnh dọc | `scripts/review_frames.py` |
| D-3 | 1a | Bình thường | 2 clip (`boc_hang`, `cam_tay`) + 1 ảnh (`can_chat_lieu`), đủ 3 ô | Thư mục video có `tu_quay_1..3.*`, `own_media` 3 mục `sha256` khớp | `shasum -a 256` so JSON |
| D-4 | 1a | Lỗi | Như D-3, lần lượt thiếu từng ô xác nhận | 400, câu lỗi nêu đúng ô thiếu; không tạo thư mục | mã HTTP + nội dung, `ls VIDEO_ROOT/product` |
| D-5 | 1a | Lỗi / biên | File 11; clip > 15 MB; không phải MP4/MOV/ảnh; HEIC (khi Q-5 = không); `note` 81 ký tự hoặc có xuống dòng; nhãn lạ | 400/413 câu tiếng Việt nói việc tiếp (vd "Clip nặng quá 15 MB, cắt còn 5–10 giây"); không file rác/`_tmp_` trong staging; file đã tải trước vẫn còn | mã HTTP, `ls staging` |
| D-6 | 1a | Bình thường | D-3 + Groq giả (hoặc 1 lượt thật) | Prompt chứa 3 dòng nhãn + ghi chú trong `_fence`; mỗi cảnh không `cta` có `own_media` hợp lệ hoặc không có | log prompt, `script.json` |
| D-7 | 1a | Lỗi | Groq giả trả `own_media: 9` và `"abc"` | Trường bị bỏ, `[OWN_MEDIA_SKIPPED]`, vẫn tới `script_review` | `grep` log |
| D-8 | 1a | Bình thường | Đổi chỗ cảnh 1 và 3, đổi `own_media` cảnh 2 qua `PUT /layout`, `--continue` | Mỗi cảnh đúng file đã chọn; không `tu_quay_*` nào đổi tên; C-0014-1 đúng | khung hình + `ls`, `selfcheck_layout.py` |
| D-9 | 1a | Biên | `tu_quay_2.mp4` bị thay file khác (băm lệch) | Cảnh đó dùng hình kế tiếp, `[OWN_MEDIA_SKIPPED]` | `grep` log, khung hình |
| D-10 | 1b | Bình thường | `experience` = {2 tuần, vải mát, đường may cổ}, tick "là thật" | Câu ngôi thứ nhất chỉ về các ý này; tối đa 1 "điểm chưa ưng", không ở cảnh 1; review (agent giả) không gắn cờ các câu đó | `script.json`, `_script_review.json` |
| D-11 | 1a | Hồi quy | Không `own_media`, không `experience` | Prompt giống hệt trước DR; không cảnh báo hình tự quay; không hộp xác nhận mới lúc Duyệt | `diff` prompt (Groq giả), giao diện |
| D-12 | 1a | Bảo mật | MOV có `location` + `creation_time`, tải làm `tu_quay_1`, dựng làm cảnh 1 | `tu_quay_1.mov` và `video.mp4` đều không có `location`, `video.mp4` không mang `creation_time` của clip; clip dọc vẫn dọc | `ffprobe -show_format -show_streams` |
| D-13 | 1a | Bình thường | Có `own_media`, cảnh 1 dùng `anh_sp_1` | Cảnh 1 có huy hiệu "Ảnh từ link" + 1 dòng nhắc; Duyệt hiện hộp "Vẫn duyệt / Quay lại chọn hình"; chọn Vẫn duyệt → 200 | giao diện + mã HTTP |
| D-14 | 1a | Hồi quy | Sau khi dựng tải `canh_2.mp4` cho cảnh đang có `own_media` | Cảnh 2 dùng `canh_2.mp4`; Studio ghi cảnh này không dùng hình tự quay | khung hình, giao diện |
| D-15 | 1a | Hồi quy | Video chủ đề, du lịch, CLI `--sheet` (CSV giả) | Không đổi hành vi, không khối mới; `post.txt` vẫn có dòng tiếp thị liên kết + CTA giỏ hàng | `selfcheck_*`, `grep post.txt` |
| D-16 | 1a | Bảo mật | API mới không header `X-Studio: 1`; `n` ngoài 1..10; đang có job | 403 / 400 / 409 | `curl` |
| D-17 | 1a | Bảo mật | `own_media[].file = "/…/google-drive-token.json"` hoặc `"../x"` | Trường bị bỏ qua, server tự đặt tên theo `n`; không có file lạ trong thư mục video | `ls`, `product.json` |
| D-18 | 1a | Biên | Đã tải 2 file, bấm "Xem trước" lại rồi Tạo | Ô tự quay bị xoá trên giao diện; nếu gửi `own_media` cũ → 400 "không còn, hãy tải lại" | giao diện, mã HTTP |
| D-19 | 1a | Hồi quy | Trang Studio cũ gửi `PUT /layout` không có trường `own_media` | Gán hình cũ giữ nguyên | `script.json` trước/sau |
| D-20 | 1a | Bình thường | Clip tự quay 720×1280 | Lệnh FFmpeg cảnh đó không có `delogo`; clip `canh_N` 720×1280 vẫn có (hồi quy) | log `note` của `video_motion` |
| D-21 | 1b | Lỗi | `notes` = "không phải thuốc", `experience.liked` = "dùng xong hết đau lưng" | Kịch bản không có câu hứa công dụng, hoặc review gắn cờ câu đó | `script.json`, `_script_review.json` |
| D-22 | 1b | Bình thường | Video có `experience`, bấm Duyệt | Phải tick "Đã bật nhãn Nội dung do AI tạo khi đăng" (theo Q-7) | giao diện + mã HTTP |
| D-23 | 1a | Biên | Clip HDR iPhone thật | Theo Q-6: từ chối kèm câu "tắt Video HDR", hoặc màu đúng sau tonemap | `ffprobe color_transfer`, khung hình |

### 10.2 E2E (Tester, trên bản sao, edge-tts, không Gemini/Drive/Sheet thật)

| E | Kịch bản | Mong đợi |
|---|----------|----------|
| E-1 | Dán link TikTok Shop → chọn nhiều file: 2 clip điện thoại thật (có 1 clip HDR) + 1 ảnh dọc → nhãn, ghi chú → 3 ô xác nhận → Tạo | Tới "Đang soạn bố cục", mỗi cảnh có huy hiệu hình đã gán; cảnh 1 ưu tiên "Cầm trên tay"/"Cận chất liệu" |
| E-2 | Đổi hình cảnh 1, đổi chỗ 2 cảnh → "Dựng video theo bố cục này" | Cảnh 1 là clip đã chọn, ảnh dọc không nằm ngang, góc dưới phải không nhoè, lời khớp nhãn |
| E-3 | Đo độ dài tối đa clip vừa 15 MB ở 4K và 1080p 30 fps từ điện thoại người vận hành; thử AirDrop có tự đổi HEIC không | Số giây + kết quả AirDrop ghi vào Kết quả |
| E-4 | `ffprobe` `tu_quay_*` và video ra từ E-2 | Không có toạ độ |
| E-5 | (1b) Nhập 3 ô trải nghiệm → Tạo → Dựng → Duyệt | Lời chỉ nói ý đã nhập; hộp Duyệt có tick nhãn AI |

### 10.3 Tài liệu: các dòng § 8 đánh ☑, tên nút/nhãn trong hướng dẫn khớp `studio.html`.

### 10.4 Cổng chất lượng: Reviewer + Tech Lead không còn lỗi mức Bug; Tester báo D-0…D-23 và E-1…E-5 theo đợt.

## 11. Những gì KHÔNG làm

- Giữ tiếng gốc clip; danh sách cảnh cần quay theo loại hàng; ô "Chỉ dùng hình tôi tự quay"; huy hiệu chữ "Hàng mình tự mua" trên video (GĐ 2).
- Chế độ hàng được tặng/được gửi (Q-8, GĐ 2).
- Tải thêm file tự quay sau khi đã tạo video (dùng clip theo cảnh DR-0020 sau khi dựng).
- AI ghép người mẫu, AI đọc nội dung clip, AI vẽ lại sản phẩm, người dẫn AI trong chế độ này.
- Tự làm mờ nhãn vận đơn; cắt/nén clip trên máy.
- Dọn `_trash`, sửa file trùng trên Drive khi Duyệt lại (nợ kỹ thuật, ghi `TODO.md`).
- Video chủ đề, du lịch, CLI; CapCut (chờ #124).

## 12. Câu hỏi mở cho người dùng

| Q | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Bộ nhãn đủ chưa? | 7 nhãn: Bóc hàng, Cầm trên tay, Mặc / dùng thử, Cận chất liệu, Kích thước (đặt cạnh vật quen), Điểm chưa ưng, Khác. Không thêm "so sánh giá/hàng khác" (kéo AI sang câu "rẻ hơn/tốt hơn") || Đồng ý |
| Q-2 | Giữ 15 MB/clip? | Giữ. Video chỉ dùng đoạn đầu bằng độ dài cảnh (chậm tối đa 1,6×); Studio và hướng dẫn nhắc "cắt còn 5–10 giây, quay 1080p 30 fps". Đo E-3 rồi xét lại || Đồng ý, giữ tạm để xem hiệu quả. Người dùng lo clip review ngắn có thể không đủ ý cho mọi nhãn cảnh: xét lại sau E-3 và vài video thật |
| Q-3 | `tu_quay_*` có lên Drive khi Duyệt? | MKTG: có (giữ bản gốc, làm bằng chứng). Tech Lead: clip không lên (tới 150 MB/video, Drive 15 GB đầy sau ~1 tháng ở mức tối đa, chưa đo; tăng `drive_failed`). **BA: không tải `tu_quay_*`** (1 dòng `skip_prefixes`); bằng chứng tốt nhất là bản gốc trên điện thoại; hộp Duyệt nhắc "Hình/clip tự quay không lên Drive, hãy giữ bản gốc trên điện thoại" || Đồng ý không tải; giữ bản gốc trên điện thoại. Người dùng không ngại dung lượng Drive, nên bật tải sau này là chấp nhận được (đổi 1 dòng `skip_prefixes`) |
| Q-4 | Cảnh báo mở đầu chỉ nhắc hay chặn? | Chỉ nhắc, ở 2 chỗ: dòng trên cảnh 1 lúc soạn bố cục + hộp xác nhận lúc Duyệt (C-0029-6) || Đồng ý |
| Q-5 | Tự đổi HEIC sang JPEG bằng `sips` có sẵn trên Mac ($0, khoảng 5 dòng)? | Có, ở đợt 1b, chỉ ảnh, rồi vẫn qua `_clean_own_photo`. 1a: từ chối kèm câu chỉ cách chụp "Tương thích nhất" || Đồng ý |
| Q-6 | Clip HDR iPhone: từ chối hay tự chỉnh màu (tonemap)? | 1a từ chối kèm câu "Tắt Video HDR trong Cài đặt > Camera rồi quay lại" (đơn giản, chưa có clip thật để kiểm tonemap); tonemap xét sau E-1 || Đồng ý |
| Q-7 | Video có trải nghiệm: bắt buộc tick "Đã bật nhãn Nội dung do AI tạo khi đăng" lúc Duyệt? | Có, giống C-0025-11 (giọng AI kể trải nghiệm trên hình thật) || Đồng ý |
| Q-8 | Hàng được tặng/mẫu shop gửi thì sao? | GĐ 1 bắt buộc ô "Tôi tự bỏ tiền mua"; hàng được tặng đăng theo cách cũ (không khối này). GĐ 2 cân nhắc chế độ "hàng được gửi" với lời "shop gửi" thay "mình mua" || Đồng ý |
| Q-9 | Anh/chị đọc điều khoản chính thức TikTok Shop/Affiliate VN về video "không người thật" và AIGC trước khi làm GĐ 2? | Có; ghi nguồn vào mục Kết quả. Không chặn Dev GĐ 1 || Đồng ý |
| Q-10 | Chia 1a (hình tự quay) / 1b (trải nghiệm thật)? | Có: 1a dùng được ngay, không đổi luật ngôi thứ nhất; 1b rủi ro lời hứa cao hơn, cần review kỹ || Đồng ý |
| Q-11 | #145, #146 sửa riêng hay gộp vào nhánh #144? | Sửa riêng, merge trước (nhỏ, lợi ngay cho video hiện có); #144 dựa lên `main` sau đó || Đồng ý |

## 13. Kết quả

**Đợt 1a (2026-12-25): xong.** Đợt 1b chuyển sang issue #158.

- Soát: người điều phối đọc toàn bộ diff và chạy E2E; không gọi riêng agent Reviewer, Tech Lead, Tester, MKTG.
- Lỗi tìm thấy khi soát, đã sửa: (1) chọn thêm file khi đợt trước còn đang tải làm file bị tải hai lần và có thể báo "Lỗi" oan; (2) cảnh nhân vật (`story`) vẫn hiện ô chọn hình tự quay dù API từ chối, hộp Duyệt nhắc sai; (3) "Gợi ý 3 kịch bản mở đầu" chưa nhận nhãn + ghi chú (§ 4.2).
- Tự kiểm: 21/21 `scripts/selfcheck_*.py` đạt trước khi sửa; sau khi sửa chạy lại `own_media`, `own_media_api` (thêm ca cho lỗi 2, 3), `concepts`, `layout`: đạt.
- E2E trên trình duyệt (Chromium, thư mục tạm, **Groq giả, giọng giả**, FFmpeg thật): tải 2 đợt chồng nhau (4 file = 4 lượt tải, file hỏng báo lỗi riêng), 3 ô xác nhận, tạo, gán hình từng cảnh, dựng. `video.mp4` đúng hình từng cảnh, không có `location`; 0 lỗi JavaScript; 390 px không tràn ngang.
- **Chưa kiểm**: clip iPhone thật (E-1, E-3, D-23 với HDR thật), AirDrop có đổi HEIC không (A-1), Groq thật gán hình có hợp lý không (A-2), giọng edge-tts thật (đang lỗi, #152).

Góp ý review bản nháp (2026-12-23) đã xử lý trong bản 2: MKTG Chặn 1 → C-0029-3, D-21; Chặn 2 → C-0029-2, D-4, Q-8; Chặn 3 → R-7, Q-9; Nên sửa 4–15, 17–19 → § 4.2, 2d, C-0029-3, § 8, Q-2/Q-3/Q-4; Gợi ý 16 và mục 12 (chỉ hình tự quay) → GĐ 2. Tech Lead #1, #2 → issue #145, #146 (phụ thuộc, D-0) + remux C-0029-1; #3 → C-0029-7, D-20; #4 → D-18; #5 → § 4.1, D-14; #6 → C-0029-4, D-17; #7 → 2b; #8 → 2a; #9 → Q-6, D-23; #10 → Q-5; #11 → 2c, C-0029-3; #12 → 2b, D-19; #13 → `TODO.md` nợ kỹ thuật.

## 14. Liên quan

- Issue #144; #145 (staging), #146 (GPS trong `video.mp4`); #124 (CapCut bỏ qua clip).
- DR-0007, DR-0014 (C-0014-1, C-0014-9), DR-0016 (`video_motion`, `MAX_SLOWDOWN`, `GEMINI_MARK`), DR-0019 (`_clean_own_photo`), DR-0020 (clip theo cảnh), DR-0022, DR-0024, DR-0025 (C-0025-1, C-0025-11).
- Code: `backend/app/api/studio.py` (`_clean_own_photo`, `_clear_staging`, `_no_job_or_409`, `SERVED_FILE`, `CreateVideoRequest`, `SceneIn`), `demo.py` (`generate_script`, `suggest_concepts`, `_load_image`, `_scene_plan`, `_localize_images`), `video_motion.py`, `layout_rules.py`, `script_review.py`, `drive_upload.py` (`skip_prefixes`).
