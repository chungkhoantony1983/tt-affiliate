# DR-0025: Người dẫn ở góc video (kiểu Kallaway)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| 📋 Đề xuất (Chờ duyệt) | 2026-12-06 | BA (Issue #95) | |

Capability: `presenter-overlay` (mới), chạm `video-render`, `travel-content`, bài tập (`exercise.py`) · GitHub issue: #95 · Cấp: L

Số DR: đã fetch và quét mọi ref local/remote và mọi worktree ngày 2026-12-06; số lớn nhất là DR-0023 (có trên `main`), nên dùng DR-0024; đổi thành DR-0025 ngày 2026-12-09 vì DR-0024 đã được PR #97 (agent review kịch bản) dùng trên `main`.

## 1. Bối cảnh

- **Yêu cầu (người dùng)**: thêm "một người nói ở một góc nhỏ" giống video của Kallaway (link YouTube `2byPP_9F0-Q`). Có 4 nhân vật ảnh AI (Gemini), mỗi người vài ảnh. Người dùng muốn có skill để thêm nhân vật và bật người dẫn.

| # | Nhân vật | Loại video | Ảnh (tên file gốc) |
|---|----------|-----------|--------------------|
| P1 | Cô gái trẻ, nói tiếng Anh | du lịch (`travel.py`) | IMG_6595, IMG_6605, IMG_6596 (*) |
| P2 | Chàng trai trẻ review sản phẩm | sản phẩm (`demo.py`) | IMG_6594, IMG_6600, IMG_6606 |
| P3 | Phụ nữ trung niên, mẹo sống | chủ đề (`kind: topic`) | IMG_6593, IMG_6602, IMG_6607 |
| P4 | Đàn ông trung niên, áo khí công | bài tập (`exercise.py`) | IMG_6604, IMG_6608 (đứng toàn thân, phải cắt khung vai) |

(*) IMG_6596 trông như **một gương mặt khác** IMG_6595/6605, cần người dùng xác nhận (Q-1).

