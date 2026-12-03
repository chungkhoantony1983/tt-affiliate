# DR-0020: Studio: Tải/bỏ clip cho từng cảnh & ô đánh dấu ảnh/clip đã có chữ sẵn (DR-0016 GĐ 2)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| ✅ Đã duyệt | 2026-11-30 (duyệt 2026-12-01, thêm § 2.1 làm ngầm) | Subagent BA (Issue #50 GĐ 2) | Người dùng |

Capability: `video-render` · GitHub issue: #50 (Giai đoạn 2) · Nhánh: `feat/issue-50-studio-clip` (worktree `.worktrees/issue-50-studio-clip`) · Cấp: M

Vai trò: **BA** = `ba` · **Dev** = `dev` · **Reviewer** = `reviewer` · **Tech Lead** = `techlead` · **Tester** = `tester` · **MKTG** = `marketing`.

> **Số DR**: DR-0020 (kế thừa và chi tiết hóa Giai đoạn 2 từ DR-0016; số DR lớn nhất trước đó là DR-0018).
>
> **Quan hệ với DR-0016**: DR này triển khai cụ thể các hạng mục công việc Giai đoạn 2 đã được định hướng trong [DR-0016](file:///Users/mkstore/Documents/project/tiktok_affiliate/.worktrees/issue-50-studio-clip/docs/decision-records/DR-0016-video-motion-captions-transitions-clips.md) (§ 4.3, § 5 #10–#12, § 9, § 10.1 D-30–D-39, § 10.2 E-3). Không thay đổi các quyết định dựng của Giai đoạn 1 đã hoàn thành.

---

## 1. Bối cảnh

### 1.1 Vấn đề gốc

Ở Giai đoạn 1 (DR-0016, commit 77eceeb), bộ dựng `video_motion.py` trong `demo.py` đã hoàn thành việc tạo video chuyển động, hỗ trợ nhận clip `canh_{i+1}.mp4` hoặc `.mov` thay cho ảnh tĩnh, tách lớp chữ độc lập, phụ đề hiển thị theo cụm và công tắc `image_has_text` trong `script.json` để ẩn phụ đề khi hình có chữ sẵn.

Tuy nhiên, người vận hành (không rành kỹ thuật, không dùng dòng lệnh CLI) hiện gặp các bất tiện:
1. **Chưa có cách tải clip trên web Studio**: Muốn dùng clip cho một cảnh, người vận hành phải tự đổi tên file rồi sao chép thủ công vào thư mục video trong hệ thống tập tin máy tính.
2. **Không có nút bỏ clip**: Nếu muốn quay lại dùng ảnh sản phẩm/ảnh tĩnh, người vận hành phải tự vào thư mục xóa file clip bằng tay.
3. **Chưa thể bật ô "ảnh/clip đã có chữ sẵn" trên Studio**: GĐ 1 chỉ hỗ trợ cờ `image_has_text` trong file JSON `script.json`. Khi ảnh AI hoặc clip lỡ có chữ, người vận hành chưa có ô checkbox để tắt phụ đề cảnh đó trên giao diện web.
4. **Thiếu phản hồi trực quan khi clip hỏng**: Nếu file clip tải vào bị lỗi giải mã hoặc sai định dạng, `demo.py` tự động bỏ qua clip và dùng ảnh (`clip_warning`), nhưng trên Studio người vận hành không nhìn thấy thông báo nhắc nhở để biết clip bị hỏng và cần tải lại clip khác.
5. **Rủi ro tiến trình nền bị treo giữ khóa job**: Studio chạy các lệnh `demo.py` thông qua tiến trình con (`subprocess`). Nếu tiến trình render FFmpeg gặp trục trặc hoặc kéo dài quá lâu, khóa `_job_lock` của Studio có thể bị kẹt vô thời hạn khiến không thể thực hiện các thao tác tiếp theo.

### 1.2 Cái đã có từ Giai đoạn 1 và dùng lại

- `demo.py`: Cơ chế tìm và ưu tiên clip `_scene_clip_file` (`canh_{i+1}.mp4`, `.mov`), ghi `clip_warning` vào segment khi clip hỏng, cơ chế đổi tên file đồng bộ `SCENE_FILE_EXTS = IMAGE_EXTS + CLIP_EXTS`, logic ẩn phụ đề khi `seg.get("image_has_text")` là `true`.
- `backend/app/api/studio.py`: Kiến trúc xử lý tác vụ nền `_job_lock`, API upload ảnh `upload_image`, cơ chế phục vụ static file qua `folder_file`, bộ chuẩn hóa dữ liệu video `video_detail`.
- `backend/app/web/studio.html`: Giao diện chi tiết video với danh sách các cảnh (`sceneMarkup`), quản lý trạng thái `dirty` và thanh hành động `updateBar`.

### 1.3 Ràng buộc ngoài & nguyên tắc bất biến

- **Chi phí**: $0, không tốn thêm bất kỳ quota Groq hay Gemini API nào.
- **Tuân thủ quy tắc dịch vụ cục bộ**:
  - Không sửa `app.html` (đang xét duyệt TikTok App).
  - Mọi thao tác ghi phải có header `X-Studio: 1` (C-0001-3).
  - Mọi thao tác dựng và duyệt video do `demo.py` thực hiện, API backend chỉ đọc/ghi file và gọi subprocess (C-0001-2).
  - Không cho phép chỉnh sửa/tải clip khi video đang trong bước soạn bố cục `script.json -> stage: script_review` (C-0014-9).
  - Không áp dụng tải clip tùy biến cho video du lịch (video du lịch quản lý clip qua cơ chế trích xuất dữ kiện `topic.json` / `travel.py`).

### 1.4 Đánh giá chi phí (P02)

| Thao tác | Tốn gì | Nguồn xác thực |
|----------|--------|----------------|
| Tải clip lên thư mục video (`.mp4`, `.mov`) | $0, lưu ổ đĩa cục bộ | Code `studio.py` |
| Bỏ clip cảnh | $0, xóa file cục bộ | Code `studio.py` |
| Xem trước clip cảnh trên Studio web | $0, phát trực tiếp từ local FastAPI | Trình duyệt + FastAPI `FileResponse` |
| Đánh dấu `image_has_text` | $0, ghi vào `script.json` | Code `studio.py` |
| Dựng lại video sau khi tải clip/đánh dấu chữ | $0, FFmpeg chạy trên máy local; 0 Groq; 0 Gemini; 0 edge-tts | `demo.py --render-only` |

---

## 2. Quyết định

1. **Bổ sung API tải và bỏ clip cho từng cảnh**:
   - `POST /api/studio/videos/{folder}/clip`: Nhận stream nhị phân (raw bytes body) của clip MP4 hoặc MOV (tối đa 15 MB). Lưu thành `canh_{index+1}.mp4` (hoặc `.mov`), tự động xóa file clip khác đuôi cùng số cảnh. Giữ nguyên ảnh tĩnh `canh_{index+1}.*` làm hình dự phòng fallback.
   - `DELETE /api/studio/videos/{folder}/clip`: Xóa file clip `canh_{index+1}.(mp4|mov)`, giữ nguyên ảnh tĩnh, xóa `clip_warning` cũ.
   - Cả hai thao tác đều tự động xóa cờ `image_has_text` (uncheck) của cảnh đó và đặt `needs_render = True`.
2. **Hỗ trợ ô đánh dấu "Ảnh/clip này đã có chữ sẵn" (`image_has_text`)**:
   - Bổ sung trường `image_has_text: Optional[bool]` trong schema `SegmentEdit` của `PUT /api/studio/videos/{folder}`.
   - Thêm ô checkbox tại từng cảnh trên giao diện web Studio. Khi được đánh dấu, lưu vào `script.json`, đánh dấu `needs_render = True`.
3. **Mở rộng phục vụ tệp xem trước clip**:
   - Cập nhật biểu thức chính quy `SERVED_FILE` trong `studio.py` để phục vụ `canh_\d+\.(mp4|mov)` qua endpoint `GET /api/studio/videos/{folder}/files/{name}` với `media_type` phù hợp (`video/mp4` hoặc `video/quicktime`), chặn đứng path traversal.
4. **Cung cấp phản hồi và hướng dẫn trực quan trên giao diện Studio (MKTG & UX)**:
   - Thẻ cảnh: Khung hiển thị video xem trước 9:16 cho clip, nút "Tải clip", "Bỏ clip", thông báo độ dài cảnh (`"Cảnh này dài X giây; clip dài hơn sẽ bị cắt phần cuối"`).
   - Banner cảnh báo clip lỗi: Khi `seg.clip_warning` tồn tại, hiển thị `"Clip cảnh N không dùng được, video đang dùng ảnh. Hãy tải clip khác (MP4)."`.
   - Nhắc nhở quy định nội dung AI: `"Ảnh/clip không có chữ hay phụ đề. Clip AI chỉ cho người, bối cảnh, vấn đề; không vẽ sản phẩm, không vẽ da/cơ thể trước-sau."`.
   - Cảnh báo video cũ trước khi bấm "Dựng lại video": `"Video sẽ có kiểu mới (chuyển động, phụ đề), khác bản đang xem."`.
   - Cảnh báo đăng TikTok: `"Khi đăng: BẬT nhãn 'Nội dung do AI tạo'."`.
5. **Thiết lập giới hạn thời gian chờ (Timeout) cho subprocess gọi `demo.py`**:
   - Áp dụng timeout tối đa 1200 giây (20 phút) cho subprocess chạy `demo.py`. Hết thời gian thì tự động hủy tiến trình, giải phóng khóa `_job_lock`, ghi log lỗi và hiển thị thông báo rõ ràng cho người dùng, ngăn ngừa treo server.
6. **Kiểm clip ngầm ngay lúc tải và báo tóm tắt** (bổ sung 2026-12-01 theo yêu cầu người dùng): Studio đọc thử clip (`video_motion.probe_clip`, chỉ giải mã 1 khung hình, ≤ 60 s, không dựng) **trước khi** lưu. Clip hỏng bị từ chối ngay với câu dễ hiểu, thay vì người vận hành phải dựng xong mới thấy `clip_warning`. Clip đọc được → trả về một câu tóm tắt việc máy sẽ làm với clip đó (cắt bớt / chiếu chậm / nối ảnh), hiện trên thanh hành động.

### 2.1 Nguyên tắc: máy làm ngầm, người chỉ làm việc cần mắt người

Người vận hành không rành kỹ thuật, chỉ muốn đạt yêu cầu với ít thao tác nhất. Việc nào máy tự quyết đúng được thì máy làm và **báo tóm tắt kết quả**; việc cần mắt/ý người thì giữ làm tay.

| Việc | Ai làm | Người vận hành thấy gì |
|------|--------|------------------------|
| Đặt tên file `canh_N.mp4`, bỏ clip cũ khác đuôi, giữ ảnh dự phòng | Máy | Không cần biết |
| Kiểm clip mở được không, độ dài so với cảnh | Máy, ngay lúc tải | `"Clip 8,0 giây, cảnh dài 5,2 giây: video dùng 5,2 giây đầu của clip."` hoặc lời từ chối rõ lý do |
| Cắt clip dài, chiếu chậm clip ngắn (tối đa 1,6 lần), nối ảnh khi vẫn thiếu | Máy (`video_motion.py`, đã có) | Nằm trong câu tóm tắt trên |
| Bỏ cờ "đã có chữ sẵn" khi thay ảnh/clip mới (C-0020-2) | Máy | Ô tự bỏ tích |
| Gỡ treo khi dựng quá 20 phút (C-0020-4) | Máy | Thông báo lỗi, bấm dựng lại được |
| Nhận biết video cũ/kiểu mới, có nội dung AI | Máy | Câu nhắc, badge nhãn AI |
| Tạo clip trong Gemini app, chọn clip nào cho cảnh nào | **Người** | Nút "Tải clip" |
| Nhìn xem ảnh/clip có chữ sẵn không | **Người** (không làm OCR, § 11) | Ô tích |
| Bấm "Dựng lại video" | **Người**, 1 lần sau khi sửa xong mọi cảnh | Dựng tự động sau mỗi lần tải sẽ chặn lần tải cảnh tiếp theo (một job một lúc) và tốn vài phút FFmpeg mỗi lần |
| Bật nhãn "Nội dung do AI tạo" khi đăng | **Người** (Content Posting API không làm được) | Badge cam |

---

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | API nhận raw binary clip + MIME sniffing 4-byte đầu + serving qua `/files/` sẵn có | ⭐ | Đồng bộ hoàn toàn với cách thức upload ảnh hiện tại của Studio, kiểm tra chặt chẽ magic bytes, không cần thêm thư viện bên ngoài. |
| B | Dùng `multipart/form-data` qua FastAPI UploadFile | ✗ | Làm lệch chuẩn thiết kế API của Studio (`/image`, `/staging-image` đều nhận raw body + query params); tăng độ phức tạp xử lý multipart streaming. |
| C | Chỉ cho phép tải clip ở CLI, Studio chỉ xem | ✗ | Người vận hành không thể dùng CLI hàng ngày, vi phạm mục tiêu của Milestone 2 và Issue #50. |

---

## 4. Thay đổi cấu trúc

### 4.1 Chi tiết API Backend (`backend/app/api/studio.py`)

#### A. Endpoint Tải clip (`POST /api/studio/videos/{folder}/clip`)

- **URL**: `POST /api/studio/videos/{folder}/clip?index={scene_index}`
- **Headers yêu cầu**:
  - `X-Studio: 1` (Bắt buộc; thiếu trả HTTP 403 Forbidden).
  - `Content-Length`: tối đa 15 * 1024 * 1024 bytes (15 MB).
- **Body**: Dữ liệu nhị phân nguyên bản của tệp video (raw binary).
- **Kiểm tra hợp lệ & mã lỗi**:
  - Kích thước > 15 MB: Trả HTTP 413 Payload Too Large, detail: `"Clip lớn hơn 15 MB. Hãy dùng clip ngắn khoảng 8 giây."` (khớp D-32).
  - Kiểm tra 4 bytes tại offset 4..8 của dữ liệu (magic bytes chuẩn MP4/MOV):
    - Dữ liệu phải có độ dài >= 8 bytes và `data[4:8]` phải nằm trong tập `[b"ftyp", b"moov", b"wide", b"mdat", b"free"]`.
    - Nếu không thỏa mãn: Trả HTTP 400 Bad Request, detail: `"Chỉ nhận clip MP4 hoặc MOV. Hãy tải lại file gốc từ Gemini."` (khớp D-31).
  - Nếu đang có job chạy khác: Trả HTTP 409 Conflict (khớp D-34).
  - Nếu video đang ở trạng thái soạn bố cục (`script.get("stage") == "script_review"`): Trả HTTP 409 Conflict, detail: `"Hãy dựng video theo bố cục mới trước, rồi tải clip"` (khớp D-34).
  - Nếu là thư mục video du lịch (`studio_travel.is_travel(path)`): Trả HTTP 400 Bad Request, detail: `"Video du lịch không dùng clip tự tải ở đây"` (khớp D-35).
  - Nếu thư mục là `view_only`: Trả HTTP 409 Conflict.
  - Nếu `index` ngoài dải `0 <= index < len(segments)`: Trả HTTP 400 Bad Request, detail: `"Số cảnh không hợp lệ"`.
- **Hành vi xử lý**:
  - Xác định phần mở rộng tệp: Nếu `data[4:8] == b"moov"` hoặc `b"wide"` hoặc `data[8:12] == b"qt  "` thì đuôi là `.mov`, ngược lại mặc định là `.mp4`.
  - Xóa clip cũ nếu có: `(path / f"canh_{index + 1}.mp4").unlink(missing_ok=True)` và `(path / f"canh_{index + 1}.mov").unlink(missing_ok=True)`.
  - Giữ nguyên ảnh tĩnh `canh_{index + 1}.*` (nếu có) để làm hình dự phòng fallback khi render (D-30).
  - **Kiểm ngầm (§ 2 #6)**, ngoài `_job_lock`: ghi ra file tạm `_clip_tmp_<ngẫu nhiên>{ext}` trong thư mục video (tên bắt đầu `_` nên Drive bỏ qua), chạy `video_motion.probe_clip`. Lỗi → xoá file tạm, HTTP 400 `"Clip này không mở được (file hỏng hoặc không phải video). Hãy tải lại file gốc từ Gemini."`.
  - Ghi tệp: `os.replace` file tạm thành `canh_{index + 1}{ext}` (dưới `_job_lock`).
  - Trả thêm `clip_note`: câu tóm tắt theo độ dài clip `c` và độ dài cảnh `d = duration + GAP`: `c ≥ d` → "dùng d giây đầu"; `c·1,6 ≥ d` → "chiếu chậm lại cho vừa"; còn lại → "chiếu chậm rồi nối ảnh của cảnh thêm X giây".
  - Cập nhật `script.json`:
    - Xóa cờ có sẵn chữ: `script["segments"][index].pop("image_has_text", None)` (C-0020-2, D-30).
    - Xóa cảnh báo clip lỗi cũ: `script["segments"][index].pop("clip_warning", None)`.
    - Đặt cờ dựng lại: `script["needs_render"] = True`.
    - Ghi lại `script.json`.
  - Trả về: Kết quả hàm `video_detail(folder)`.

#### B. Endpoint Bỏ clip (`DELETE /api/studio/videos/{folder}/clip`)

- **URL**: `DELETE /api/studio/videos/{folder}/clip?index={scene_index}`
- **Headers yêu cầu**: `X-Studio: 1`.
- **Hành vi xử lý**:
  - Kiểm tra `_job_lock`, trạng thái job, folder tồn tại, không phải travel, index hợp lệ.
  - Xóa các tệp `canh_{index + 1}.mp4` và `canh_{index + 1}.mov` nếu tồn tại.
  - Tuyệt đối không xóa file ảnh tĩnh `canh_{index + 1}.*` (C-0020-3, D-36).
  - Xóa `clip_warning` trên cảnh đó (nếu có).
  - Đặt `script["needs_render"] = True`, ghi `script.json`.
  - Trả về: Kết quả hàm `video_detail(folder)`.

#### C. Mở rộng phục vụ tệp tĩnh (`SERVED_FILE`)

- Cập nhật regex trong `studio.py`:
  ```python
  SERVED_FILE = re.compile(r"^(canh_\d+|anh_sp_\d+|img_\d+)\.(png|jpg|jpeg|webp)$|^canh_\d+\.(mp4|mov)$")
  ```
- Endpoint `GET /api/studio/videos/{folder}/files/{name}`:
  - Nếu `name` kết thúc bằng `.mp4`: gán `media_type="video/mp4"`.
  - Nếu `name` kết thúc bằng `.mov`: gán `media_type="video/quicktime"`.
  - Header: `Cache-Control: no-store`.
  - Kiểm tra bảo mật: Các yêu cầu dạng `../x.mp4`, `canh_1.mp4.exe`, hoặc `audio_0.mp3` đều không khớp regex và trả về HTTP 404 (D-37).

#### D. Cập nhật Lưu Video (`PUT /api/studio/videos/{folder}`) và `SegmentEdit`

- Trong `SegmentEdit`:
  ```python
  class SegmentEdit(BaseModel):
      line: str
      text: str = ""
      image_has_text: Optional[bool] = None  # DR-0020 (GĐ 2)
      subs: Optional[Dict[str, str]] = None
      subject: Optional[List[str]] = Field(None, max_length=10)
      card_text: Optional[str] = Field(None, max_length=120)
  ```
- Trong `_save_video`:
  - Khi cập nhật `segments[i]`:
    - Nếu `new.image_has_text is not None`:
      - So sánh giá trị mới với `bool(seg.get("image_has_text"))`.
      - Nếu khác nhau: cập nhật `seg["image_has_text"] = bool(new.image_has_text)` và gán `needs_render = True`.
- Trong `_upload_image` (khi tải ảnh scene mới):
  - Tự động bỏ cờ `image_has_text` của cảnh đó: `script["segments"][index].pop("image_has_text", None)` (C-0020-2).

#### E. Mở rộng dữ liệu `video_detail` trả về cho Client

- Với mỗi segment trong `segments`:
  - `clip_name`: tên file clip nếu tồn tại (vd `"canh_1.mp4"`), ngược lại `None`.
  - `clip_url`: URL xem clip nếu tồn tại (vd `"/api/studio/videos/{folder}/files/canh_1.mp4?v={mtime}"`), ngược lại `None`.
  - `has_clip`: `bool(clip_name)`.
  - `has_image`: `bool(image_url)`.
  - `image_has_text`: `bool(seg.get("image_has_text"))`.
  - `clip_warning`: `seg.get("clip_warning")` (chuỗi thông báo nếu clip bị lỗi ở lần render trước).
  - `scene_duration`: thời lượng ước tính tính bằng giây (`round(seg.get("duration", 0), 1)`).
- Ở cấp độ video detail:
  - `is_legacy_render`: `bool(has_video and not script.get("motion_rendered") and not (path / "_scene_0.mp4").exists())` — xác định video tạo từ trước khi có motion renderer để hiện câu nhắc trước nút "Dựng lại video".
  - `has_ai_content`: `bool` — video có chứa ít nhất một cảnh có ảnh AI, clip AI, hoặc dùng giọng đọc Gemini.

#### F. Giới hạn thời gian chờ Subprocess (Timeout Protection)

- Trong hàm xử lý job chạy `demo.py`:
  - Đặt `STUDIO_JOB_TIMEOUT_S = 1200` (20 phút).
  - Sử dụng cơ chế wait with timeout hoặc watcher thread. Khi vượt quá 1200 giây:
    - Gửi tín hiệu ngắt / kill tiến trình (`_proc.kill()`).
    - Ghi thông báo timeout vào log file: `"[JOB_TIMEOUT] Tiến trình chạy quá 20 phút và đã được tự động dừng."`.
    - Dọn dẹp trạng thái job, giải phóng `_job_lock`, đặt `state = "error"` với thông báo phù hợp để các job sau có thể tiếp tục thực thi bình thường (D-39).

---

### 4.2 Giao diện Studio (`backend/app/web/studio.html`)

#### A. Khu vực từng cảnh (`sceneMarkup`)

1. **Hiển thị hình ảnh / clip của cảnh**:
   - Khung xem trước (Media Preview):
     - Nếu có clip: Hiển thị thẻ `<video class="thumb video-thumb" src="${s.clip_url}" muted loop playsinline>` kèm nhãn phụ "Clip". Hỗ trợ phát/dừng khi di chuột (hover) và khi **chạm/bấm trực tiếp** (click/tap) để thân thiện với cả chuột và màn hình cảm ứng (góp ý MKTG #4).
     - Nếu có ảnh tĩnh dự phòng bên cạnh: Hiển thị ảnh nhỏ với chú thích "Ảnh dự phòng".
     - Nếu chỉ có ảnh: Hiển thị `<img>` như hiện tại.
   - Các nút thao tác:
     - Nút **"Tải clip"** (hoặc "Đổi clip" nếu đã có): Mở hộp thoại chọn tệp nhận `.mp4`, `.mov`. Sau khi tải lên thành công, thanh hành động phía dưới hiện thông báo: `"Đã lưu clip cảnh ${s.index + 1}. Bấm 'Dựng lại video' để áp dụng."` (góp ý MKTG #5).
     - Nút **"Bỏ clip"** (chỉ hiển thị khi `s.has_clip == true`): Khi bấm, mở hộp thoại xác nhận: `confirm("Bỏ clip cảnh này và quay lại dùng ảnh dự phòng?")` (hoặc modal `ask()`; góp ý MKTG #1). Chỉ khi người dùng bấm đồng ý mới gọi API `DELETE /clip`. Sau khi bỏ thành công, thanh hành động hiện thông báo tương ứng.
     - Nút tải ảnh ("Tải ảnh lên" / "Đổi ảnh") giữ nguyên cho cảnh story.
2. **Ô đánh dấu ảnh/clip đã có chữ sẵn**:
   - Checkbox được tách nhãn và bổ sung lời khuyên (góp ý MKTG #2):
     ```html
     <div class="has-text-box">
       <label class="cb-label">
         <input type="checkbox" data-has-text="${s.index}" ${s.image_has_text ? "checked" : ""}>
         <span>Ảnh/clip đã có chữ sẵn (tắt phụ đề cảnh này)</span>
       </label>
       <div class="hint">Khuyên dùng: Nên tạo ảnh/clip không có chữ để video hiển thị đẹp nhất.</div>
     </div>
     ```
   - Khi người dùng bấm checkbox: Đánh dấu trạng thái trang là `dirty = true`, cập nhật thanh hành động.
3. **Các câu chữ chỉ dẫn & thông báo**:
   - Cạnh nút tải:
     - `"Ảnh/clip không có chữ hay phụ đề. Clip AI chỉ cho người, bối cảnh, vấn đề; không vẽ sản phẩm, không vẽ da/cơ thể trước-sau."`
     - `"Cảnh này dài ${s.scene_duration} giây; clip dài hơn sẽ bị cắt phần cuối."`
   - Khi cảnh có `clip_warning`:
     - Hiển thị banner cảnh báo trong thẻ cảnh: `"Clip cảnh ${s.index + 1} không dùng được, video đang dùng ảnh. Hãy tải clip khác (MP4)."` (D-38).

#### B. Cảnh báo chung trên giao diện

1. **Trước nút "Dựng lại video"** (đối với video cũ chưa dựng kiểu mới `v.is_legacy_render == true`):
   - Hiển thị dòng nhắc nhở: `"Video sẽ có kiểu mới (chuyển động, phụ đề), khác bản đang xem."` (D-38).
2. **Nhắc nhở nội dung AI khi đăng**:
   - Trong thẻ "Chữ đăng kèm video" hoặc checklist:
     - Hiển thị nổi bật bằng **khung viền / badge màu cam/vàng** (góp ý MKTG #3): `"Khi đăng: BẬT nhãn 'Nội dung do AI tạo'."` (D-38).

#### C. Xử lý phản hồi lỗi ở Client:
- Khi người dùng chọn file > 15 MB: Không gửi request, hiển thị banner/thông báo ngay: `"Clip lớn hơn 15 MB. Hãy dùng clip ngắn khoảng 8 giây."` (khớp D-32).
- Khi người dùng chọn file sai đuôi: `"Chỉ nhận clip MP4 hoặc MOV. Hãy tải lại file gốc từ Gemini."` (khớp D-31).

---

## 5. Kế hoạch công việc theo vai trò

| # | Nhiệm vụ | Vai trò | Đầu vào | Kết quả đầu ra | Vị trí |
|---|----------|---------|---------|----------------|--------|
| 1 | Duyệt DR-0020 | Người dùng / BA | DR-0020 | Quyết định duyệt | DR-0020 |
| 2 | Triển khai API tải/bỏ clip, serving static clip, `image_has_text` trong PUT, timeout subprocess | Dev | DR-0020 § 4.1 | Mã nguồn backend hoàn chỉnh | `backend/app/api/studio.py` |
| 3 | Triển khai UI Studio: nút tải/bỏ clip, xem clip, checkbox `image_has_text`, các câu chữ nhắc nhở và cảnh báo | Dev | DR-0020 § 4.2 | Giao diện Studio hoàn chỉnh | `backend/app/web/studio.html` |
| 4 | Soát diff code: kiểm tra bảo mật file upload, path traversal, `X-Studio: 1`, tuân thủ các ràng buộc `C-0020` | Reviewer + Tech Lead | Git diff | Báo cáo review | — |
| 5 | Kiểm thử độc lập trên bản sao video theo bảng DoD D-30 đến D-39, D-43, D-44 và ca E-3 | Tester | Bảng DoD § 10 | Báo cáo kiểm thử chi tiết | — |
| 6 | Đánh giá độ dễ dùng giao diện Studio, kiểm tra vị trí nhãn và câu từ hiển thị cho người vận hành | MKTG | Giao diện Studio chạy thật | Báo cáo UX/MKTG | — |
| 7 | Cập nhật tài liệu SSoT (`video-render.md`, `huong-dan-van-hanh-hang-ngay.md`, `TODO.md`) | BA | Code và test report | Tài liệu SSoT cập nhật | `docs/` |

---

## 6. Rủi ro và giả định

| Mã | Nội dung rủi ro | Mức độ | Biện pháp giảm thiểu |
|----|-----------------|--------|----------------------|
| R-1 | Clip người dùng tải lên có kích thước rất lớn hoặc codec lạ không tương thích | Thấp | Chặn cứng giới hạn 15 MB (`MAX_UPLOAD`); kiểm tra 4 byte magic format (`ftyp`, `moov`...); `demo.py` đã có bước `probe_clip` an toàn ở GĐ 1. |
| R-2 | Trình duyệt không phát được video MOV (`video/quicktime`) | Thấp | Gợi ý người dùng ưu tiên MP4 từ Gemini app; nếu MOV không phát được preview, video vẫn hiển thị tên file và khi render FFmpeg vẫn giải mã tốt. |
| R-3 | Người vận hành quên không bỏ cờ `image_has_text` khi đã thay ảnh mới không có chữ | Trung bình | Tự động hóa ở backend: Khi tải ảnh hoặc clip mới cho cảnh, code tự động xóa cờ `image_has_text` (C-0020-2). |
| R-4 | Subprocess `demo.py` chạy quá lâu hoặc treo làm tê liệt Studio | Trung bình | Thiết lập giới hạn thời gian chờ tối đa 1200 giây (20 phút), tự động kill và nhả lock job (C-0020-4). |

---

## 7. Ràng buộc mới

| Mã | Nội dung ràng buộc | Lý do | Phạm vi |
|----|--------------------|-------|---------|
| C-0020-1 | API `POST /videos/{folder}/clip` và `DELETE /videos/{folder}/clip` bắt buộc kiểm tra `_job_lock`, `X-Studio: 1`, chặn khi đang `stage` (409) hoặc thư mục du lịch (400), chặn file > 15 MB (413), kiểm tra 4 bytes magic MP4/MOV ở backend (400). | Bảo mật dịch vụ local, ngăn dữ liệu rác, tuân thủ C-0001-3 và C-0014-9. | `studio.py` |
| C-0020-2 | Khi tải ảnh mới (`upload_image`) hoặc clip mới (`upload_clip`) cho một cảnh, hệ thống bắt buộc tự động xóa cờ `image_has_text` của cảnh đó trong `script.json`. | Tránh việc ảnh/clip mới đã sạch chữ nhưng phụ đề vẫn bị ẩn do quên bỏ cờ cũ. | `studio.py` |
| C-0020-3 | Thao tác "Bỏ clip" (`DELETE /clip`) chỉ xóa file clip `canh_{N}.(mp4|mov)`, tuyệt đối không được xóa file ảnh tĩnh `canh_{N}.*`. | Giữ lại ảnh tĩnh làm phương án dự phòng (fallback) theo DR-0016 § 4.3. | `studio.py` |
| C-0020-4 | Subprocess chạy `demo.py` từ Studio phải có thời gian chờ tối đa không quá 1200 giây (20 phút). Khi hết giờ phải kill tiến trình và nhả khóa job `_job_lock`. | Ngăn ngừa kẹt trạng thái job vĩnh viễn khi tiến trình con gặp lỗi. | `studio.py` |
| C-0020-5 | Ngoại lệ hẹp của C-0001-2: API chỉ được gọi `video_motion.probe_clip` (đọc 1 khung hình, timeout 60 s) để kiểm clip lúc tải; không dựng, không ghi gì ngoài file tạm `_clip_tmp_*` và `canh_N.(mp4\|mov)`. Mọi việc dựng vẫn do `demo.py`. | Báo lỗi clip ngay cho người vận hành mà không phải chờ dựng. | `studio.py` |

---

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung cập nhật | Trách nhiệm |
|----------|-------------------|-------------|
| `docs/specs/architecture/capabilities/video-render.md` | Bổ sung mục Studio Giai đoạn 2: API tải/bỏ clip theo cảnh, cờ `image_has_text`, timeout subprocess và xử lý cảnh báo clip lỗi. | BA |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Hướng dẫn người vận hành cách bấm nút "Tải clip", "Bỏ clip", cách tích chọn ô "Ảnh/clip này đã có chữ sẵn" và cách xử lý khi thấy thông báo clip không dùng được. | BA |
| `TODO.md` | Đánh dấu hoàn thành Issue #50 Giai đoạn 2 (Studio clip và ô chữ sẵn). | BA |

---

## 9. File thay đổi

| File | Hành động | Mục đích |
|------|-----------|----------|
| `backend/app/api/studio.py` | Sửa | Thêm endpoints tải/bỏ clip, phục vụ clip static, xử lý cờ `image_has_text`, timeout subprocess |
| `backend/app/web/studio.html` | Sửa | Giao diện thẻ cảnh, khung xem trước clip, nút bấm, checkbox và các thông báo chỉ dẫn |
| `docs/decision-records/DR-0020-studio-clip-theo-canh-va-o-chu-san.md` | Mới | Decision Record chi tiết cho Giai đoạn 2 |
| `docs/specs/architecture/capabilities/video-render.md` | Sửa | Cập nhật spec năng lực render Studio |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Sửa | Cập nhật cẩm nang vận hành cho người dùng |

---

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định cho code

Thực hiện kiểm thử trên bản sao video (`sandbox_render.py` hoặc thư mục tạm trong `$T`), không gọi Gemini TTS thật, không upload Drive, không đụng Google Sheet.

| Mã | Loại | Điều kiện đầu vào | Kết quả mong đợi | Cách kiểm tra |
|----|------|-------------------|------------------|---------------|
| D-30 | Bình thường | Tải MP4 8 s cho cảnh 1 (`product`) đang có `image_has_text: true` | HTTP 200; lưu `canh_1.mp4`; nếu có file `.mov` cũ cùng số thì bị xoá; ảnh `canh_1.*` vẫn còn; `needs_render = True`; cờ `image_has_text` bị xoá bỏ | API + `ls` + đọc `script.json` |
| D-31 | Lỗi | Tải file PNG đổi đuôi thành `.mp4` hoặc file text có đuôi `.mp4` | HTTP 400; detail: `"Chỉ nhận clip MP4 hoặc MOV. Hãy tải lại file gốc từ Gemini."` | Gọi API với body giả mạo |
| D-32 | Lỗi | Tải tệp clip có dung lượng > 15 MB | HTTP 413; detail: `"Clip lớn hơn 15 MB. Hãy dùng clip ngắn khoảng 8 giây."` | Gọi API với body 16 MB |
| D-33 | Lỗi | Gửi request tải/bỏ clip thiếu header `X-Studio: 1` | HTTP 403 Forbidden | Gọi API không có header |
| D-34 | Lỗi | Gọi tải clip khi đang có job chạy, hoặc thư mục đang ở `stage: "script_review"` | HTTP 409 Conflict; detail yêu cầu dựng video theo bố cục trước | Giả lập job đang chạy / folder đang stage |
| D-35 | Lỗi | Gọi tải clip cho thư mục video du lịch (`travel`) | HTTP 400 Bad Request; detail: `"Video du lịch không dùng clip tự tải ở đây"` | Gọi API trên thư mục travel |
| D-36 | Bình thường | Bấm "Bỏ clip" ở cảnh 1 | Hiển thị hộp thoại `confirm("Bỏ clip cảnh này và quay lại dùng ảnh dự phòng?")`; huỷ thì giữ nguyên; đồng ý thì HTTP 200, chỉ xoá `canh_1.mp4` / `.mov`; ảnh `canh_1.*` còn nguyên; `needs_render = True`; thanh hành động hiện thông báo nhắc | API `DELETE /clip` + DOM + `ls` |
| D-37 | Lỗi / Bảo mật | GET `../x.mp4`, `canh_1.mp4.exe`, `audio_0.mp3` qua endpoint `/files/` | HTTP 404; GET `canh_1.mp4` hợp lệ trả về đúng nội dung với `Content-Type: video/mp4` | Gọi API GET static file |
| D-38 | Bình thường | Thẻ cảnh có `clip_warning`; video cũ chưa dựng motion; video có clip/ảnh AI | Giao diện hiện đúng: cảnh báo clip hỏng; nhắc video kiểu mới trước nút dựng; badge cam/vàng nhắc bật nhãn AI khi đăng | Mở giao diện trình duyệt kiểm tra DOM |
| D-39 | Lỗi | Tiến trình `demo.py` bị treo quá thời gian chờ (giả lập sleep) | Studio tự giải phóng `_job_lock`, ghi nhận lỗi timeout; job tiếp theo gửi lên được tiếp nhận bình thường | Giả lập subprocess timeout + kiểm tra API status |
| D-43 | Bình thường | Tích chọn ô "Ảnh/clip đã có chữ sẵn (tắt phụ đề cảnh này)" ở cảnh 2 | `script.json` lưu `image_has_text: true`; `needs_render = True`; khi dựng lại cảnh 2 không có phụ đề | Kiểm tra `script.json` và video render |
| D-44 | Bình thường | Cảnh đang có `image_has_text: true`, người dùng tải ảnh mới cho cảnh đó qua `upload_image` | HTTP 200; cờ `image_has_text` tự động bị xoá bỏ khỏi segment | Gọi API upload image + đọc `script.json` |
| D-45 | Bình thường | Nhấp / chạm vào video thumbnail clip cảnh trên Studio | Clip phát / tạm dừng; sau khi tải clip mới thành công, thanh hành động hiện `"Đã lưu clip cảnh N. Bấm 'Dựng lại video' để áp dụng."` | Thao tác DOM click/tap |
| D-46 | Lỗi | Tải file có đầu `....ftyp` hợp lệ nhưng phần sau là rác (không giải mã được) | HTTP 400 `"Clip này không mở được…"`; không còn `canh_N.mp4` mới, không còn `_clip_tmp_*`; clip cũ (nếu có) vẫn nguyên | API + `ls` |
| D-47 | Bình thường | Tải clip 8 s cho cảnh dài ~5 s; tải clip 2 s cho cảnh dài ~5 s | Phản hồi có `clip_note` nói "dùng … giây đầu" / "chiếu chậm … nối ảnh"; thanh hành động hiện câu đó | API + DOM |

### 10.2 Kiểm thử đầu cuối (E2E)

| Mã | Người thực hiện | Kịch bản các bước | Kết quả mong đợi |
|----|-----------------|-------------------|------------------|
| E-3 | Tester | 1. Mở video sản phẩm bản sao trên Studio.<br>2. Tại Cảnh 1, bấm "Tải clip", chọn clip MP4 8s hợp lệ -> Xem trước clip hiển thị tốt, thanh hành động hiện thông báo nhắc bấm "Dựng lại video". Nhấp vào thumbnail clip phát/tắt mượt mà.<br>3. Bấm "Dựng lại video" -> Video hoàn thành dùng clip ở Cảnh 1.<br>4. Tải một clip hỏng (video lỗi giải mã) vào Cảnh 2 -> Bấm "Dựng lại video" -> Video render xong bằng ảnh dự phòng, thẻ Cảnh 2 hiện banner báo clip không dùng được.<br>5. Bấm chọn ô "Ảnh/clip đã có chữ sẵn" ở Cảnh 3 (thấy ghi chú khuyên dùng) -> Bấm "Dựng lại video" -> Xem video thấy Cảnh 3 không bị chèn phụ đề chữ.<br>6. Bấm "Bỏ clip" ở Cảnh 1 -> Hiện hộp thoại xác nhận -> Đồng ý -> File clip bị xoá, ảnh dự phòng còn nguyên. Khung caption/checklist có badge cam/vàng nhắc bật nhãn AI. | Toàn bộ quy trình tải, xem, xử lý lỗi, bỏ clip và hiển thị thông báo đạt chuẩn 100%. |

---

## 11. Những gì KHÔNG làm

- Không cho phép cắt ghép hay chỉnh sửa timeline clip trực tiếp trên web Studio (việc cắt video theo thời lượng cảnh do `video_motion.py` trong `demo.py` tự động xử lý).
- Không tự động nhận diện chữ trong ảnh bằng OCR (việc xác định ảnh có chữ do người vận hành tự nhìn và đánh dấu checkbox).
- Không thêm tính năng tải clip cho video du lịch (video du lịch tuân thủ năng lực `travel-content` theo DR-0015).
- Không sửa đổi mã nguồn trang `app.html` (đang xét duyệt TikTok App).

---

## 12. Câu hỏi mở cho người dùng

Tất cả các câu hỏi về nghiệp vụ và kiến trúc kỹ thuật của tính năng này đã được người dùng phê duyệt từ DR-0016 (các câu hỏi Q-1, Q-2, Q-3, Q-4 ngày 2026-11-30). Không phát sinh chi phí hoặc thay đổi luồng cốt lõi.

---

## 13. Kết quả (2026-12-03)

| Hạng mục | Trạng thái | Ghi chú |
|----------|------------|---------|
| Phân tích & Phê duyệt DR | ✅ Xong | Duyệt 2026-12-01. Đổi số từ DR-0019 sang **DR-0020** (và `C-0019-*` → `C-0020-*`) ngày 2026-12-03 vì #75 đã dùng DR-0019 (ảnh từng cảnh video du lịch); người dùng đồng ý |
| Backend API (`studio.py`) | ✅ Xong | Tải/bỏ clip, kiểm clip ngầm, `image_has_text`, serving clip (cache 1 ngày vì URL có `?v=`), timeout 1200 s: kill cả nhóm tiến trình, ghi `[JOB_TIMEOUT]` trước khi kill |
| Frontend Studio (`studio.html`) | ✅ Xong | Làm lại trên giao diện mới của #74; khối clip có ở mọi cảnh không phải travel |
| Review code & Security | ✅ Xong | Reviewer: không có mục Chặn. Techlead: không có đường chèn lệnh vào ffmpeg, race tải clip/job đã khoá đúng. Các mục "Nên sửa" đã xử lý (kill nhóm tiến trình, kiểm job trước file tạm, đọc body theo luồng, banner timeout, số giây, clip ngắn) |
| Kiểm thử DoD (D-30 đến D-47, E-3) | ✅ PASS (máy) | Tester trên bản sao video, không Gemini/Drive/Sheet. `selfcheck_studio_clip`, `selfcheck_layout`, `selfcheck_motion`, `selfcheck_travel_media`, `selfcheck_delete` đều OK sau khi gộp `origin/main` |
| Người dùng tự xem | ⏳ Chờ | Phát clip thật (rê chuột/chạm), thẻ cảnh + badge AI, video dựng từ clip thật |
| Cập nhật SSoT Docs | ✅ Xong | `video-render.md`, `TODO.md`, DR này |

### 13.1 Quyết định khi triển khai (người dùng chốt 2026-12-03)

- **Trần timeout giữ 20 phút** (C-0020-4). Techlead lưu ý job `--approve` upload Drive lớn có thể vượt; nếu gặp thì xét đổi sang "kill khi log đứng yên".
- **Cờ "video cũ"** (`is_legacy_render`): dựa vào `script.json → motion_rendered` mới thêm, nên video đã dựng bằng motion trước khi có cờ vẫn hiện câu "Video sẽ có kiểu mới…" **một lần**, hết sau lần dựng kế tiếp. Chấp nhận, không đổi code. Phương án dự phòng ở § 4.1.E (`_scene_0.mp4`) không dùng được vì `video_motion.py` xoá `_scene_*` sau khi dựng.
- Việc để sau (nợ kỹ thuật): thêm `-f mov` cho ffmpeg lúc kiểm/dựng clip; `upload_image` cũng đọc cả body vào RAM; log Studio luôn ghi về `storage/studio-logs` của repo kể cả khi chạy từ thư mục tạm (tester ghi nhận).

### 13.4 Góp ý review MKTG (2026-11-30) và cách xử lý

| # | Loại | Góp ý MKTG | Cách xử lý trong DR-0020 | Mục ảnh hưởng |
|---|------|------------|--------------------------|---------------|
| 1 | Nên sửa | Thêm confirm dialog khi bấm "Bỏ clip": `confirm("Bỏ clip cảnh này và quay lại dùng ảnh dự phòng?")` tránh bấm nhầm | Tiếp nhận. Bổ sung hộp thoại xác nhận trước khi gọi API xóa clip; cập nhật vào DoD D-36 và E-3 | § 4.2-A1, § 10.1 (D-36) |
| 2 | Nên sửa | Tách nhãn checkbox đã có chữ sẵn thành: `"Ảnh/clip đã có chữ sẵn (tắt phụ đề cảnh này)"` kèm ghi chú nhỏ bên dưới: `"Khuyên dùng: Nên tạo ảnh/clip không có chữ để video hiển thị đẹp nhất."` | Tiếp nhận. Tách label thành tiêu đề rõ nghĩa và thẻ hint khuyên dùng để người vận hành hiểu rõ tác động | § 4.2-A2, § 10.1 (D-43) |
| 3 | Nên sửa | Nhắc nhở bật nhãn "Nội dung do AI tạo" hiển thị nổi bật (badge/khung màu cam/vàng) trên khung caption/checklist đăng | Tiếp nhận. Thiết kế badge màu cam/vàng cảnh báo nổi bật để creator không bị vi phạm chính sách gắn nhãn của TikTok | § 4.2-B2, § 10.1 (D-38) |
| 4 | Gợi ý | Khung xem trước clip hỗ trợ bấm/chạm trực tiếp để phát/dừng trên màn hình cảm ứng (thay vì chỉ hover chuột) | Tiếp nhận. Bổ sung sự kiện click/tap để toggle play/pause cho thẻ video thumbnail; thêm ca kiểm thử D-45 | § 4.2-A1, § 10.1 (D-45) |
| 5 | Gợi ý | Sau khi tải/bỏ clip thành công, thanh hành động phía dưới hiện thông báo nhắc: `"Đã lưu clip cảnh N. Bấm 'Dựng lại video' để áp dụng."` | Tiếp nhận. Hiển thị thông báo hướng dẫn bước tiếp theo trên action bar giúp người dùng biết cần bấm "Dựng lại video" | § 4.2-A1, § 10.1 (D-45) |

---

## 14. Tài liệu liên quan

- DR-0001: Studio UI duyệt & sửa video.
- DR-0014: Soạn bố cục kịch bản Studio (C-0014-9).
- DR-0016: Video có chuyển động, phụ đề phân cụm, hiệu ứng chuyển cảnh và clip theo cảnh (Giai đoạn 1).
- Spec: `docs/specs/architecture/capabilities/video-render.md`.
