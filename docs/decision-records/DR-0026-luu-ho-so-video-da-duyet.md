# DR-0026: Lưu hồ sơ video đã duyệt để Studio tra cứu lại

| Mục | Nội dung |
|-----|----------|
| Trạng thái | ✅ Đã duyệt, đã triển khai (nhánh `feat/issue-103-approved-archive`, chờ merge) |
| Ngày | 2026-12-12 |
| Đề xuất | BA |
| Duyệt | Người dùng, 2026-12-12 |
| Issue | [#103](https://github.com/chungkhoantony1983/tt-affiliate/issues/103) · liên quan #59, #16, #55 |
| Cấp | M (DR ngắn) |

Số DR giữ theo skill `dr-draft` ngày 2026-12-12: đã fetch, số lớn nhất trên mọi ref/worktree là DR-0025 (đã lên `main`). Quét lại trước khi merge (2026-12-12, đã fetch): DR-0026 chỉ có ở nhánh này, không trùng; DR-0027 đã lên `main`, DR-0028 ở worktree `issue-136`.

---

## 1. Bối cảnh

**Vấn đề gốc.** Khi bật Drive (`DRIVE_FOLDER_ID` có giá trị), bấm Duyệt sẽ tải thư mục video lên Drive rồi xoá cả thư mục trên máy:

- `demo.py` `move_to_drive()` (dòng 2549–2564): upload thành công thì gọi `shutil.rmtree(out_dir)`, trừ khi có `--keep-local`. Hàm này phục vụ video sản phẩm, video chủ đề (qua `approve()` → `publish()`) và video bài tập (`exercise.py` dòng 705).
- `travel.py` `_move_to_drive()` (dòng 2677–2695): video du lịch cũng xoá sau khi upload thành công (trừ khi `keep_local`).
- `poetry.py` upload Drive nhưng **không** xoá thư mục, nên không thuộc phạm vi.

Studio chỉ liệt kê thư mục còn trên máy: `studio.py` `_folders()` (dòng 180) lấy `video_paths.video_dirs()` rồi giữ thư mục có `video.mp4` hoặc `script.json → stage`. Thư mục đã xoá thì biến mất khỏi tab "Đã duyệt". Người vận hành không tra lại được caption, kịch bản hay link Drive, trong khi bước đăng TikTok và gắn giỏ hàng vẫn làm tay sau khi duyệt (C-TikTok: Content Posting API không gắn được sản phẩm).

**Người được lợi.** Người vận hành Studio: chép lại caption + hashtag lúc đăng tay, mở đúng thư mục Drive để tải video về điện thoại, xem video nào đã duyệt ngày nào.

**Đã có sẵn.**

- Tab "Đã duyệt" trên Studio (`studio.html` `TABS`, `tabOf()`), ô tìm theo tiêu đề.
- `_title()` lấy tiêu đề từ `product.json` / `topic.json` / caption, dùng được cho hồ sơ không có video.
- Nhánh hiển thị "Chỉ xem" (`label == "view_only"`): ẩn thanh nút, chỉ có ô chữ đăng kèm + nút chép.
- Quy ước thư mục bắt đầu bằng `_` ngay dưới `VIDEO_ROOT` không phải nơi chứa video: `_trash` của #55. `video_paths.video_dirs()` chỉ quét `product/`, `sport/`, `travel/` và `storage/videos/` cũ, nên `api/creator.py` (`app.html`) không thấy thư mục `_…` ở gốc `VIDEO_ROOT`.

**Thiếu.** Không có bản ghi nào còn lại trên máy sau khi xoá; không có dấu riêng "đã lên Drive thành công" (`post.txt` được ghi **trước** khi upload, gốc của #59).

**Ràng buộc ngoài.**

- Không đụng `app.html`, không đổi scope TikTok (app đang xét duyệt). `api/creator.py` giữ nguyên hành vi.
- Shopee tạm dừng: không liên quan.

**Chi phí (P02).**

| Việc | Tốn gì |
|------|--------|
| Ghi hồ sơ (sao chép vài file chữ + 1 file JSON) | $0, 0 lượt Gemini, 0 lượt Groq, không gọi mạng |
| Studio đọc hồ sơ | $0, chỉ đọc file local |
| Upload Drive | Không đổi so với hiện tại (không tải thêm file nào) |
| Dung lượng đĩa | Chỉ file JSON/TXT, không video/audio/ảnh. Kích thước cụ thể: chưa đo |

---

## 2. Quyết định

**Sau khi upload Drive thành công và trước khi xoá thư mục, máy ghi một "hồ sơ nhẹ" vào `VIDEO_ROOT/_approved/<tên thư mục>/` gồm các file chữ (`script.json`, `post.txt`, `product.json` / `topic.json` / `facts.json` / `credits.txt` nếu có) cộng `approved.json` (link Drive, giờ duyệt, loại video). Ghi hồ sơ lỗi thì không xoá thư mục. Studio đọc thêm `_approved/` và hiện các hồ sơ này trong tab "Đã duyệt" với nhãn mới `archived` ("Đã lưu trên Drive"), chỉ xem: caption, kịch bản, link Drive. Mọi API ghi vẫn tra thư mục thật nên trả 404 với hồ sơ. Không đổi `api/creator.py`, `app.html`, nội dung tải lên Drive.**

---

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | Hồ sơ nhẹ ở `VIDEO_ROOT/_approved/<thư mục>/`, Studio đọc thêm | ⭐ | Đủ cho việc tra cứu, không tốn đĩa cho video, không gọi mạng. Nằm cạnh `_trash` theo cùng quy ước; ngoài các thư mục `video_paths` quét nên `app.html` không đổi. Có sẵn dấu "Drive OK" cho #59 |
| B | `--keep-local` mặc định (không xoá nữa) | | Mất lý do bật Drive ("xoá khỏi máy cho nhẹ", hướng dẫn vận hành mục Drive). Video + audio + ảnh giữ lại mãi. Studio vẫn hiện như video thường nên dễ bấm Dựng lại/Sửa trên video đã đăng |
| C | Studio gọi Drive API để liệt kê thư mục đã tải | | Cần mạng + token OAuth mỗi lần mở danh sách; Studio hiện không gọi Drive (C-0001-2: Studio chỉ đọc/ghi local và chạy `demo.py`). Chậm, có điểm lỗi mới, link/tiêu đề phải tải `script.json` từ Drive về |
| D | Ghi một dòng vào Google Sheet (cột link Drive) rồi Studio đọc Sheet | | Video Studio không phải lúc nào cũng có dòng Sheet (tạo từ link TikTok), video du lịch ở tab khác, Sheet lỗi thì mất tra cứu; caption/kịch bản đầy đủ không nằm gọn trong Sheet |

Vị trí hồ sơ: chọn `VIDEO_ROOT/_approved/` thay vì `storage/approved/` vì hồ sơ đi theo video (đổi `VIDEO_ROOT` thì đi cùng), và `storage/` gắn với một bản checkout (worktree khác sẽ không thấy).

---

## 4. Thay đổi cấu trúc

### 4.1 Dữ liệu

| File | Trước | Sau | Lý do |
|------|-------|-----|-------|
| `VIDEO_ROOT/_approved/<tên>/` | Không có | Thư mục hồ sơ, tên trùng tên thư mục video | Tra cứu sau khi thư mục gốc bị xoá |
| `…/_approved/<tên>/approved.json` | Không có | `{"drive_link": str, "approved_at": "YYYY-MM-DDTHH:MM:SS", "kind": "product\|sport\|travel"}` | Link Drive + ngày duyệt; tồn tại = upload Drive đã thành công |
| Các file chép sang | — | Chỉ đúng danh sách trắng: `script.json`, `post.txt`, `product.json`, `topic.json`, `facts.json`, `credits.txt` (file nào không có thì bỏ) | Tiêu đề, caption, kịch bản, nguồn (du lịch). Không chép video/audio/ảnh/clip |

`kind` lấy bằng `video_paths.kind_of(out_dir)` trước khi xoá. Tiêu đề không lưu riêng: Studio tính bằng `_title()` từ các file đã chép.

### 4.2 Luồng Duyệt (khi có `DRIVE_FOLDER_ID`)

```
upload Drive
  ├─ lỗi → như cũ ([DRIVE_FAILED], exit 7 / drive_failed, thư mục giữ nguyên, không ghi hồ sơ)
  └─ thành công → ghi hồ sơ (thư mục tạm _approved/.tmp_<tên> → os.replace sang _approved/<tên>)
        ├─ ghi lỗi → in [ARCHIVE_FAILED], KHÔNG xoá thư mục, kết quả duyệt vẫn thành công (Drive đã có)
        └─ ghi xong → xoá thư mục như cũ (trừ --keep-local)
```

- Ghi hồ sơ cả khi `--keep-local` (để Studio có link Drive cho video còn trên máy).
- Không có `DRIVE_FOLDER_ID`: không upload, không xoá, không ghi hồ sơ (như cũ).
- Một hàm dùng chung trong `video_paths.py` (module root mà `demo.py`, `studio.py`, `creator.py` đã import): ghi hồ sơ, đọc danh sách hồ sơ, tìm hồ sơ theo tên. `demo.move_to_drive()` và `travel._move_to_drive()` gọi cùng hàm ghi. Không thêm thư viện.

### 4.3 Studio

- `GET /videos`: thêm mỗi hồ sơ trong `_approved/` **chưa** có thư mục thật cùng tên, với `label: "archived"`, `has_video: false`, `updated` = mtime của `approved.json`. Trùng tên → chỉ hiện thư mục thật (thư mục thật thắng, như `video_paths.find`).
- `GET /videos/{f}`: không có thư mục thật thì tìm trong `_approved/`; trả `label: "archived"`, `title`, `caption`, `hashtags`, `post_text` (caption + hashtag, cùng cách tính như video thường), `drive_link`, `approved_at`, danh sách lời từng cảnh (`segments[].line`, chỉ đọc), `product_url`. Thư mục thật có hồ sơ cùng tên: thêm `drive_link` vào chi tiết.
- Mọi route khác (`/video`, `/files`, `PUT`, `render`, `approve`, `capcut`, `image`, `clip`, `layout`, `DELETE`…) không đổi: vẫn dùng `_folder_or_404` nên trả **404** với hồ sơ. Không thêm đường ghi nào vào `_approved/`.
- `studio.html`: `tabOf()` phải xếp `archived` vào tab "Đã duyệt" **trước** điều kiện `has_video === false` (nếu không sẽ rơi vào tab "Nháp"). Nhãn `archived`: "Đã lưu trên Drive". Trang chi tiết: không trình phát video, câu "Video đã lưu trên Google Drive, máy không còn bản video", nút **Mở trên Drive** (chỉ khi `drive_link` bắt đầu `https://drive.google.com/`), ngày duyệt, ô chữ đăng kèm + **Chép chữ đăng kèm**, lời từng cảnh chỉ đọc; ẩn thanh nút, ẩn nút "Xoá video".

---

## 5. Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | DR này + mục `TODO.md` | BA | Issue #103 | DR-0026 | `docs/decision-records/` |
| 2 | Hàm ghi/đọc/tìm hồ sơ + tự kiểm (assert) | Dev | § 4.1, 4.2 | `video_paths.py` | root |
| 3 | Gọi ghi hồ sơ trước `rmtree` | Dev | § 4.2 | `demo.py` `move_to_drive`, `travel.py` `_move_to_drive` | root |
| 4 | API liệt kê + chi tiết hồ sơ | Dev | § 4.3 | `backend/app/api/studio.py` | backend |
| 5 | Giao diện tab Đã duyệt + chi tiết chỉ xem | Dev | § 4.3 | `backend/app/web/studio.html` | backend |
| 6 | Soát diff theo bảng § 10, C-0026-* | Reviewer | diff | nhận xét | PR |
| 7 | Soát thứ tự ghi/xoá (mất dữ liệu), kiểm tên thư mục/đường dẫn, link Drive | Tech Lead | diff | nhận xét | PR |
| 8 | Chạy D-1..D-12, E-1..E-4 trên `VIDEO_ROOT` tạm, Drive giả | Tester | bảng § 10 | báo cáo | thư mục tạm |
| 9 | Xem chữ và bố cục trang hồ sơ cho người không rành kỹ thuật | MKTG | Studio | góp ý | — |
| 10 | Cập nhật SSoT § 7 + mục Kết quả | BA | báo cáo | tài liệu | docs |

Việc 2–3 và 4–5 có thể làm song song (không sửa chung file), miễn chốt tên hàm trong `video_paths.py` trước.

---

## 6. Rủi ro và giả định

| Mã | Nội dung | Xử lý |
|----|----------|-------|
| R-1 | Ghi hồ sơ lỗi (đĩa đầy, quyền) rồi vẫn xoá thư mục → mất cả video local lẫn hồ sơ | C-0026-1: lỗi ghi hồ sơ thì không xoá |
| R-2 | Tên thư mục lạ (có `/`, `..`, symlink) bị dùng để đọc file ngoài `_approved/` | Tìm hồ sơ bằng cùng luật với `video_paths.find` (không `/`, `\`, `.`, `..`; không symlink); chỉ đọc file trong danh sách trắng |
| R-3 | `drive_link` bị sửa tay thành link lạ, Studio hiện thành nút bấm | Chỉ hiện nút khi link bắt đầu `https://drive.google.com/` |
| R-4 | Video đã xoá **trước** khi có tính năng này không có hồ sơ | Không tự khôi phục trong DR này (xem § 10) |
| R-5 | `_approved/` lớn dần theo thời gian | Chỉ file chữ; máy không tự dọn, người vận hành xoá tay được (ghi trong hướng dẫn) |
| A-1 | Thư mục `_…` ở gốc `VIDEO_ROOT` không bị `video_paths.video_dirs()` quét | Đúng theo code hiện tại (chỉ quét `product/`, `sport/`, `travel/`, `storage/videos/`); E-4 kiểm `app.html` API |
| A-2 | `upload_video_folder` trả link dạng `https://drive.google.com/drive/folders/<id>` | Đúng theo `drive_upload.py` dòng 128 |

---

## 7. Ràng buộc mới

- **C-0026-1**: Thư mục video chỉ bị xoá sau khi upload Drive thành công **và** hồ sơ `_approved/<tên>/approved.json` đã ghi xong. Ghi hồ sơ lỗi → giữ nguyên thư mục, in `[ARCHIVE_FAILED]`. Phạm vi: `demo.move_to_drive`, `travel._move_to_drive`, và mọi chỗ xoá sau Drive thêm về sau. Gỡ: chỉ bằng DR mới.
- **C-0026-2**: Hồ sơ chỉ chứa file chữ trong danh sách trắng § 4.1 + `approved.json`; không chép `video.mp4`, `audio_*`, ảnh, clip, file `_…`. Gỡ: DR mới (vd muốn giữ ảnh bìa).
- **C-0026-3**: Hồ sơ trên Studio chỉ đọc: không route ghi nào nhận tên hồ sơ (404), giao diện không có nút sửa/dựng/duyệt/xoá. Gỡ: DR mới.
- **C-0026-4**: `_approved/` nằm ngoài các thư mục `video_paths.video_dirs()` quét; `api/creator.py` và `app.html` không đổi hành vi.

`supersedes:` không có.

---

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Hồ sơ đã duyệt, nhãn `archived`, API chi tiết | ☑ |
| `docs/specs/architecture/capabilities/travel-content.md` | Duyệt du lịch ghi hồ sơ trước khi xoá | ☑ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Bước Duyệt (dòng ~284): máy giữ hồ sơ; tab Đã duyệt → "Đã lưu trên Drive" → Mở trên Drive / Chép chữ đăng kèm; `[ARCHIVE_FAILED]` làm gì; xoá tay `_approved/` | ☑ |
| `.claude/CLAUDE.md` | Luồng `move_to_drive`, mục Studio, Lưu ý về `app.html` | ☑ |
| `TODO.md` | Mục backlog #103 (làm ngay), Kết quả sau khi xong, ghi chú cho #59 | ☑ |
| `.env.example` | Không đổi (không có biến mới) | — |

## 9. File thay đổi

| File | Loại |
|------|------|
| `video_paths.py` | Sửa: thêm hàm hồ sơ |
| `demo.py` (`move_to_drive`) | Sửa |
| `travel.py` (`_move_to_drive`) | Sửa |
| `backend/app/api/studio.py` (`list_videos`, `video_detail`) | Sửa |
| `backend/app/web/studio.html` | Sửa |
| `backend/app/api/creator.py`, `app.html`, `drive_upload.py`, `exercise.py`, `poetry.py` | Không đổi |

---

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định (code)

Kiểm trên `VIDEO_ROOT` tạm (biến môi trường) với `drive_upload.upload_video_folder` giả (trả link hoặc ném lỗi), không Drive/Sheet/Gemini/Groq thật.

| Mã | Loại | Đầu vào | Mong đợi | Cách kiểm |
|----|------|---------|----------|-----------|
| D-1 | Bình thường | Thư mục sản phẩm có `video.mp4`, `audio_0.mp3`, `canh_1.png`, `script.json`, `product.json`, `post.txt`; Drive giả trả link; không `--keep-local` | `_approved/<tên>/` có đúng `script.json`, `post.txt`, `product.json`, `approved.json`; thư mục gốc bị xoá | `ls`; `cmp` từng file chữ với bản trước khi duyệt; `test ! -d` thư mục gốc |
| D-2 | Bình thường | Như D-1 | `approved.json` có `drive_link` = link giả, `approved_at` khớp `^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$`, `kind == "product"` | `python -c json.load` + assert |
| D-3 | Bình thường | Thư mục du lịch (`topic.json`, `facts.json`, `credits.txt`) qua `travel.approve` với Drive giả | Hồ sơ có thêm `topic.json`, `facts.json`, `credits.txt`; `kind == "travel"` | `ls` + assert |
| D-4 | Lỗi | Drive giả ném lỗi | Không có `_approved/<tên>/`; thư mục gốc còn; như cũ `[DRIVE_FAILED]` + exit 7 | `test`; mã thoát |
| D-5 | Lỗi | Drive OK, ghi hồ sơ lỗi (vd `_approved` là một **file** thường, không phải thư mục) | Thư mục gốc **còn**; log có `[ARCHIVE_FAILED]`; không còn `_approved/.tmp_*` | `test -d`; `grep`; `ls -a` |
| D-6 | Biên | `--keep-local` | Hồ sơ được ghi; thư mục gốc còn; Studio chỉ hiện 1 mục (thư mục thật), chi tiết có `drive_link` | `ls`; `GET /videos` đếm theo `folder`; `GET /videos/{f}` |
| D-7 | Biên | Không có `DRIVE_FOLDER_ID` | Không ghi hồ sơ, không xoá | `test ! -e VIDEO_ROOT/_approved/<tên>` |
| D-8 | Biên | Duyệt lại cùng tên khi đã có hồ sơ cũ | Hồ sơ bị thay bằng bản mới (`approved_at` mới), không lỗi | So `approved_at` trước/sau |
| D-9 | Bình thường (API) | `_approved/<tên>/` tồn tại, không có thư mục thật | `GET /videos` có mục `label == "archived"`, `has_video == false`; `GET /videos/<tên>` có `title`, `post_text`, `drive_link`, `approved_at`, lời cảnh | `curl` + `jq` |
| D-10 | Bảo mật | `PUT /videos/<tên>`, `POST …/render`, `…/approve`, `DELETE /videos/<tên>`, `GET …/files/script.json`, `GET …/video` với tên hồ sơ (có `X-Studio: 1`) | Tất cả 404; không file nào trong `_approved/` đổi | `curl -o /dev/null -w %{http_code}`; `shasum` trước/sau |
| D-11 | Bảo mật | `GET /videos/..%2F_trash`, tên có `/`, symlink trong `_approved/` trỏ ra ngoài; `drive_link` = `javascript:…` | 404 với tên lạ và symlink; chi tiết không có nút Mở trên Drive khi link không bắt đầu `https://drive.google.com/` | `curl`; xem DOM |
| D-12 | Hồi quy | Thư mục video bình thường đang Chờ duyệt / Nháp / đã duyệt còn trên máy | Nhãn, tab, nút như trước thay đổi | So `GET /videos` trước/sau trên cùng dữ liệu (bỏ mục `archived`) |

Tự kiểm tối thiểu cho hàm trong `video_paths.py` (danh sách trắng, ghi lỗi không để rác, tìm tên lạ trả `None`) bằng assert, chạy được không cần mạng.

### 10.2 E2E

| Mã | Kịch bản | Mong đợi |
|----|----------|----------|
| E-1 | Studio với `VIDEO_ROOT` tạm + Drive giả: mở video Chờ duyệt → Duyệt | Video chuyển sang tab "Đã duyệt" với nhãn "Đã lưu trên Drive" (không biến mất) |
| E-2 | Mở mục đó | Không có trình phát; thấy ngày duyệt, chữ đăng kèm, nút Chép chữ đăng kèm chép đúng, nút Mở trên Drive mở đúng link, lời từng cảnh; không có nút sửa/dựng/xoá |
| E-3 | Gõ tiêu đề vào ô tìm ở tab Đã duyệt | Mục hồ sơ hiện ra |
| E-4 | `GET /api/creator/videos` (nguồn danh sách của `app.html`) trước/sau khi có `_approved/` | Kết quả giống hệt (C-0026-4) |

### 10.3 Cổng chất lượng

- Reviewer, Tech Lead không còn lỗi mức Bug.
- Tester: D-1..D-12, E-1..E-4 đạt (ghi nguyên văn vào § 13).
- `scripts/selfcheck_layout.py`, `script_review.py --selftest` vẫn chạy được.
- Tài liệu § 8 cập nhật, tên nhãn/nút trong tài liệu khớp `studio.html`.

---

## 11. Những gì KHÔNG làm

- Khôi phục hồ sơ cho video đã bị xoá trước đây. Drive vẫn có `script.json`, `post.txt`, `product.json` trong từng thư mục, nên có thể viết script tải về `_approved/` sau (việc riêng, cần token Drive, $0). Ghi vào `TODO.md`.
- Tải video từ Drive về lại máy, sửa/dựng lại video đã duyệt.
- Sửa nhãn sai của #59 (thư mục còn trên máy sau Drive lỗi vẫn hiện "Đã duyệt"). DR này chỉ tạo dấu `approved.json` mà bản sửa #59 có thể dùng; bản sửa đi theo #59.
- Xoá hồ sơ từ Studio, tự dọn `_approved/`.
- Đổi `app.html`, `api/creator.py`, nội dung tải lên Drive, Sheet.
- Lưu ảnh bìa / khung hình đầu trong hồ sơ.

## 12. Câu hỏi mở cho người dùng

| Mã | Câu hỏi | Đề xuất của BA | Trả lời |
|----|---------|----------------|---------|
| Q-1 | Có cần nút "Xoá khỏi danh sách" cho hồ sơ đã lưu Drive không? | Chưa cần; xoá tay thư mục trong `_approved/` khi muốn | Chưa làm (giữ đề xuất BA) |
| Q-2 | Có cần khôi phục hồ sơ cho các video đã duyệt trước đây (lấy từ Drive) không? | Để sau, làm thành issue riêng nếu bạn hay cần tra video cũ | Chưa làm, ghi nợ `TODO.md` M2m |
| Q-3 | Hồ sơ có cần một ảnh nhỏ (khung hình đầu) để dễ nhận ra video không? Tốn thêm đĩa, $0 | Chưa, dùng tiêu đề + ô tìm trước | Chưa làm (thẻ hồ sơ dùng biểu tượng, không ảnh) |

## 13. Kết quả

### 13.1 Việc đã làm (nhánh `feat/issue-103-approved-archive`)

| # | Việc | Trạng thái |
|---|------|------------|
| 2 | `video_paths.py`: `APPROVED_DIR = "_approved"`, `ARCHIVE_FILES` (danh sách trắng 6 file), `archive_approved()` (ghi `.tmp_<tên>` → `os.replace`, lỗi thì dọn tmp, trả `False`), `archived_dirs()`, `find_archived()` + tự kiểm assert (`.venv/bin/python video_paths.py`) | Xong |
| 3 | `demo.move_to_drive` và `travel._move_to_drive` gọi `archive_approved` sau upload OK; ghi lỗi → `[ARCHIVE_FAILED]`, giữ thư mục. `exercise.py` đi qua `demo.move_to_drive` nên cũng được phủ | Xong |
| 4 | `api/studio.py`: `GET /videos` thêm mục `archived`, `GET /videos/{f}` trả chi tiết hồ sơ; thư mục thật có hồ sơ cùng tên thì thêm `drive_link` | Xong |
| 5 | `studio.html`: nhãn "Đã lưu trên Drive", tab "Đã duyệt", trang chi tiết chỉ xem | Xong |
| 6–9 | Reviewer, Tester, MKTG (chế độ 2) | Xong, xem dưới. Tech Lead: không chạy riêng; Reviewer đã soát thứ tự ghi/xoá, traversal, link Drive |

Việc miễn hook SL-028/029/034/051 cho `backend/app/web/*.html` **không** nằm trong PR này (commit `7a0009d` đã gỡ khỏi nhánh). Cần issue + PR `chore/` riêng, sửa ở SSoT nguồn của `/sync` vì `agent/scripts/sync.sh` ghi đè `hooks/` (ghi ở `TODO.md` M2m).

### 13.2 Reviewer (không có mức Chặn)

| # | Mức | Góp ý | Xử lý |
|---|-----|-------|-------|
| 1 | Nên sửa | Miễn SL-028 cho `studio.html` trong `validate_rules.py` không đạt mục đích (SL-029 vẫn chặn), hook chạy từ repo gốc, `/sync` ghi đè, ngoài § 9 | Đã gỡ khỏi PR (`7a0009d`); việc riêng `chore/` |
| 2 | Gợi ý | `[ARCHIVE_FAILED]` chỉ nằm trong log | Đã sửa (`8e1821c`): `GET /job` gom dòng `[ARCHIVE_FAILED] ` vào `notices`, banner hiện |
| 3 | Gợi ý | `video_detail` quét thư mục nhiều lần | Đã sửa: gọi `_folders()` / `_failed_folders()` một lần |
| 4 | Gợi ý | Thư mục thật "Tạo lỗi" (rmtree dở) che hồ sơ cùng tên | Đã sửa: hồ sơ thắng thư mục `create_failed` cùng tên, cả danh sách lẫn chi tiết |
| 5 | Gợi ý | DR còn "Đề xuất" | Đã sửa (mục này) |
| — | Ngoài phạm vi | Link Drive ở banner job (`studio.html` dòng ~2517, `job.drive_link`) không kiểm tiền tố `https://drive.google.com/` | Chưa sửa, ghi nợ `TODO.md` |

### 13.3 Tester (nguyên văn `test103.md`)

| ID | Kết quả | Bằng chứng |
|----|---------|------------|
| D-1 | PASS | demo.approve thật: _approved/<tên> có đúng approved.json, post.txt, product.json, script.json (thư mục gốc có audio_0.mp3, canh_1.png, video.mp4, _bo_x không bị chép); thư mục gốc đã xoá; sha256 script/product khớp bản gốc |
| D-2 | PASS | {"drive_link":"https://drive.google.com/drive/folders/FAKE1","approved_at":"2026-12-12T17:41:23","kind":"product"} khớp regex |
| D-3 | PASS (gate giả) | travel.approve đầy đủ -> write_post_kit -> _move_to_drive: rc=0, hồ sơ có approved.json, credits.txt, facts.json, post.txt, script.json, topic.json (clip_*, img_*, video không chép); kind=travel; thư mục gốc xoá. Các cổng missing_scenes/uses_subjects/unconfirmed_scenes/pending_claims/check_script/stale_facts bị giả (không có thư mục travel thật để dựng fixture hợp lệ); đường Drive/archive/xoá là code thật |
| D-4 | PASS | demo: {'status':'drive_failed'}, không có _approved/<tên>, thư mục còn. Travel: rc=7 (EXIT_DRIVE_FAILED), thư mục còn, không hồ sơ |
| D-5 | PASS | _approved là file: demo.approve in [ARCHIVE_FAILED], thư mục còn; travel (archive giả trả False): rc=0, thư mục còn; copy2 lỗi giữa chừng: trả False, không còn .tmp_* |
| D-6 | PASS | keep-local (demo và travel keep_local): thư mục còn + hồ sơ có; Studio chỉ 1 mục (thư mục thật, label approved); chi tiết drive_link=https://drive.google.com/k |
| D-7 | PASS | không DRIVE_FOLDER_ID: thư mục còn, không có _approved/<tên> |
| D-8 | PASS | duyệt lại cùng tên: approved_at 17:41:23 -> 17:41:24, không lỗi, không .tmp_* |
| D-9 | PASS | GET /videos có label archived, has_video false; GET chi tiết có title, post_text, drive_link, approved_at, lines (cả qua uvicorn thật) |
| D-10 | PASS | PUT, render, approve, capcut, DELETE, files/script.json, video với tên hồ sơ: 404 hết (có X-Studio:1); listdir hồ sơ không đổi. Thêm: approve hồ sơ qua uvicorn 404, thiếu header 403 |
| D-11 | PASS | evil symlink -> 404; ..%2F_trash -> 404; drive_link "javascript:alert(1)": detail drive_link=null, DOM (Playwright) không có nút Mở trên Drive, chỉ có link sản phẩm |
| D-12 | PASS | 5 thư mục (approved, create_failed, layout, needs_images, view_only): GET /videos + từng chi tiết của main (git archive) == nhánh (bỏ drive_link) |
| E-1 | PASS | POST /approve qua uvicorn + Drive giả: mục chuyển sang tab "Đã duyệt" (đếm 1), nhãn "Đã lưu trên Drive"; thư mục gốc xoá |
| E-2 | PASS (Playwright headless) | không <video>; có ngày duyệt 12/12/2026, ô chữ đăng kèm readonly, "Chép chữ đăng kèm" chép "Cap Ca phe Test #x #y" (đúng), href Mở trên Drive = https://drive.google.com/drive/folders/E2EFAKE, lời từng cảnh, thanh nút #bar ẩn, không input sửa, không nút Xoá. Không lỗi console. Ảnh: e2_archived.png |
| E-3 | PASS | tìm "ca phe" ra mục hồ sơ; "zzzz" -> "Không có video nào khớp." |
| E-4 | PASS | /api/creator/videos của nhánh == main trên cùng dữ liệu có _approved (7 video); không tên hồ sơ nào lọt vào; api/creator.py không nằm trong diff |
| Hồi quy nhãn | PASS | view_only, create_failed, approved, layout, needs_images giống main (D-12) |
| Selfcheck | PASS | video_paths.py OK; selfcheck_layout ALL OK; selfcheck_motion ALL OK; script_review.py --selftest OK; thêm selfcheck_delete ALL OK, selfcheck_studio_job OK |

Tester ghi thêm (nguyên văn ý):

- Lỗi nhẹ: `script.json` trong hồ sơ có `caption` không phải chuỗi → `_title()` ném `AttributeError` → `GET /videos` trả 500. **Đã sửa** ở `8e1821c` (`str(...)` cho `caption`, `name`, `hashtags`).
- Sau `[ARCHIVE_FAILED]` thư mục còn, video đã lên Drive, lệnh trả thành công (travel còn đánh Sheet `done`); duyệt lại sẽ tải Drive lần nữa (demo không `replace_existing`, có thể trùng thư mục Drive). Theo DR; ghi nợ `TODO.md`.
- Người dùng tự kiểm: bố cục thật trên trình duyệt; duyệt 1 video với Drive thật; 1 video du lịch thật đi hết cổng duyệt; khởi động lại Studio (uvicorn cũ trên :8000 không có nhãn mới).

Vòng test lại sau `8e1821c` (`test103b.md`, Tester, Playwright 390 px và 1280 px, VIDEO_ROOT tạm, không Gemini/Groq/Drive/Sheet thật): tất cả PASS.

| Ca | Kết quả | Bằng chứng ngắn |
|---|---|---|
| Thẻ archived có dòng phụ "Video ở Drive, máy chỉ giữ chữ đăng kèm" | PASS | Cả 3 thẻ, không vỡ hay tràn |
| Chi tiết có link Drive | PASS | "Duyệt ngày …", câu giải thích mới, nút "Mở video trên Drive" |
| Chi tiết thiếu link | PASS | "Chưa có liên kết Drive, hãy tìm theo tên thư mục: …"; đúng cả khi `drive_link` là null hoặc `javascript:` |
| Ô tìm khớp ở tab khác | PASS | "Có 1 video khớp ở tab Đã duyệt"; không khớp ở đâu thì chỉ "Không có video nào khớp." |
| XSS (caption `<b>`, lời `<i>`, tên `<b>`) | PASS | Hiện nguyên chữ, không dialog, không lỗi trang |
| Bố cục | PASS (máy) | Không cuộn ngang, chữ xuống dòng gọn |
| `caption`/`hashtags`/`segments`/`name` sai kiểu | PASS | List và detail đều 200 |
| `create_failed` trùng tên hồ sơ | PASS | 1 mục, nhãn `archived` |
| `/job` notices có `[ARCHIVE_FAILED]` | PASS | Cả exit 0 và exit 7; log sạch thì notices rỗng (log dựng giả, chưa chạy job approve thật) |
| Hồi quy selfcheck | PASS | `video_paths.py`, layout, motion, studio_job, delete |

Chưa kiểm: banner Studio hiển thị `[ARCHIVE_FAILED]` ra sao (mới kiểm API trả đúng `notices`); nhãn view_only/create_failed/approved dựa vào D-12 vòng trước và selfcheck.

### 13.4 MKTG (chế độ 2, đọc diff, chưa xem giao diện thật). Không có mức Chặn

| # | Góp ý | Xử lý |
|---|-------|-------|
| 1 | Ô tìm chỉ lọc trong tab đang mở | Đã sửa: không khớp ở tab này thì báo "Có N video khớp ở tab <tên>" (hoặc "tab khác") |
| 2 | Thẻ hồ sơ thiếu dòng phụ; thumbnail | Dòng phụ "Video ở Drive, máy chỉ giữ chữ đăng kèm": đã sửa. Thumbnail riêng (biểu tượng Drive): **hoãn** |
| 3 | Câu giải thích thiếu lý do + việc tiếp theo | Đã sửa: "Sau khi duyệt, video được đưa lên Drive và xoá khỏi máy cho nhẹ. Muốn đăng lên TikTok: tải video từ Drive về, rồi dán chữ đăng kèm bên dưới." |
| 4 | Không có link Drive thì không báo gì; nhãn nút | Đã sửa: "Chưa có liên kết Drive, hãy tìm theo tên thư mục: <tên>"; nút đổi thành **Mở video trên Drive** (tiền tố link lọc ở backend) |
| 5 | Ngày duyệt chôn trong câu | Đã sửa: dòng riêng "Duyệt ngày …" |
| 6 | Tooltip phân biệt "Đã duyệt" / "Đã lưu trên Drive" | **Hoãn** |
| 7 | Câu "Muốn làm lại video này…" | Không làm |
| 8 | Tab trống: báo video duyệt trước ngày triển khai không có hồ sơ | **Hoãn** trên giao diện; đã ghi vào hướng dẫn vận hành (Bước 5) |

### 13.5 Câu hỏi mở

Q-1, Q-2, Q-3: chưa làm (xem § 12). Q-2 ghi nợ ở `TODO.md` M2m.

## 14. Liên quan

- Issue #103 (yêu cầu), #59 (nhãn sai khi Drive lỗi), #16 (Drive lỗi không đánh dấu done), #55 (`_trash`).
- DR-0001 (Studio), DR-0014 (`stage`, file `_…` không lên Drive), DR-0015 (Duyệt du lịch).
- Code: `demo.py` `move_to_drive` / `approve` / `publish`; `travel.py` `_move_to_drive` / `approve`; `exercise.py` dòng 705; `video_paths.py`; `backend/app/api/studio.py` `_folders` / `_label` / `list_videos` / `video_detail`; `backend/app/api/creator.py` dòng 45; `drive_upload.py` dòng 128.