- **Kallaway: chưa xem được video.** Máy cloud bị proxy chặn youtube.com (403), máy nhà chưa kết nối. Phần mô tả phong cách dưới đây **dựa trên hiểu biết chung**, chưa kiểm với video: người nói (talking head) xen với b-roll; khi b-roll chiếm màn hình thì mặt người nói thu nhỏ vào một góc (picture-in-picture); phụ đề to giữa màn hình; cắt nhịp nhanh, nhiều lần "hook lại" (nguồn về nhịp/hook: podcast "Rhythm, Hooks, and a Billion Views", castmagic.io). Bố cục cụ thể (góc nào, tròn hay bo góc, có lúc phóng to không) là Q-2, Q-3. Nếu người dùng gửi file `.mp4`, có thể học bố cục bằng skill `/clip-mau` (PR #94, chưa merge).
- **Đã có**: 3 bộ dựng riêng. `video_motion.render` (sản phẩm + chủ đề, chữ đốt sau khi nối), `travel.render` (dựng từng cảnh rồi nối `-c:v copy`), `exercise.render` (một lệnh FFmpeg, `xfade`). Giọng: `choose_persona` → `nu_nam` / `nam_bac` (Gemini Leda/Puck hoặc edge HoaiMy/NamMinh); travel lấy `audiences/en-us.json → voices.default` (hiện `male`, `en-US-AndrewNeural`) và ghi `script.json → voice`. `post.txt` của cả 3 loại đã có dòng bật nhãn "Nội dung do AI tạo".
- **Chưa có**: khái niệm người dẫn, cấu hình nhân vật, lớp chồng ô người dẫn, cách tạo môi mấp máy theo lời.
- **Vùng an toàn**: số đo trong DR-0003 (`SAFE_TOP` 240, `SAFE_BOTTOM` 1570, `SAFE_SIDE` 60, cột nút `x ≥ 890` từ `y ≥ 1000`). DR-0003 **vẫn là Đề xuất**, hằng số chưa có trong code; DR này dùng số đo đó làm giới hạn.
- **Ràng buộc ngoài**: không đổi `app.html` (đang xét duyệt TikTok). Shopee tạm dừng. Kênh chưa có quyền affiliate (TODO.md), nên người dẫn chưa đo được bằng đơn hàng, chỉ bằng giữ chân người xem.
- **Máy cloud không gọi được** Hedra/fal/HeyGen (proxy) và không có GPU. Mọi việc lip-sync chạy thật trên máy nhà (Mac).

### 1.0 Clip mẫu 02 (người dùng gửi 2026-12-06)

Người dùng gửi một clip 43,5 s "giống Kallaway", người dẫn trong đó là AI mấp máy môi. Chỉ xem được khung hình 1 giây/lần, **không nghe được tiếng**, không biết clip dùng công cụ nào. Chi tiết: `/mnt/project-files/clip-mau/mau-02/cong-thuc.md`.

- Người dẫn **toàn màn hình** ở hook (0–2 s) và 1–2 s đầu mỗi chương ("Đầu tiên là / Tìm thông tin", "Thứ hai là / Soạn yêu cầu"), tổng khoảng 11/44 s (~25%).
- Một lần **chia đôi** (minh hoạ 55% trên, mặt người 45% dưới) nối hook sang nội dung.
- Phần còn lại là minh hoạ toàn màn hình, **không có mặt người, không có ô nhỏ ở góc**.
- Bộ đếm "Câu 0n/03", checklist tích dần, CTA bấm Theo dõi + bình luận từ khoá.

Hệ quả cho DR: kiểu mẫu 02 cần môi mấp máy, vì mặt người toàn màn hình mà đứng im thì lộ ngay là ảnh tĩnh. Ô nhỏ ở góc (GĐ1) vẫn dùng ảnh tĩnh được, vì ô nhỏ nên ít bị để ý. Vì vậy DR có **hai kiểu bố cục**: `goc` (ô nhỏ suốt video, GĐ1, $0) và `xen_ke` (kiểu mẫu 02, GĐ2, cần lip-sync). Lip-sync chỉ làm các đoạn toàn màn hình, khoảng 25% thời lượng: video 40 s ≈ 10 s ≈ $0,25–0,63 với Hedra, $1,60 với OmniHuman (giá bên thứ ba, § 1.1).

### 1.1 Cách làm người nói và chi phí

Giá lấy từ bài tổng hợp bên thứ ba (nereo.io, 10/2026; agentpedia.codes, 2/12/2026; fal.ai/learn OmniHuman 1.5). **Phải kiểm lại trang giá chính thức trước khi trả tiền.** Ước tính cho video 40 s; "hook + CTA" = khoảng 8 s người dẫn hiện to.

| Cách | Ảnh + audio → môi mấp máy? | Giá có nguồn | $/video 40 s | Ghi chú |
|------|----------------------------|--------------|--------------|---------|
| A. Ảnh tĩnh động nhẹ (FFmpeg: thở/zoom nhẹ, viền sáng khi đang có tiếng) | Không | $0 | $0 | Chạy ngay trên máy nhà và cloud; không giả vờ môi mấp máy |
| B. Hedra API (Character-3) | Có, tới 10 phút | 2,5–6,25 cent/giây theo độ phân giải (ví trả trước); gói Play từ $20/tháng | toàn bài $1,00–2,50; hook+CTA $0,20–0,50 | REST API |
| C. OmniHuman 1.5 trên fal.ai | Có | $0,16/giây; tối đa 60 s (720p) / 30 s (1080p); ảnh + audio phải có URL công khai | toàn bài $6,40; hook+CTA $1,28 | Đắt; phải đưa audio ra URL công khai |
| E. SadTalker chạy máy nhà | Có | $0 (Apache 2.0 theo README) | $0 tiền; thời gian chưa đo | Chất lượng kém hơn bản thuê; Mac không GPU NVIDIA, tốc độ chưa rõ. Wav2Lip loại (giấy phép phi thương mại); LivePortrait/LatentSync cần video đầu vào |
| F. HeyGen / D-ID gói tháng | Có (avatar) | HeyGen từ $29/tháng; D-ID từ $5,90/tháng (số bên thứ ba) | theo gói, chưa rõ hạn mức giây | Khoá vào web/gói, khó tự động |

Lượt Gemini/Groq: **0** cho mọi cách (người dẫn dùng audio đã có).

## 2. Quyết định

**Làm hai giai đoạn. GĐ1 ($0): thêm ô người dẫn là ảnh tĩnh có chuyển động nhẹ (cách A) cho cả 4 loại video (sản phẩm, chủ đề, du lịch, bài tập), cấu hình nhân vật bằng JSON trong `content/presenters/`, ảnh để ngoài repo, bật/tắt và chọn người trên Studio, mặc định tắt. GĐ2 (chỉ khi người dùng duyệt chi phí ở Q-4): lip-sync qua một "provider" cắm được (`hedra` | `fal_omnihuman` | `sadtalker_local` | `none`), chỉ cho đoạn người dẫn hiện to, có cache theo hash và trần ngân sách tháng; lỗi, hết tiền hay chậm thì luôn rơi về GĐ1. Người dẫn không bao giờ thêm lượt TTS và không bao giờ chặn dựng video.**

| # | Quyết định |
|---|-----------|
| Q-1 | Mỗi nhân vật một file `content/presenters/<id>.json` (commit). Thêm nhân vật = thêm JSON + ảnh, không sửa code. Lược đồ ở § 4.1 |
| Q-2 | Ảnh ở `PRESENTER_DIR` (mặc định `VIDEO_ROOT/_nguoi_dan/<id>/`), **không** commit. JSON ghi tên file + `sha256` + khung cắt. Ảnh thiếu hoặc lệch `sha256` → dựng không có người dẫn, log `[PRESENTER_SKIPPED] <lý do>` |
| Q-3 | Cài đặt theo video: `script.json → presenter = {"id", "image", "position", "on"}`. Video mới lấy mặc định từ `PRESENTER_AUTO` (mặc định `0` = tắt) và `applies_to` của JSON. Đổi người dẫn / bật / tắt chỉ cần dựng lại (`--render-only`), 0 TTS |
| Q-4 | Người dẫn chỉ hiện khi **giới tính khớp giọng** của video: sản phẩm/chủ đề/bài tập so `script.json → voice_persona` (`nu_nam` = nữ, `nam_bac` = nam); du lịch so `script.json → voice` với `audiences/<mã>.json → voices.edge.<gender>.voice`. Không khớp → không chồng, `[PRESENTER_SKIPPED] voice_mismatch`, Studio báo bằng lời. Không tự đổi giọng |
| Q-5 | Ô người dẫn: hình tròn (mặc định, Q-2 hỏi lại), đường kính 300 px (cho phép 220–400), viền trắng 6 px. Vị trí chọn theo danh sách `positions` trong JSON, lấy ô **đầu tiên** không chạm (a) vùng ngoài an toàn DR-0003, (b) khung bao của mọi lớp chữ trong cảnh (hook, phụ đề cụm `CAPTION_Y`, giá, CTA, dòng minh bạch, phụ đề travel `SUB_Y`..`SUB_Y+SUB_H`, chữ to travel, nhãn "AI-generated image", khung góc quay bài tập). Không ô nào hợp lệ → cảnh đó không có người dẫn, `[PRESENTER_HIDDEN] scene=N` |
| Q-6 | Chuyển động GĐ1 (cách A): thở nhẹ (phóng 1,00 ↔ 1,02, chu kỳ 4 s), viền sáng màu nhấn khi audio cảnh có tiếng (ngưỡng biên độ, cùng `decode_audio` đã có), tắt khi im. Tất định: dựng lại cho cùng khung hình |
| Q-7 | `presenter.layout` = `goc` (GĐ1) hoặc `xen_ke` (GĐ2). `goc`: ô hiện ở mọi cảnh trừ `cta` (sản phẩm: nhường chỗ CTA/giỏ hàng) và cảnh thẻ chữ du lịch (`provider: card`). `xen_ke` (theo clip mẫu 02, § 1.0): người dẫn toàn màn hình ở cảnh hook và 1–2 s đầu mỗi cảnh mở chương, một khung chia đôi (minh hoạ trên 55%, mặt dưới 45%) ở cảnh thứ hai, các đoạn còn lại không có mặt người; chỉ bật khi có clip lip-sync cho các đoạn đó, thiếu clip thì video đó tự dùng `goc`, log `[LIPSYNC_FALLBACK] layout` |
| Q-8 | Điểm cắm: một module mới `presenter.py` (Pillow + stdlib, không import `demo.py`) làm: đọc JSON, kiểm ảnh, cắt tròn, chọn vị trí (nhận danh sách khung chữ), sinh chuỗi filter FFmpeg. Mỗi bộ dựng gọi nó **trong lệnh FFmpeg đã có**: `video_motion.render` ở bước đốt chữ sau khi nối (thêm một `overlay` cuối); `travel.render` ở lệnh dựng từng cảnh (vì lệnh nối dùng `-c:v copy`); `exercise.render` sau `[vout]` trước khi mã hoá. Không thêm lần mã hoá lại |
| Q-9 | Studio: ở trang video có ô "Người dẫn": Tắt / chọn nhân vật (lọc theo loại video), chọn ảnh, chọn vị trí (Tự động / từng góc). Lưu bằng `PUT /api/studio/videos/{folder}` (thêm trường `presenter`) rồi nút "Dựng lại video". Danh sách nhân vật: `GET /api/studio/presenters` (chỉ đọc JSON, trả ảnh xem trước đã cắt nhỏ). Không có chỗ tải ảnh người lên qua Studio ở GĐ1 (thêm nhân vật dùng skill `/nguoi-dan`) |
| Q-10 | `post.txt` khi có người dẫn: thêm dòng `[ ] Video có người dẫn do AI tạo (<tên nhân vật>): BẮT BUỘC bật nhãn 'Nội dung do AI tạo'`. Không thêm chữ "AI" lên ô người dẫn trên video (Q-6 hỏi lại) |
| Q-11 | Người dẫn là **người dẫn chuyện, không phải người chứng thực**. Prompt kịch bản đã cấm bịa trải nghiệm; GĐ1 thêm kiểm sau khi viết: khi `presenter.on`, câu có "tôi đã dùng / mình đã dùng / tôi đã đi / I tried / I visited / I've been" → log `[PRESENTER_CLAIM]` và Studio hiện cờ "Người dẫn nói như đã trải nghiệm"; chặn Duyệt (Studio 409; `--approve` exit 4 như các cổng "chưa sẵn sàng" hiện có) cho tới khi sửa lời |
| Q-12 | GĐ2: `PRESENTER_LIPSYNC=none` (mặc định). Khi đặt provider: chỉ gửi audio của các đoạn người dẫn toàn màn hình của `xen_ke` (hook + đầu chương, ~25% thời lượng); kết quả lưu `PRESENTER_DIR/_cache/<sha256(ảnh+audio+provider)>.mp4`; sổ chi `storage/presenter-spend.json`; vượt `PRESENTER_BUDGET_USD` (tháng) / lỗi / quá `PRESENTER_LIPSYNC_TIMEOUT_S` → dùng GĐ1 cho cảnh đó, log `[LIPSYNC_FALLBACK] <lý do>`. Gọi provider chạy trước khi dựng, ngoài lệnh FFmpeg. GĐ2 làm ở PR riêng, sau khi người dùng chọn provider |
| Q-13 | Video thơ (`poetry.py`) và CapCut (`capcut_export.py`) **không** có người dẫn trong DR này |

### 2.1 Nhân vật → loại video → giọng hiện có

| Nhân vật (id đề xuất) | `applies_to` | Giọng hiện có | Khớp? |
|-----------------------|--------------|---------------|-------|
| P1 `co-gai-du-lich` | `travel` | edge `en-US-AvaNeural` (`voices.edge.female`) | Giới tính khớp **chỉ khi** video du lịch dùng giọng nữ; hiện mặc định `male` → Q-5 |
| P2 `chang-trai-san-pham` | `product` | `nam_bac` (Puck "28 tuổi" / NamMinh) | Khớp. Video `nu_nam` (bếp, làm đẹp, thời trang…) không có người dẫn nữ → Q-7 |
| P3 `co-trung-nien` | `topic` | `nu_nam` (Leda "25 tuổi" / HoaiMy) | Giới tính khớp, **tuổi lệch** → Q-8 |
| P4 `chu-khi-cong` | `exercise` | `nam_bac` (`choose_persona({"category": "tập luyện"})`) | Giới tính khớp, **tuổi lệch** → Q-8 |

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| P1 | GĐ1 cách A cho mọi loại video; GĐ2 lip-sync cắm provider, cache, trần ngân sách, rơi về A | ⭐ | $0 ngay, dùng được trên cả 4 bộ dựng; không phụ thuộc mạng/GPU; đo được tác dụng của "có mặt người" trước khi tiêu tiền; GĐ2 thêm vào sau mà không đổi dữ liệu |
| P2 | Lip-sync ngay toàn bài bằng Hedra (B) | Loại (lúc này) | $1–2,50/video, chưa có đơn để bù; cloud không gọi được nên không test được; một lỗi mạng sẽ chặn video nếu không có đường lùi |
| P3 | SadTalker máy nhà (E) làm mặc định | Loại (lúc này) | $0 tiền nhưng chưa đo tốc độ trên Mac, chất lượng kém; cài mô hình nặng vào `.venv`. Giữ làm một provider GĐ2 |
| P4 | HeyGen/D-ID (F) hoặc OmniHuman (C) | Loại | F khoá vào web/gói tháng, khó tự động; C $6,40/video và phải đưa audio lên URL công khai |

## 4. Thay đổi cấu trúc

| Dữ liệu / file | Trước | Sau | Lý do |
|----------------|-------|-----|-------|
| `content/presenters/<id>.json` | — | cấu hình nhân vật (commit) | Q-1 |
| `PRESENTER_DIR` (ngoài repo) | — | `<id>/<ảnh>`, `_cache/` (GĐ2) | Q-2, C-0025-4 |
| `script.json` | — | `presenter` `{id, image, position, on}`; `presenter_claims` (Q-11) | Q-3 |
| `post.txt` | dòng nhãn AI chung | thêm dòng người dẫn AI | Q-10 |
| `.env` | — | `PRESENTER_DIR`, `PRESENTER_AUTO=0`; GĐ2: `PRESENTER_LIPSYNC`, `PRESENTER_BUDGET_USD`, `PRESENTER_LIPSYNC_TIMEOUT_S`, khoá API của provider | Q-3, Q-12 |
| File tạm trong thư mục video | — | `_presenter_*.png` (bắt đầu `_` nên Drive bỏ qua) | Q-8 |

### 4.1 Lược đồ JSON nhân vật

```json
{
  "id": "chang-trai-san-pham",
  "name": "Người dẫn sản phẩm",
  "role": "Dẫn chuyện, không chứng thực sản phẩm",
  "gender": "male",
  "age_group": "young",
  "applies_to": ["product"],
  "images": [{"file": "IMG_6594.png", "sha256": "<64 hex>", "crop": [x0, y0, x1, y1]}],
  "default_image": 0,
  "shape": "circle",
  "size": 300,
  "positions": ["top_right", "mid_left", "top_left"]
}
```

`crop` là hình vuông quanh đầu–vai (pixel ảnh gốc). `positions` gồm `top_left`, `top_right`, `mid_left`, `mid_right` (`mid_right` chỉ hợp lệ khi cả ô nằm trên `y < 1000`, vì cột nút). Không có trường giọng: giọng lấy từ video (Q-4).

### 4.2 Luồng

```
dựng video (3 bộ dựng) → presenter.plan(script, kind, text_boxes_mỗi_cảnh)
   ├─ tắt / thiếu ảnh / lệch hash / lệch giọng → [PRESENTER_SKIPPED], dựng như cũ
   └─ ô người dẫn + filter (thở, viền sáng theo tiếng) → chèn vào lệnh FFmpeg đã có
GĐ2: trước khi dựng → provider(ảnh, audio hook) → cache → clip thay ảnh tĩnh ở cảnh đó; lỗi → GĐ1
```

## 5. Kế hoạch công việc

Nhóm Dev A làm trước (module chung); B, C, D làm song song sau A, không sửa chung file.

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | DR, spec L3, bản nháp skill, TODO.md | BA | issue #95, `/tmp/nd/research.md` | DR-0025, `presenter-overlay.md`, `agent/commands/nguoi-dan.md` | `docs/`, `agent/commands/` |
| 2 | Người dùng trả lời Q-1..Q-8; chép ảnh vào `PRESENTER_DIR` trên máy nhà | Người dùng | § 12 | trả lời | — |
| 3 | Nhóm A: `presenter.py` (đọc/kiểm JSON, hash, cắt tròn, chọn vị trí, filter), 4 JSON mẫu, `scripts/selfcheck_presenter.py` (không cần ảnh thật: tạo ảnh giả) | Dev | § 2, § 4 | code + self-check | `presenter.py`, `content/presenters/`, `scripts/` |
| 4 | Nhóm B: cắm vào `video_motion.render` + `demo.py` (khung chữ mỗi cảnh, `post.txt`, Q-11 kiểm lời, `script.json → presenter`) | Dev | #3 | code | `video_motion.py`, `demo.py` |
| 5 | Nhóm C: cắm vào `travel.render` (từng cảnh) và `exercise.render`; `post.txt` của 2 loại | Dev | #3 | code | `travel.py`, `exercise.py` |
| 6 | Nhóm D: Studio `GET /presenters`, `PUT` nhận `presenter`, ô "Người dẫn" | Dev | #3 | code | `backend/app/api/studio.py`, `backend/app/web/studio.html` |
| 7 | Soát diff theo bảng D, C-0025-*, C-0001-1/2/3, C-0016-1 | Reviewer | diff | báo cáo | — |
| 8 | Soát: đường dẫn ảnh (không cho thoát `PRESENTER_DIR`), RAM/thời gian FFmpeg khi thêm overlay, travel không mất `-c:v copy` | Tech Lead | diff | báo cáo | — |
| 9 | Test bảng D + E trên bản sao (`sandbox-render`), edge-tts, ảnh giả hoặc ảnh thật trên máy nhà | Tester | § 7 | báo cáo | thư mục tạm |
| 10 | Xem khung hình 4 loại video: ô không che sản phẩm/chữ, mặt nhìn rõ ở 300 px, cảm giác "người thật" | MKTG | video bản sao | `marketing-review.md` | — |
| 11 | Kết quả, SSoT § 8, chốt skill `/nguoi-dan` | BA | báo cáo | DR, docs | — |
| 12 | GĐ2 (PR riêng, sau Q-4): provider, cache, sổ chi, trần ngân sách | Dev + Tech Lead | Q-4 | code | `presenter_lipsync.py` |

## 6. Rủi ro và giả định

| ID | Nội dung | Ảnh hưởng | Xử lý |
|----|----------|-----------|-------|
| R-1 | Ảnh tĩnh không mấp máy môi trông "giả" hơn không có người | Giảm giữ chân | MKTG xem E-1..E-4; mặc định tắt; đo bằng TODO.md § 4 (có/không người dẫn) |
| R-2 | Ô 300 px che mất ảnh sản phẩm | Người xem không thấy hàng | Ẩn ở cảnh CTA; chọn vị trí tránh chữ; MKTG kiểm; người vận hành chọn vị trí khác hoặc tắt |
| R-3 | TikTok coi mặt người AI trông thật là AIGC phải dán nhãn | Bị gỡ/giảm phân phối nếu quên | Q-10 dòng checklist; nhãn đã có trong `post.txt` |
| R-4 | Giọng lệch tuổi (P3, P4) | Thiếu tin cậy | Q-8 |
| R-5 | Hai ảnh của "cùng một nhân vật" khác mặt (IMG_6596) | Mất nhất quán, người xem nhận ra | C-0025-3, Q-1; JSON chỉ nhận ảnh người dùng xác nhận |
| R-6 | Giá lip-sync từ bài tổng hợp, có thể đã đổi | Ngân sách sai | Kiểm trang chính thức trước GĐ2 |
| R-7 | Thêm overlay làm lệnh FFmpeg chậm/tốn RAM hơn | Dựng lâu | Chỉ một ảnh nhỏ 300 px; Tech Lead đo (#8) |
| A-1 | Ảnh Gemini có SynthID; cắt khung tròn làm mất dấu sao hiển thị nhưng vẫn phải dán nhãn AI | — | Q-10 |
| A-2 | Số đo vùng an toàn của DR-0003 (1 iPhone) còn đúng | — | Như DR-0003 R-1 |

## 7. Ràng buộc mới

| ID | Ràng buộc | Lý do | Phạm vi | Điều kiện gỡ |
|----|-----------|-------|---------|--------------|
| C-0025-1 | Người dẫn AI không nói trải nghiệm cá nhân ("tôi đã dùng / đã đi", "I tried / I visited"). Có người dẫn thì câu như vậy bị gắn cờ và chặn Duyệt | Người dẫn AI chứng thực = bịa, trái luật quảng cáo và TikTok | `demo.py`, `travel.py`, `exercise.py`, Studio | Không gỡ |
| C-0025-2 | Người dẫn không tạo thêm lượt TTS nào (Gemini hay edge). Dùng nguyên `audio_N.mp3` của video; giọng lệch thì không hiện, không tự đọc lại | Quota Gemini 10/ngày; C-0001-1 | mọi bộ dựng | — |
| C-0025-3 | Một nhân vật một gương mặt. Mọi ảnh trong `images` của một JSON phải được người dùng xác nhận cùng một người; nhân vật mới = JSON mới | Người xem nhận ra mặt đổi, mất tin cậy | `content/presenters/` | — |
| C-0025-4 | Không commit ảnh người (ảnh gốc, ảnh cắt, clip lip-sync) vào repo. Chỉ commit JSON | Repo công khai; ảnh người nhạy cảm | repo | — |
| C-0025-5 | Người dẫn (GĐ1 lẫn lip-sync) không bao giờ làm dựng video thất bại. Mọi lỗi của người dẫn → dựng không có người dẫn (hoặc GĐ1) + một dòng log có tiền tố `[PRESENTER_` / `[LIPSYNC_` | Video là việc chính, người dẫn là phụ | `presenter.py`, 3 bộ dựng | — |
| C-0025-6 | Ô người dẫn nằm trong vùng an toàn DR-0003 và không giao khung bao của bất kỳ lớp chữ nào trong cảnh | Không che chữ, không bị nút TikTok che | `presenter.py` | DR mới đổi bố cục (vd phóng to lúc hook, Q-3) |
| C-0025-7 | Lip-sync trả tiền chỉ chạy khi `PRESENTER_LIPSYNC` ≠ `none` và còn ngân sách tháng; không bao giờ tự bật | Chi phí do người dùng quyết | GĐ2 | — |

supersedes: không có. Giữ nguyên C-0001-1/2/3, C-0003-* (nếu DR-0003 được duyệt), C-0016-1, C-0015-6.

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/presenter-overlay.md` (mới) | Spec L3 | ✅ (nháp) |
| `docs/specs/architecture/capabilities/video-render.md` | 1 mục trỏ sang `presenter-overlay.md` | |
| `docs/specs/architecture/capabilities/travel-content.md` | Người dẫn, giọng nữ khi có P1 | |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Bật/tắt người dẫn trên Studio, dòng nhãn AI | |
| `agent/commands/nguoi-dan.md` | Bỏ chữ "BẢN NHÁP" khi code xong, kiểm tên lệnh/cờ | (nháp) |
| `.claude/CLAUDE.md` | 1 mục "Người dẫn" + lệnh `/nguoi-dan` | |
| `.env.example` | `PRESENTER_DIR`, `PRESENTER_AUTO`; GĐ2: các biến lip-sync | |
| `TODO.md` | Quyết định đang mở | ✅ |

## 9. File thay đổi

Mới: `presenter.py`, `content/presenters/*.json` (4), `scripts/selfcheck_presenter.py`. Sửa: `video_motion.py`, `demo.py`, `travel.py`, `exercise.py`, `backend/app/api/studio.py`, `backend/app/web/studio.html`. Không đổi: `app.html`, `layout_rules.py`, `poetry.py`, `capcut_export.py`, hồ sơ `content/travel/*`.

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định cho code

| D | Loại | Điều kiện đầu vào | Mong đợi | Cách kiểm |
|---|------|-------------------|----------|-----------|
| D-1 | Bình thường | Video sản phẩm `nam_bac`, `presenter={id: chang-trai-san-pham, on: true}`, ảnh khớp hash | `video.mp4` có ô tròn 300 px ở vị trí đầu tiên hợp lệ ở mọi cảnh trừ `cta`; số audio/thời lượng như khi tắt | `review_frames.py` + so `ffprobe` duration trước/sau |
| D-2 | Bình thường | Như D-1 cho chủ đề (P3, `nu_nam`), du lịch (P1, giọng `en-US-AvaNeural`), bài tập (P4, `nam_bac`) | Có ô người dẫn; travel vẫn nối bằng `-c:v copy` | khung hình; `grep "c:v copy"` trong log lệnh |
| D-3 | Lỗi | Ảnh không có trong `PRESENTER_DIR` | Dựng thành công, không ô, log `[PRESENTER_SKIPPED] missing_image`, exit 0 | `grep PRESENTER_SKIPPED` log |
| D-4 | Lỗi | Ảnh bị thay (sha256 lệch JSON) | Như D-3 với `hash_mismatch` | Sửa 1 byte ảnh trên bản sao |
| D-5 | Lỗi | JSON hỏng / `id` không tồn tại / `image` vượt số ảnh | Như D-3 với lý do tương ứng; Studio `PUT` trả 400 tiếng Việt khi `id` lạ | self-check + TestClient |
| D-6 | Lỗi | P2 (nam) trên video `nu_nam` | Không ô, `[PRESENTER_SKIPPED] voice_mismatch`; 0 file audio đổi | so `sha256` mọi `audio_*.mp3` trước/sau |
| D-7 | Biên | Phụ đề 2 dòng + hook 2 dòng chiếm vị trí `top_right` | Chọn vị trí kế tiếp trong `positions`; ô không giao khung chữ nào | self-check: in khung ô + khung chữ, kiểm giao = rỗng |
| D-8 | Biên | Mọi vị trí đều giao chữ ở cảnh 3 | Cảnh 3 không có ô, `[PRESENTER_HIDDEN] scene=3`, cảnh khác vẫn có | log + khung hình cảnh 3 |
| D-9 | Biên | `mid_right` với ô kéo xuống `y ≥ 1000` | Bị loại (cột nút) | self-check |
| D-10 | Bình thường | Cảnh có tiếng / im lặng | Viền sáng bật trong khoảng có tiếng, tắt khi im; dựng 2 lần cho cùng mã băm khung | so hash 2 lần dựng; khung hình |
| D-11 | Hồi quy | `presenter` không có hoặc `on: false` | `video.mp4` giống hệt trước DR (cùng lệnh FFmpeg) | so chuỗi filter / hash video với nhánh `main` trên bản sao |
| D-12 | Hồi quy | `selfcheck_motion.py`, `selfcheck_layout.py`, `selfcheck_travel_media.py` | Vẫn OK | chạy lại |
| D-13 | Bình thường | `--approve` có người dẫn | `post.txt` có dòng "Video có người dẫn do AI tạo" | `grep` |
| D-14 | Lỗi | Có người dẫn, lời cảnh 2 "Mình đã dùng thử 1 tuần" / travel "I visited Hoi An" | `[PRESENTER_CLAIM]`; Studio cờ; Duyệt 409 / `--approve` exit 4 | TestClient + CLI trên bản sao |
| D-15 | Biên | Như D-14 nhưng người dẫn tắt | Không cờ, Duyệt như cũ | như trên |
| D-16 | Bình thường | Studio đổi người dẫn rồi "Dựng lại video" | Chỉ chạy `--render-only`; 0 lượt TTS; `script.json → presenter` mới | log job + sổ Gemini không đổi |
| D-17 | Lỗi | `PUT` thiếu `X-Studio`; `image` có `../` | 403; 400, không đọc file ngoài `PRESENTER_DIR` | TestClient |
| D-18 | Biên | `PRESENTER_AUTO=1`, video mới loại `product`, giọng `nam_bac` | `script.json → presenter` = P2, `on: true` | Groq giả, đọc JSON |
| D-19 | Hồi quy | Video thơ, xuất CapCut | Không đổi | chạy `poetry.py --still 1`, `--capcut` trên bản sao |
| D-20 (GĐ2) | Lỗi | Provider lỗi / quá thời gian / vượt `PRESENTER_BUDGET_USD` | Cảnh dùng GĐ1, `[LIPSYNC_FALLBACK] <lý do>`, sổ chi không cộng | provider giả |
| D-21 (GĐ2) | Bình thường | Dựng lại cùng ảnh + audio | Lấy từ cache, 0 lần gọi provider, sổ chi không cộng | provider giả đếm lượt |

### 10.2 E2E (Tester, bản sao, edge-tts, không Gemini/Drive/Sheet/TikTok thật)

| E | Kịch bản | Mong đợi |
|---|----------|----------|
| E-1 | Studio → video sản phẩm `nam_bac` → Người dẫn: P2 → Dựng lại | Ô ở góc, không che giá/hook/phụ đề; cảnh CTA không có ô |
| E-2 | Video chủ đề → P3 | Như E-1 |
| E-3 | Video du lịch giọng nữ → P1 | Ô không che phụ đề EN/VI, nguồn, nhãn "AI-generated image" |
| E-4 | Video bài tập → P4 | Ô không che khung góc quay và chữ động tác |
| E-5 | Chọn P1 cho video du lịch giọng nam | Studio báo lệch giọng, video dựng không có ô |

### 10.3 Cổng chất lượng

`scripts/selfcheck_presenter.py` OK cùng các self-check cũ. Reviewer, Tech Lead không còn mục chặn. MKTG không có mức "Chặn" ở E-1..E-4.

## 11. Những gì KHÔNG làm

- Không lip-sync trong GĐ1; không gọi API trả tiền nào khi chưa có trả lời Q-4.
- Không thêm giọng/persona TTS mới, không đọc lại giọng vì người dẫn (C-0025-2). Giọng trung niên (Q-8) là DR khác nếu cần.
- GĐ1 không phóng to người dẫn toàn màn hình, không đổi bố cục chữ hiện có. Bố cục `xen_ke` (kiểu clip mẫu 02) thuộc GĐ2.
- Không tải ảnh người lên qua Studio; không commit ảnh; không cho người dẫn ở video thơ, CapCut, `app.html`.
- Không tạo ảnh nhân vật mới bằng API (người dùng tạo trong Gemini app, $0).

## 12. Câu hỏi mở cho người dùng

| Q | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | IMG_6596 (áo khoác đen, Hội An) có phải cùng cô gái với IMG_6595/6605 không? | Nếu không chắc: bỏ khỏi P1 (C-0025-3) | |
| Q-2 | Ô hình gì, góc nào ưu tiên: tròn hay vuông bo góc; trên-phải hay giữa-trái? | Tròn 300 px, ưu tiên trên-phải rồi giữa-trái | |
| Q-3 | Clip mẫu 02 cho người dẫn toàn màn hình ở hook và đầu chương, không có ô góc. Anh muốn đích đến là kiểu đó (`xen_ke`, cần lip-sync trả tiền) hay ô nhỏ suốt video (`goc`, $0)? | Làm `goc` trước ($0, đo giữ chân người xem), rồi `xen_ke` ở GĐ2 khi duyệt chi phí | |
| Q-4 | Có chịu trả tiền lip-sync không? Trần bao nhiêu $/tháng? Provider nào? | Nếu trả: Hedra, chỉ các đoạn toàn màn hình của `xen_ke` (~10 s/video ≈ $0,25–0,63), trần $10/tháng ≈ 16–40 video theo giá bên thứ ba. Thử trước 1 video ở gói rẻ nhất để so với clip mẫu 02 | |
| Q-5 | Video du lịch có P1 thì đổi giọng sang nữ (`en-US-AvaNeural`) không? Đổi mặc định cho mọi video du lịch hay chỉ video có người dẫn? | Chỉ video có người dẫn (thêm lựa chọn giọng theo video ở PR làm P1) | |
| Q-6 | Có cần chữ nhỏ "AI" trên ô người dẫn ngoài nhãn TikTok không? | Không, chỉ bật nhãn TikTok (checklist) | |
| Q-7 | Video sản phẩm giọng nữ (`nu_nam`: bếp, làm đẹp, thời trang) dùng người dẫn nào? | Tạm không có người dẫn; nếu muốn, tạo thêm một cô gái trẻ Việt (JSON mới) | |
| Q-8 | Người dẫn trung niên (P3, P4) nhưng giọng hiện là trẻ (Leda 25 / Puck 28; edge HoaiMy/NamMinh). Chấp nhận tạm, hay cần giọng trung niên (Gemini có Kore "khoảng 50 tuổi", Charon "khoảng 55 tuổi" đang dùng cho nhân vật story)? | Chấp nhận tạm ở GĐ1; giọng trung niên là DR riêng vì ảnh hưởng quota Gemini | |
| Q-9 | `PRESENTER_AUTO` mặc định tắt (bật tay từng video) có được không? | Có, tới khi MKTG + số liệu cho thấy có lợi | |

## 13. Kết quả

(Điền sau khi Dev, Reviewer, Tech Lead, Tester, MKTG xong.)

## 14. Liên quan

DR-0003 (vùng an toàn), DR-0016 (`video_motion`, C-0016-1), DR-0001 (C-0001-1/2/3), DR-0012 (giọng persona), DR-0015 (nhãn ảnh AI travel), DR-0022 (concept). Code: `demo.py` (`choose_persona`, `VOICES`, `GEMINI_NARRATORS`, `_motion_scene`, `CAPTION_Y`, `render_video`, `publish_to_tiktok`), `video_motion.py` (`render`), `travel.py` (`_voice`, `render`, `_base_overlay`, `SUB_Y`, `write_post_kit`), `exercise.py` (`render`, `_overlay`, `VIDEO_BOX`, `write_post_kit`), `backend/app/api/studio.py` (`_save_video`, `render`). Nghiên cứu: issue #95.
