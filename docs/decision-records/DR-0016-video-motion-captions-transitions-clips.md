# DR-0016: Video có chuyển động: chữ lớp riêng, chuyển cảnh, nhiều cú máy, tiếng động, clip theo cảnh

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| ✅ Đã duyệt (bản 2, đã nhận góp ý Tech Lead + MKTG 2026-11-29) · GĐ 1 xong 2026-11-30 (§ 13) | 2026-11-29 | Claude (BA) | Người dùng, 2026-11-30 ("duyệt #50"): Q-1 = có, Q-2 = có (bật sẵn), Q-3 = đồng ý, Q-4 = đồng ý |

Capability: `video-render` (chính), `travel-content` (GĐ 3) · GitHub issue: #50 · Nhánh: `feat/issue-50-video-motion` (worktree `.worktrees/issue-50`, từ `origin/main` f696439) · Cấp: L

Vai trò: **BA** = `ba` · **Dev** = `dev` · **Reviewer** = `reviewer` · **Tech Lead** = `techlead` (FFmpeg/subprocess, RAM, thời gian dựng, API tải file) · **Tester** = `tester` · **MKTG** = `marketing` (khung hình, hook, chữ, chỗ nhắc cho người vận hành).

> **Số DR**: quét 2026-11-29 sau `git fetch` (thành công): mọi ref local/remote, thư mục DR của repo gốc và worktree `issue-47`, `issue-50`, `issue-51`. Số lớn nhất là DR-0015 (nháp chưa commit ở `.worktrees/issue-47`), nên DR này là **0016**. `issue-51` không có DR mới. Không thấy trùng số.
>
> **supersedes**: không có. DR-0003 (vùng an toàn chữ) vẫn ở trạng thái đề xuất, code chưa có `SAFE_*`; DR này giữ nguyên toạ độ y của chữ đang dùng trong `demo.py`, chỉ thu hộp ảnh sản phẩm và bề rộng phụ đề (§ 4.1).

---

## 1. Bối cảnh

### 1.1 Vấn đề gốc

Người vận hành nói: "Các video hiện tại ngoài bát đoạn cẩm thì hầu như là ảnh tĩnh, không có hiệu ứng video nên không hiệu quả mấy." Họ đã chọn **bước 1** (nâng bộ dựng FFmpeg, $0) và **bước 2** (mỗi cảnh nhận clip thay ảnh, tải lên từ Studio), áp cho video sản phẩm, video chủ đề và video du lịch.

Bằng chứng (`demo.py` trên `main` f696439, video xà bông `storage/videos/20261128_082422_*` ở repo gốc):

| # | Hiện trạng | Nguồn |
|---|------------|-------|
| 1 | Mỗi cảnh là **một PNG đã vẽ sẵn cả ảnh lẫn chữ**, rồi cả PNG được `zoompan` 6%. Chữ phóng theo ảnh | `render_video` dòng 1587–1599 |
| 2 | Các cảnh nối bằng `concat`, **cắt cứng**; một kiểu chuyển động duy nhất | dòng 1595, 1610 |
| 3 | Một cảnh đứng nguyên một khung suốt lời đọc: cảnh 4 video xà bông dài 9,0 s | `script.json` |
| 4 | Không nhạc, không tiếng động | dòng 1602–1611 |
| 5 | Phụ đề cảnh `story` hiện **cả câu một lúc**; cảnh `product` chỉ có nhãn ngắn | `_scene_story`, `_scene_product` |
| 6 | **Tiếng ngắn dần so với hình** (lỗi có sẵn): thời lượng cảnh lấy từ `mutagen`, dài hơn khi giải mã thật 0,05–0,07 s mỗi file, cộng `apad=pad_dur`. Video xà bông: hình 35,00 s, tiếng 34,56 s | Tech Lead đo; dòng 1584/1593/1609 |
| 7 | Ảnh `canh_3/4/7` có chữ in sẵn, **khác lời đọc** (cảnh 4 đọc "Con đừng lo…", ảnh ghi "Con yên tâm… do cô Mai cùng phòng mẹ mách cho…"). `anh_sp_6..9.png` trùng hệt `canh_2/3/4/7.png` (cùng sha1), nên cảnh 5 (`product`, `image_slot` 7) dùng ảnh người AI có chữ làm "ảnh sản phẩm". Cảnh 4: AI vẽ hộp xà phòng không giống thật; cảnh 2, 3, 7: da mụn rồi "mịn" do AI dựng | MKTG |
| 8 | `canh_N` chỉ nhận ảnh, chỉ cho cảnh `story` | `_scene_image_file`; `studio.py` dòng 691 |
| 9 | Luật đổi tên theo bố cục chỉ biết đuôi ảnh, và khoá `removed[f"i{N}"]` không có đuôi: cảnh xoá có cả `canh_4.png` và `canh_4.jpg` thì một file ở lại, gắn nhầm vào cảnh khác (vi phạm C-0014-1, **đã xảy ra**) | `demo.py` dòng 2236, 2348, 2394, 2402–2404 |
| 10 | FFmpeg ghi thẳng đè `video.mp4`, không có thời gian chờ tối đa; Studio cũng không có (`studio.py` 346/366) nên FFmpeg treo thì giữ khoá job mãi | dòng 1620–1622 |

### 1.2 Cái đã có, dùng lại

- `exercise.py render`: lớp chữ PNG trong suốt (`_overlay`), `xfade` mà tổng thời lượng không đổi, tiếng `apad=whole_dur` (dòng 637), làm chậm clip ngắn (`MAX_SLOWDOWN` 1,6), che dấu Gemini 720×1280 (`GEMINI_MARK`).
- `travel.py _render_scene`: dựng từng cảnh, clip phủ kín khung, ảnh tĩnh `zoompan` từ một khung đầu vào, phụ đề chia cụm bật/tắt theo thời gian.
- Pillow + Arial đã vẽ đúng tiếng Việt; không cần libass.

### 1.3 FFmpeg trên máy (đã kiểm 2026-11-29)

`_ffmpeg_bin()` ưu tiên `ffmpeg` trong PATH. Máy này: **Homebrew 9.0.2** (PATH) và **imageio-ffmpeg 7.1**. Cả hai có `xfade` (`fade`, `slideleft`, `smoothleft`, `zoomin`…), `zoompan`, `overlay`, `tpad`, `delogo`, `afade`, `amix` (`normalize`), `aevalsrc`, `anoisesrc`, `bandpass`.

### 1.4 Ràng buộc ngoài

- $0 mỗi video; không Remotion/Node; không API tạo video trả phí; không tự quay; không đụng `app.html`/scope TikTok.
- Nhánh đang mở chạm cùng file:
  - #47 (DR-0015, chưa commit): `travel.py`, `studio.py`, `studio_travel.py`, `studio.html`, `content/travel/*`.
  - #51 (`feat/issue-51-video-root`, đã lên GitHub): `video_paths.py` mới, chuyển thư mục video sang `~/Documents/tiktok_video/<kind>`; sửa `demo.py`, `studio.py`, `studio.html`, `sandbox_render.py`, `audio_seams.py`, `review_frames.py`, `transcript_check.py`.
- Thư mục video cũ phải dựng lại được; video một giọng vẫn một giọng (C-0001-1).
- Tiếng động: chỉ tự tổng hợp bằng FFmpeg, hoặc file có giấy phép ghi rõ nguồn. Repo hiện không có file âm thanh nào kèm giấy phép.

### 1.5 Chi phí (P02)

| Việc | Tốn gì | Nguồn |
|------|--------|-------|
| Dựng hiệu ứng, chuyển cảnh, tiếng động | $0, FFmpeg trên máy | code |
| Dựng lại video cũ (`--render-only`, không sửa lời) | 0 Groq, 0 Gemini, 0 edge-tts | `demo.py` |
| Kiểm thử | 0 Gemini; dùng lại audio sẵn có. `transcript_check.py` nếu chạy: 1 lượt Groq Whisper/cảnh (free) | `.claude/CLAUDE.md` |
| Clip AI tạo tay trong Gemini app | Không phát sinh tiền mới trong code. Hạn mức tạo clip của gói Gemini app: **chưa rõ** | `prompts.txt` ghi "gói AI Plus" |
| Thời gian/RAM dựng | Bộ cũ 13,7 s / 1,71 GB. Thử từng cảnh `veryfast crf16`: 7,7 s / 0,6 GB mỗi lượt cảnh; lượt nối 16 s / 1,37 GB | Tech Lead đo 2026-11-29 (Mac 12 nhân, 18 GB, ảnh nhiễu tự tạo) |

---

## 2. Quyết định

**Giữ FFmpeg + Pillow, đổi `render_video` sang dựng theo lớp: từng cảnh dựng ra một đoạn hình không chữ (ảnh hoặc clip chuyển động), nối các đoạn bằng `xfade`, rồi phủ chữ đứng yên lên **sau khi nối**, bật/tắt đúng mốc giọng. Thời lượng mỗi cảnh làm tròn theo khung và dùng chung cho hình lẫn tiếng, sửa luôn lỗi tiếng ngắn dần. Ảnh tĩnh đổi cú máy tối đa mỗi 3,5 s (cảnh mở đầu đổi sớm ở ~1,5 s); ảnh sản phẩm luôn nằm trọn trong hộp của nó. Tiếng "vút" ngắn, chỉ khi đổi nhóm cảnh, dứt trước khi câu sau cất lên. Mỗi cảnh nhận clip `canh_{i+1}.mp4` / `.mov`; clip hỏng thì cảnh dùng ảnh và Studio báo rõ. AI không được dựng hình sản phẩm, tình trạng da/cơ thể trước-sau hay kết quả dùng. Chia 3 giai đoạn: GĐ 1 bộ dựng + clip theo tên file (sau khi #51 merge hoặc rebase lên #51); GĐ 2 Studio (sau #47 và #51); GĐ 3 du lịch (sau #47). `VIDEO_MOTION=0` quay về bộ dựng cũ.**

---

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | Nâng bộ dựng FFmpeg hiện có theo lớp, dùng lại mẫu `exercise.py`/`travel.py` | ⭐ | $0, không thêm phụ thuộc, đã chạy ổn ở video bài tập. Một chỗ dựng cho sản phẩm, chủ đề, du lịch |
| B | Remotion / Node | ✗ | Người dùng loại; thêm stack |
| C | Chỉ xuất CapCut (DR-0013), người vận hành tự thêm hiệu ứng | ✗ | Người vận hành không rành dựng hình. CapCut vẫn giữ làm đường phụ, không đổi |
| D | API tạo video AI (Veo/Kling) mỗi cảnh | ✗ | Tốn tiền (Kling ~$10–50/tháng theo `.claude/CLAUDE.md`); Veo qua API cần billing (giá: chưa rõ) |

Bị loại trong A: phụ đề bằng libass (thêm một cách vẽ chữ); tự phát hiện chữ trong ảnh bằng OCR (thêm thư viện, sai số; thay bằng nhắc + ô đánh dấu); nhạc nền tổng hợp (nghe kém); phủ chữ trong từng đoạn cảnh rồi `xfade` cả khung (MKTG: hai phụ đề chồng nhau 0,3 s, `slide` kéo chữ chạy).

---

## 4. Thay đổi cấu trúc

### 4.1 Luật dựng mới (GĐ 1, video sản phẩm + chủ đề)

**Thời gian (sửa lỗi #6 ở § 1.1)**

- `dur_i = round((d_i + GAP [+ END_HOLD nếu cảnh cuối]) × 25) / 25`, với `d_i` = thời lượng `audio_i.mp3` **khi giải mã** (không dùng `mutagen`). `dur_i` dùng chung cho đoạn hình, offset `xfade`, mốc chữ và tiếng.
- Tiếng mỗi cảnh: `apad=whole_dur=dur_i` rồi cắt đúng `dur_i` (như `exercise.py:637`), nên tiếng = hình = Σ`dur_i`.
- Không cắt khoảng lặng đầu/cuối câu (để DR sau).

**Ba lượt dựng**

1. **Từng cảnh** → `_scene_{i}.mp4`, không chữ, không tiếng: 1080×1920, `fps=25`, `settb=AVTB`, `yuv420p`, `setsar=1` (thiếu thì `xfade` lỗi timebase). Mã hoá `veryfast crf16`, số luồng mặc định (Tech Lead đo, § 1.5). Cảnh `i < n−1` dài thêm `XFADE` ở cuối, như `exercise.py`.
2. **Nối** bằng `xfade` (0,3 s; cảnh ngắn: `min(0,3, dur/2)`); offset = Σ`dur` các cảnh trước. Kiểu: ~~hai cảnh `story` liền nhau → `slideleft`~~ **mọi chỗ nối dùng `fade` (hoà tan)** (lệch khi làm, xem § 13.2). Chỉ dùng kiểu có ở cả 2 bản FFmpeg.
3. **Phủ chữ + trộn tiếng** trên dòng thời gian chung: mỗi PNG chữ là một khung đầu vào, `overlay … enable='between(t,…)'`; chữ của cảnh `i` bật đúng tại Σ`dur` trước nó, tắt dứt khoát khi sang cảnh sau. Hook hiện đủ từ khung 0, không mờ vào.

Ghi ra `_video.tmp.mp4`, `os.replace` thành `video.mp4` chỉ khi exit 0. Mỗi lần gọi FFmpeg có thời gian chờ tối đa (600 s mỗi cảnh, 900 s lượt nối/phủ). `try/finally` dọn `_scene_*`, `_video.tmp.mp4`, PNG tạm (kể cả bản sót từ lần trước).

**Hình**

| Mục | Trước | Sau |
|-----|-------|-----|
| Nền | PNG ảnh + chữ | Ảnh mờ phủ kín khung, chuyển động tự do |
| Ảnh sản phẩm / chứng nhận (cảnh `product`, `topic`, `outro`, `cta`) | Dán rộng hết khung (`y 330–1430`), phóng cùng nền | **Nằm trọn trong hộp của nó ở mọi khung**: chỉ phóng nhẹ trong hộp (hộp thu nhỏ trước, ở độ phóng lớn nhất vẫn vừa), không lia ra ngoài. Cảnh có phụ đề: đáy hộp ≤ y 1240. **Cảnh đầu**: hộp bắt đầu ngay dưới đáy chữ hook (+10 px), nên ảnh to nhất có thể (§ 13.2) |
| Ảnh `story` (phủ kín khung) | Phóng 6% | Phóng/lia, tối đa 1,15 |
| Cú máy | 1 kiểu/cảnh | `SHOT_MAX = 3.5` s. Số cú tính trên `dur` (không cộng `XFADE`): `ceil(dur / 3.5)`, chia đều (~~mỗi cú ≥ 2 s~~: khi làm, cú có thể < 2 s, vd cảnh 3,6 s → 2 cú 1,8 s; § 13.2). **Cảnh đầu**: nếu `dur ≥ 3,0` s thì cú 1 dài 1,5 s (hook), phần còn lại theo luật chung, mỗi cú ≥ 1,5 s. Kiểu: phóng vào, kéo ra, lia trái, lia phải, lia lên; chọn theo (số cảnh, số cú) nên dựng lại ra cùng kiểu |
| Nối hai cú trên cùng ảnh | — | Khung đầu cú sau **khác rõ** khung cuối cú trước (vd toàn → cận, độ phóng chênh ≥ 0,1 hoặc đổi hướng lia), nối bằng chồng hình 0,2 s; không cắt nhảy giữa hai khung gần giống nhau |
| Cảnh `image_has_text` | — | Phóng tối đa 1,05, không lia (không cắt mất chữ trong ảnh) |

**Chữ**

| Mục | Sau |
|-----|-----|
| Lớp chữ | Hook, nhãn, giá, CTA, dòng minh bạch, phụ đề: PNG RGBA đứng yên, vị trí y như hiện nay (giá 1460) |
| Phụ đề | Mọi cảnh trừ `cta`: lời đọc chia cụm ≤ 2 dòng, font 54, chia thời gian theo số ký tự trên `dur`. Khối phụ đề trong y 1250–1440, x trong ~~88–870~~ **210–870** (giữa khung, rộng 660; § 13.2) (tránh cột nút bên phải; số theo đo của DR-0003 § CTA) |
| `image_has_text: true` | Cảnh đó không có phụ đề (hook/nhãn/giá còn). **Chỉ là chữa tạm**; cách đúng là tạo lại ảnh không chữ. GĐ 1 chưa có ô bấm: quy trình tạm trong hướng dẫn vận hành là "tạo lại ảnh không chữ" |

**Tiếng động** (~~`VIDEO_SFX=1` mặc định~~ **mặc định tắt** `VIDEO_SFX=0`, theo người dùng 2026-11-30; `VIDEO_SFX=1` để bật)

- Tiếng "vút" tổng hợp bằng `anoisesrc` + `bandpass` + `afade`, dài ≤ 0,2 s (ngắn hơn `GAP` 0,25 s), **dứt trước khi giọng câu sau cất lên** (đo bằng khoảng lặng đầu `audio_{i+1}`).
- Chỉ đặt khi **đổi nhóm cảnh** (câu chuyện ↔ sản phẩm/chủ đề ↔ CTA), không đặt giữa hai câu thoại `story`.
- Trộn `amix normalize=0`: giọng không nhỏ đi.

**Clip** (`canh_{i+1}.mp4` / `.mov`, mọi loại cảnh)

- Kiểm clip bằng cách **giải mã 1 khung** của luồng hình đầu tiên (`-map 0:v:0 -frames:v 1 -f null`); không dựa vào `exercise._clip_info` (coi file rác và file chỉ có tiếng là clip hợp lệ; `.mov` xoay báo sai chiều).
- Phủ kín khung theo chiều **hiển thị** (sau xoay), bỏ tiếng clip. `delogo` chỉ khi clip 720×1280 không xoay (kích thước clip Gemini, `GEMINI_MARK`).
- Clip dài hơn cảnh: cắt. Ngắn hơn: chậm tối đa ×1,6, phần còn lại là cú máy trên ảnh của cảnh đó; cảnh không có ảnh riêng (`story` chỉ có clip) thì cú máy trên **khung cuối của clip**, không nhảy sang ảnh sản phẩm. Không giữ một khung đứng yên quá 0,5 s.
- Clip không qua kiểm, hoặc đoạn cảnh có clip dựng lỗi: dựng lại cảnh đó bằng ảnh, in `[CLIP_SKIPPED] scene N: <lý do>`, ghi `segments[i].clip_warning = "<lý do>"` vào `script.json` (xoá khi lần sau dùng được clip). Exit 0.

**`prompts.txt`**

- Mỗi khối prompt (văn bản thường) có dòng nhắc: "Ảnh/clip KHÔNG có chữ, phụ đề, logo. Không vẽ sản phẩm, không vẽ da/cơ thể trước-sau."
- Mục "Gợi ý clip" cho **cảnh `story` đầu tiên** (không cần là cảnh 1): cùng prompt cảnh đó + "8-second vertical video, slow camera move, no talking, mouth closed, no product close-up, no text".

**Công tắc**: `VIDEO_MOTION=0` gọi bộ dựng cũ (hàm hiện tại, đổi tên). Có sửa lỗi lệch tiếng/hình trong đường cũ hay không: Q-1.

### 4.2 Clip theo luật vị trí (DR-0014)

- Một danh sách đuôi chung `SCENE_FILE_EXTS` (ảnh + `.mp4`, `.mov`) cho `_CANH_RE`, kế hoạch đổi tên, `_bo_*` và dọn khi `--approve`.
- Khoá trong `removed` **có cả đuôi** (vd `i4:png`, `i4:mp4`), để cảnh xoá có nhiều file `canh_4.*` thì mọi file đều thành `_bo_*`. Sửa luôn lỗi `png` + `jpg` hiện có (§ 1.1 #9).
- Cảnh `story` có clip tính là "đã có hình" (`write_image_prompts`, `needs_images`). `canh_N.png` vẫn chỉ dùng cho cảnh `story`.

### 4.3 Studio (GĐ 2, sau #47 và #51)

- Mỗi cảnh (trừ thư mục du lịch): nút **"Tải clip"**, **"Bỏ clip"**, xem trước clip. Lưu `canh_{i+1}.<mp4|mov>`, xoá clip cũ cùng số; ảnh `canh_N.*` giữ làm hình dự phòng; đặt `needs_render`. Tải ảnh hoặc clip mới thì **bỏ cờ `image_has_text`** của cảnh đó.
- `studio.py`: `_scene_image_name`, `_replace_image` biết đuôi clip; `SERVED_FILE` thêm `canh_\d+\.(mp4|mov)`.
- Kiểm: ≤ `MAX_UPLOAD` 15 MB (clip Gemini lớn nhất trong `storage/clips/bdc/` là 4,5 MB; video quay điện thoại sẽ vượt), nhận dạng bằng 4 byte ở vị trí 4–8 là `ftyp`, `moov`, `wide`, `mdat` hoặc `free`; `X-Studio: 1`; khoá job; 409 khi có `stage` (C-0014-9). Studio không gọi FFmpeg (C-0001-2).
- Gọi `demo.py` có thời gian chờ tối đa (`studio.py` 346/366), hết giờ thì nhả khoá job và báo lỗi.
- Câu chữ trên giao diện (MKTG):

| Chỗ | Câu |
|-----|-----|
| Cạnh nút tải | "Ảnh/clip không có chữ hay phụ đề. Clip AI chỉ cho người, bối cảnh, vấn đề; không vẽ sản phẩm, không vẽ da/cơ thể trước-sau." · "Cảnh này dài X giây; clip dài hơn sẽ bị cắt phần cuối." |
| Lỗi sai loại file | "Chỉ nhận clip MP4 hoặc MOV. Hãy tải lại file gốc từ Gemini." |
| Lỗi quá lớn | "Clip lớn hơn 15 MB. Hãy dùng clip ngắn khoảng 8 giây." |
| Thẻ cảnh có `clip_warning` | "Clip cảnh N không dùng được, video đang dùng ảnh. Hãy tải clip khác (MP4)." |
| Ô đánh dấu | "Ảnh/clip này đã có chữ sẵn: không chèn phụ đề (nên tạo lại ảnh không chữ)" |
| Trước "Dựng lại video" của video dựng trước DR này | "Video sẽ có kiểu mới (chuyển động, phụ đề), khác bản đang xem." |
| Video có clip/ảnh AI | "Khi đăng: BẬT nhãn 'Nội dung do AI tạo'." |

### 4.4 Du lịch (GĐ 3, sau #47)

`travel.py`: ảnh tĩnh dùng cú máy của module mới; nối bằng `xfade` thay `-f concat -c:v copy` (phải mã hoá lại; Tech Lead đo RAM); chữ phủ sau khi nối như § 4.1; tiếng "vút" theo nhóm nhịp. Kiểm dữ kiện, mã thoát 3–7 giữ nguyên. Clip du lịch vẫn gán theo `media` (DR-0015).

---

## 5. Kế hoạch công việc

| # | GĐ | Việc | Vai trò | Output | Vị trí |
|---|----|------|---------|--------|--------|
| 1 | — | Duyệt DR, trả lời Q-1…Q-4 | Người dùng | ✅ | DR |
| 2 | 1 | Merge #51 trước (hoặc rebase nhánh này lên #51); gọi thư mục video theo `video_paths`, không viết cứng `storage/videos` | Người điều phối, Dev | nhánh cập nhật | git |
| 3 | 1 | Module dựng: thời gian theo khung, 3 lượt dựng, cú máy, hộp ảnh sản phẩm, phụ đề cụm, clip (kiểm giải mã, xoay, bù khung cuối), tiếng "vút", thời gian chờ, dọn file | Dev | `video_motion.py` | mới |
| 4 | 1 | `render_video` gọi module; `VIDEO_MOTION=0`; `SCENE_FILE_EXTS` + khoá có đuôi trong đổi tên/`_bo_`; `needs_images`; `prompts.txt`; `clip_warning` | Dev | `demo.py` | sửa |
| 5 | 1 | Tự kiểm bằng assert (D-2…D-5, D-15, D-16, D-29) | Dev | `scripts/selfcheck_motion.py` | mới |
| 6 | 1 | Ca clip + nhiều đuôi cùng cảnh (D-18) | Dev | `scripts/selfcheck_layout.py` | sửa |
| 7 | 1 | Review diff | Reviewer + Tech Lead | góp ý | — |
| 8 | 1 | Kiểm D-1…D-29 trên bản sao | Tester | báo cáo | thư mục tạm |
| 9 | 1 | Xem khung hình + nghe bản dựng mới của video xà bông **sau khi thay ảnh không chữ** (xem E-1) và 1 video chủ đề | MKTG | `marketing-review.md` | bản sao |
| 10 | 2 | API tải/bỏ/xem clip, bỏ cờ khi tải mới, `image_has_text` trong PUT, thời gian chờ subprocess | Dev | `backend/app/api/studio.py` | sửa |
| 11 | 2 | Nút, xem trước, câu chữ § 4.3 | Dev | `backend/app/web/studio.html` | sửa |
| 12 | 2 | Review bảo mật tải file; kiểm D-30…D-39; xem giao diện | Reviewer + Tech Lead / Tester / MKTG | báo cáo | — |
| 13 | 3 | Áp cho du lịch | Dev | `travel.py` | sửa |
| 14 | 3 | Kiểm D-40…D-42, đo RAM | Tester + Tech Lead | báo cáo | — |
| 15 | 1–3 | Tài liệu § 8, mục Kết quả | BA | docs | docs |

Đề xuất chia PR: GĐ 1 là PR của nhánh này (sau #51); GĐ 2 và GĐ 3 mỗi GĐ một issue con + nhánh + PR (Q-3).

---

## 6. Rủi ro và giả định

| Mã | Nội dung | Cách xử lý |
|----|----------|------------|
| R-1 | RAM/thời gian dựng: lượt nối đo 16 s / 1,37 GB (§ 1.5) | Ngưỡng D-27: thời gian ≤ 3× bộ cũ, RAM đỉnh ≤ 2 GB; vượt thì Tech Lead quyết |
| R-2 | `zoompan` rung khi phóng chậm | Phóng trên ảnh lớn hơn khung; MKTG xem |
| R-3 | PATH có thể trỏ bản FFmpeg khác | Chỉ dùng filter đã kiểm ở 7.1 và 9.0.2; D-26 |
| R-4 | Tiếng "vút" làm `audio_seams.py` báo nổ giả | Đo tiếng nổ trên bản `VIDEO_SFX=0`; nghe bản có tiếng động riêng |
| R-5 | Phụ đề chia theo ký tự lệch nhịp đọc thật | Chấp nhận như `travel.py`; mốc từng từ là DR sau |
| R-6 | Ảnh/clip AI thể hiện sai sản phẩm, hoặc dựng da/cơ thể trước-sau. Ngành làm đẹp/sức khoẻ có thể bị gỡ video, ảnh hưởng affiliate (MKTG: ý kiến, chưa dẫn điều khoản) | C-0016-7; dòng nhắc trong `prompts.txt` và Studio; MKTG kiểm khi review |
| R-7 | `delogo` xoá dấu ✦ Gemini, nên nhãn AI khi đăng càng quan trọng; mọi clip 720×1280 không xoay (kể cả không phải Gemini) bị làm mờ một góc. Điều khoản Gemini về việc xoá dấu: **chưa kiểm** | Studio nhắc bật nhãn AI (§ 4.3); `post.txt` giữ dòng nhãn AI |
| R-8 | Video cũ dựng lại mang kiểu mới | Câu nhắc trước nút Dựng lại (§ 4.3); hướng dẫn vận hành |
| R-9 | Xung đột với #51 ở `demo.py`, `studio.py`, `sandbox_render.py` | Việc #2 ở § 5 |
| A-1 | Clip Gemini là 720×1280, 24 fps (theo `exercise.py`); người vận hành tạo clip trên máy tính, hoặc chuyển từ điện thoại sang máy tính rồi mới tải lên Studio | Hướng dẫn vận hành ghi đủ bước |
| A-2 | CapCut export (DR-0013) không nhận `canh_N.mp4`, vẫn dùng ảnh | Ghi trong `capcut-edit.md`; không sửa `capcut_export.py` |

---

## 7. Ràng buộc mới

| Mã | Nội dung | Lý do | Phạm vi | Gỡ khi |
|----|----------|-------|---------|--------|
| C-0016-1 | Mọi chữ (hook, nhãn, giá, CTA, minh bạch, phụ đề) phủ **sau khi nối cảnh**, đứng yên, không chịu cú máy hay chuyển cảnh; chữ cảnh sau bật đúng mốc giọng của nó, không chồng chữ hai cảnh | Đọc được | `video_motion.py`, `demo.py`, `travel.py` (GĐ 3) | — |
| C-0016-2 | `dur_i` làm tròn theo khung từ thời lượng giải mã, dùng chung cho hình, offset `xfade`, chữ, tiếng (`apad=whole_dur` + cắt). Hình = tiếng = Σ`dur_i` ±0,04 s. Chuyển cảnh chỉ chồng hình, không chồng giọng | Không lệch hình/tiếng | như trên | DR mới (vd cắt khoảng lặng) |
| C-0016-3 | Không khung nào đứng yên quá 0,5 s; mỗi cú máy ≤ 3,5 s; cú trên cùng ảnh nối liền (chồng 0,2 s, khung khác rõ) | Yêu cầu người dùng, không giật | như trên | — |
| C-0016-4 | Ảnh sản phẩm/chứng nhận luôn nằm trọn trong hộp ở mọi khung; cảnh có phụ đề thì đáy hộp ≤ y 1240 | Không cắt mất sản phẩm, không đè phụ đề | như trên | Khi DR-0003 duyệt số vùng an toàn khác |
| C-0016-5 | Tiếng động chỉ tổng hợp bằng FFmpeg trong code, hoặc từ `assets/sfx/` có `LICENSE.txt` (tên, URL nguồn, giấy phép). Không nhạc nền. Trộn không giảm giọng (`normalize=0`); tiếng động dứt trước khi giọng câu sau bắt đầu, chỉ khi đổi nhóm cảnh | Bản quyền, giọng rõ | như trên | DR mới cho nhạc |
| C-0016-6 | Dựng lại vì đổi hiệu ứng/clip không gọi Groq, Gemini hay edge-tts | $0 | `demo.py`, `travel.py` | — |
| C-0016-7 | Ảnh và clip AI chỉ thể hiện người, bối cảnh, vấn đề. **Không** dùng AI để: thể hiện chính sản phẩm (hình dạng, bao bì); để nhân vật cầm hộp sản phẩm do AI vẽ; dựng tình trạng bệnh/da/cơ thể trước-sau hay kết quả sau khi dùng. `post.txt` giữ dòng bật nhãn "Nội dung do AI tạo" | AI vẽ sai là bịa; rủi ro ngành làm đẹp/sức khoẻ | `prompts.txt`, Studio, MKTG review | — |
| C-0016-8 | Clip theo cảnh là `canh_{i+1}.mp4` hoặc `.mov`, theo C-0014-1. Mọi file theo cảnh (mọi đuôi) đổi tên/`_bo_` cùng nhau; khoá kế hoạch có đuôi. Clip ưu tiên hơn ảnh; clip không dùng được thì dùng ảnh, có `[CLIP_SKIPPED]` và `clip_warning`, không dừng dựng | Một luật vị trí; người vận hành thấy lỗi | `demo.py`, `studio.py` (GĐ 2) | Khi bỏ tên file theo vị trí |
| C-0016-9 | `VIDEO_MOTION=0` dựng như bộ cũ; chỉ khác bộ cũ ở phần sửa lệch tiếng/hình nếu Q-1 = có | Đường lui | `demo.py` | Người dùng xác nhận bỏ sau ≥ 10 video GĐ 1 ổn |
| C-0016-10 | Dựng ra file tạm, chỉ thay `video.mp4` khi exit 0; mỗi lần gọi FFmpeg (và Studio gọi `demo.py`) có thời gian chờ tối đa; luôn dọn file tạm | Không mất video cũ, không kẹt khoá job | `demo.py`, `video_motion.py`, `studio.py` (GĐ 2) | — |

supersedes: không có.

---

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | GĐ | Xong |
|----------|--------|----|------|
| `docs/specs/architecture/capabilities/video-render.md` | Video Specifications, Text Overlay Rules (lớp chữ, phụ đề cụm, hộp ảnh, cú máy, `xfade`, tiếng động, thời gian theo khung), File Structure (`canh_N.mp4`, `clip_warning`), Studio (tải clip) | 1, 2 | GĐ 1 ✅ (mục mới "Dựng có chuyển động"), GĐ 2 ☐ |
| `docs/specs/architecture/capabilities/travel-content.md` | Dựng: cú máy, `xfade`, tiếng động | 3 | ☐ |
| `docs/specs/architecture/capabilities/capcut-edit.md` | Clip `canh_N` chưa sang CapCut; thời lượng lệch `video.mp4` | 1 | ✅ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Bước 4 → "Ảnh / clip cho cảnh": không chữ, không vẽ sản phẩm/da trước-sau, tạo clip mở đầu trong Gemini trên máy tính (hoặc chuyển từ điện thoại), nút Tải clip, ô "đã có chữ", câu báo clip hỏng, video cũ dựng lại có kiểu mới, nhớ bật nhãn AI | 1, 2 | GĐ 1 ✅ (§ 4 "Video có chuyển động"), GĐ 2 ☐ (nút Tải clip, ô "đã có chữ") |
| `.claude/CLAUDE.md` | Luồng `render_video`, `canh_N.mp4`, `VIDEO_MOTION`/`VIDEO_SFX` | 1 | ✅ |
| `.env.example` | `VIDEO_MOTION=1`, ~~`VIDEO_SFX=1`~~ `VIDEO_SFX=0` | 1 | ✅ (Dev) |
| `.claude/commands/audio-check.md` | Đo tiếng nổ trên bản `VIDEO_SFX=0` | 1 | Không cần: tiếng "vút" mặc định tắt |
| `TODO.md` | Milestone 4; lỗi tiếng ngắn dần và lỗi đổi tên `png`+`jpg` (đã sửa ở nhánh này); nợ kỹ thuật: gộp `video_motion.py` vào `clipkit.py` | 1–3 | GĐ 1 ✅ (M2h) |

---

## 9. File thay đổi

| File | GĐ 1 | GĐ 2 | GĐ 3 |
|------|------|------|------|
| `video_motion.py` | mới | — | dùng |
| `demo.py` | sửa | — | — |
| `scripts/selfcheck_motion.py` | mới | — | thêm ca du lịch |
| `scripts/selfcheck_layout.py` | sửa | — | — |
| `backend/app/api/studio.py` | — | sửa | — |
| `backend/app/web/studio.html` | — | sửa | — |
| `travel.py` | — | — | sửa |
| `.env.example`, docs § 8 | sửa | sửa | sửa |
| `exercise.py`, `capcut_export.py`, `drive_upload.py`, `studio_travel.py`, `content/travel/*`, `app.html` | không đổi | không đổi | không đổi |

GĐ 1 không chạm file nào của #47. Với #51 chỉ chung `demo.py` (việc #2 ở § 5).

---

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định cho code

Mọi ca chạy trên bản sao (`sandbox_render.py` hoặc thư mục tạm), không Gemini/Drive/Sheet/TikTok. "Video xà bông" = bản sao thư mục `20261128_082422_*`, **không** `--revoice-all` (dùng lại audio, 0 TTS).

| D | Loại | GĐ | Đầu vào | Mong đợi | Cách kiểm |
|---|------|----|---------|----------|-----------|
| D-1 | Bình thường | 1 | Video xà bông, `--render-only` | Exit 0; 1080×1920, 25 fps; thời lượng hình = tiếng = Σ`dur_i` ±0,04 s | `ffprobe` từng luồng |
| D-2 | Bình thường | 1 | Cảnh có hook + phụ đề, nền nhiễu màu | Điểm ảnh lõi chữ giống nhau ở 2 khung cách 1 s trong cùng cụm; nền khác | `selfcheck_motion.py` |
| D-3 | Bình thường | 1 | Câu 40 từ | ≥ 2 cụm, mỗi cụm ≤ 2 dòng font 54; khối chữ trong y 1250–1440, x 88–870; mốc tăng dần, cụm cuối hết ở cuối cảnh | `selfcheck_motion.py` |
| D-4 | Bình thường | 1 | Cảnh 9,0 s chỉ có ảnh (không phải cảnh đầu) | 3 cú 3,0 s, 3 kiểu khác nhau; khung đầu cú sau khác rõ khung cuối cú trước; log `Scene N: 3 shots [...]` | `selfcheck_motion.py` + log |
| D-5 | Bình thường | 1 | Video 8 cảnh | 7 lần `xfade`; chữ cảnh `i` bật tại Σ`dur` trước ±0,04 s; không khung nào có chữ của 2 cảnh | `selfcheck_motion.py` |
| D-6 | Bình thường | 1 | Video xà bông, `VIDEO_SFX=1` và `=0` | Tiếng "vút" chỉ ở chỗ đổi nhóm cảnh (không giữa 2 cảnh `story`), mỗi tiếng ≤ 0,2 s và dứt trước khi giọng câu sau bắt đầu; RMS giọng giữa mỗi cảnh hai bản lệch ≤ 0,5 dB | `astats`, `silencedetect` |
| D-7 | Bình thường | 1 | `canh_1.mp4` 720×1280 8 s cho cảnh 1 (`product`) | Cảnh 1 dùng clip (khung 0,5 s ≠ 2 s); không thấy dấu ✦ | `review_frames.py` |
| D-8 | Biên | 1 | Clip 2 s cho cảnh 6 s có ảnh | Chậm ≤ ×1,6 rồi cú máy trên ảnh; `freezedetect=d=0.5` không báo | FFmpeg |
| D-9 | Biên | 1 | Clip 2 s cho cảnh `story` 6 s **không** có ảnh | Phần bù là cú máy trên khung cuối clip, không hiện ảnh sản phẩm | khung hình |
| D-10 | Biên | 1 | Clip 12 s cho cảnh 3 s | Cắt đúng độ dài cảnh; D-1 vẫn đạt | `ffprobe` |
| D-11 | Biên | 1 | Clip ngang 1920×1080; `.mov` có cờ xoay 90° | Phủ kín khung theo chiều hiển thị, không viền đen, không `delogo` với clip xoay | `cropdetect`, log |
| D-12 | Biên | 1 | Cảnh `story` có `canh_2.png` + `canh_2.mp4` | Dùng clip | log |
| D-13 | Lỗi | 1 | `canh_3.mp4` byte ngẫu nhiên; file chỉ có tiếng đổi tên `.mp4` | Exit 0; cảnh 3 dùng ảnh; `[CLIP_SKIPPED] scene 3`; `script.json` có `clip_warning` ở cảnh 3; thay clip tốt rồi dựng lại thì `clip_warning` mất | `grep`, JSON |
| D-14 | Lỗi | 1 | Làm FFmpeg lỗi giữa chừng (xoá `audio_2.mp3` của bản sao) | Exit ≠ 0; `video.mp4` cũ còn nguyên (hash); không còn `_scene_*`, `_video.tmp.mp4` | `shasum`, `ls` |
| D-15 | Biên | 1 | Video 1 cảnh | Không `xfade`, không tiếng "vút"; exit 0 | `selfcheck_motion.py` |
| D-16 | Biên | 1 | Cảnh 0,5 s | `xfade` ≤ 0,25 s; D-1 đạt | `selfcheck_motion.py` |
| D-17 | Biên | 1 | `image_has_text: true` ở cảnh 3 | Không phụ đề cảnh 3; hook/nhãn/giá còn; độ phóng ≤ 1,05, không lia | khung hình, log |
| D-18 | Hồi quy | 1 | Bố cục: đổi chỗ 2↔3 có `canh_3.mp4`; xoá cảnh 4 có cả `canh_4.png` và `canh_4.mp4`; xoá cảnh 5 có `canh_5.png` + `canh_5.jpg`; `--continue` | Clip theo cảnh của nó; mọi `canh_4.*`, `canh_5.*` thành `_bo_*`, không file nào gắn sang cảnh khác; `--approve` xoá `_bo_*` | `selfcheck_layout.py` |
| D-19 | Hồi quy | 1 | Thư mục `stage = script_review` | `--render-only` vẫn exit 9 | exit code |
| D-20 | Bình thường | 1 | Video có cảnh `story` đầu tiên ở vị trí 2 chưa có hình | Mỗi khối prompt có dòng nhắc không chữ/không vẽ sản phẩm/không trước-sau; mục gợi ý clip cho cảnh 2 có "no talking, mouth closed, no product close-up" | `grep prompts.txt` |
| D-21 | Bình thường | 1 | Video chủ đề (`kind: topic`) | Như D-1, có phụ đề cụm, không cảnh giỏ hàng | `ffprobe`, khung hình |
| D-22 | Hồi quy | 1 | `VIDEO_MOTION=0` | Lệnh FFmpeg giống bản `main` f696439 khi bỏ qua đường dẫn file; nếu Q-1 = có thì chỉ khác ở phần thời lượng/tiếng, và hình = tiếng ±0,04 s | so log, `ffprobe` |
| D-23 | Hồi quy | 1 | D-1 | `audio_N.mp3` không đổi hash; không gọi Gemini/edge-tts/Groq | `shasum`, `grep` |
| D-24 | Hồi quy | 1 | `--capcut` trên bản sao có `canh_1.mp4` | Exit như trước, dùng ảnh | exit code |
| D-25 | Hồi quy | 1 | — | GĐ 1 không sửa `exercise.py`, `travel.py`, file của #47 | `git diff --stat` |
| D-26 | Hồi quy | 1 | D-1 với FFmpeg Homebrew 9.0.2 và imageio 7.1 | Cả hai đạt D-1 | chạy 2 lần |
| D-27 | Hiệu năng | 1 | D-1 so với `VIDEO_MOTION=0` | Thời gian ≤ 3× bộ cũ; RAM đỉnh ≤ 2 GB | `/usr/bin/time -l` |
| D-28 | Hồi quy | 1 | `sandbox_render.py` | `original_unchanged: true` | JSON |
| D-29 | Bình thường | 1 | Cảnh `product` có phụ đề, ảnh rộng hết khung; cảnh đầu 3,4 s | Ở khung đầu và cuối mỗi cú, ảnh sản phẩm nằm trọn trong hộp, đáy ≤ y 1240; cảnh đầu đổi cú ở 1,5 s, hook có từ khung 0 | `selfcheck_motion.py`, khung hình |
| D-30 | Bình thường | 2 | Tải MP4 8 s cho cảnh 1 (`product`) đang có `image_has_text` | 200; `canh_1.mp4`; `.mov` cũ bị xoá; ảnh `canh_1.*` còn; `needs_render`; cờ `image_has_text` bị bỏ | API + `ls` + JSON |
| D-31 | Lỗi | 2 | PNG đổi đuôi `.mp4`; file chữ | 400, đúng câu § 4.3 | API |
| D-32 | Lỗi | 2 | File > 15 MB | 413, đúng câu § 4.3 | API |
| D-33 | Lỗi | 2 | Thiếu `X-Studio: 1` | 403 | API |
| D-34 | Lỗi | 2 | Đang có job; thư mục có `stage` | 409 | API |
| D-35 | Lỗi | 2 | Thư mục du lịch | 400 | API |
| D-36 | Bình thường | 2 | "Bỏ clip" cảnh 1 | Chỉ xoá `canh_1.mp4` / `.mov` | `ls` |
| D-37 | Lỗi | 2 | GET `../x.mp4`, `canh_1.mp4.exe`, `audio_0.mp3` | 404; `canh_1.mp4` trả `video/mp4` | API |
| D-38 | Bình thường | 2 | Thẻ cảnh có `clip_warning`; video cũ chưa dựng kiểu mới; video có clip | Hiện đúng 3 câu tương ứng ở § 4.3 | trình duyệt |
| D-39 | Lỗi | 2 | `demo.py` chạy quá thời gian chờ (giả lập) | Studio nhả khoá job, báo lỗi; job sau chạy được | API |
| D-40 | Hồi quy | 3 | Video du lịch bản sao | Mã thoát 3–7, `fact_check` như cũ; D-1 đạt | theo DR-0008/0015 |
| D-41 | Bình thường | 3 | Cảnh du lịch ảnh tĩnh 8 s | Cú máy ≤ 3,5 s, `xfade`, chữ phủ sau khi nối | log, khung hình |
| D-42 | Hiệu năng | 3 | Video du lịch dài nhất có sẵn | Như D-27 | `/usr/bin/time -l` |

### 10.2 E2E

| E | Người làm | Bước | Kết quả |
|---|-----------|------|---------|
| E-1 | Tester + MKTG | Bản sao video xà bông, **thay `canh_3/4/7` và `anh_sp_6..9` bằng ảnh không chữ** (nếu không thay, MKTG ghi "không đạt do ảnh") → `--render-only` → khung hình + nghe | Không khung đứng > 3,5 s; 3 giây đầu có đổi cú; chữ không rung, không chồng; ảnh sản phẩm không bị cắt; tiếng "vút" không đè đầu câu; giọng rõ như cũ |
| E-2 | Tester | Studio (bản sao): video chủ đề mới → Soạn bố cục → Dựng | Có hiệu ứng, phụ đề cụm |
| E-3 | Tester (GĐ 2) | Studio: cảnh 1 "Tải clip" → xem trước → Dựng lại → tải clip hỏng cảnh 2 → Dựng lại → bấm ô "đã có chữ" cảnh khác → Dựng lại | Clip ở cảnh 1; thẻ cảnh 2 báo clip không dùng được; cảnh có chữ sẵn không bị chồng phụ đề |
| E-4 | Tester | Thư mục cũ `20261119_233448_may-loc-khong-khi-mini` (bản sao) → `--render-only` | Exit 0, kiểu mới |
| E-5 | Người vận hành | Sau merge: đăng video kiểu mới, ghi số qua `/post-analytics` | So chung "kiểu cũ / kiểu mới", cùng loại sản phẩm; không kết luận khi mỗi nhóm < 3 video. **Không** dùng video xà bông hiện tại cho E-5 khi chưa sửa lời "đỡ ngay", "da mịn" (hứa hiệu quả, không có trong `product.json`) và ảnh |

### 10.3 Cổng chất lượng

- `selfcheck_motion.py` và `selfcheck_layout.py` chạy qua.
- Reviewer + Tech Lead không còn Bug mở; MKTG không còn ý "Chặn".
- Tester báo đủ D của GĐ đang làm (nguyên văn vào § 13).

---

## 11. Những gì KHÔNG làm

- Remotion/Node; API tạo video AI trả phí; tự quay; đăng tự động; sửa `app.html`.
- Nhạc nền trong code. Người vận hành có thể thử thêm nhạc trong app TikTok khi đăng; quyền dùng nhạc cho video gắn sản phẩm và việc video nằm ở inbox nháp có thêm nhạc được không: **chưa rõ**, kiểm khi thử.
- Cắt khoảng lặng đầu/cuối câu; mốc thời gian từng từ cho phụ đề.
- OCR phát hiện chữ trong ảnh; tự tải video của người bán trên TikTok Shop (quyền dùng chưa rõ).
- Xuất clip sang CapCut; sửa `exercise.py`; gộp code dựng vào `clipkit.py` (nợ kỹ thuật).
- Chọn hiệu ứng từng cảnh trên Studio.

---

## 12. Câu hỏi mở cho người dùng

Các điểm khác (phụ đề cho cảnh sản phẩm, không dùng OCR, không làm nhạc nền, chưa cắt khoảng lặng, video cũ dựng lại theo kiểu mới) BA đã chốt theo góp ý MKTG và Tech Lead, ghi ở § 4 và § 11.

| Q | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Video hiện nay có lỗi nhỏ: tiếng hơi ngắn hơn hình (video xà bông: hình 35,0 giây, tiếng 34,6 giây), càng về cuối càng lệch. Kiểu dựng mới sẽ sửa lỗi này. Có sửa luôn cho cả "kiểu dựng cũ" (chỉ dùng khi cần quay về kiểu cũ) không? | **Có** | **Có** (2026-11-30) |
| Q-2 | Tiếng "vút" nhỏ khi video chuyển từ phần câu chuyện sang phần sản phẩm, rồi sang phần mời mua. Giữa hai câu thoại thì không có. Bật sẵn, rồi bạn nghe video mẫu để chốt? | **Có** (không thích thì tắt được) | **Có**, bật sẵn (2026-11-30). Sau khi xem bản mẫu, người dùng đổi: **mặc định tắt** (2026-11-30) |
| Q-3 | Thứ tự làm: phần 1 (video có chuyển động, nhận clip khi bỏ file vào thư mục) làm sau khi việc "đổi chỗ lưu video" (#51) xong. Phần 2 (nút "Tải clip" trên Studio) và phần 3 (video du lịch) làm sau khi việc video du lịch (#47) xong. Trong lúc chưa có nút trên Studio, ảnh nào có sẵn chữ thì bạn tạo lại ảnh không chữ. Đồng ý? | **Đồng ý** | **Đồng ý** (2026-11-30) |
| Q-4 | Luật cho ảnh/clip AI: chỉ dùng cho người, bối cảnh, vấn đề. Không dùng AI để vẽ sản phẩm, vẽ người cầm hộp sản phẩm, vẽ da/cơ thể "trước và sau", hay vẽ kết quả sau khi dùng. Video xà bông hiện tại vi phạm luật này ở cảnh 2, 3, 4, 7 nên cần làm lại ảnh trước khi đăng. Đồng ý? | **Đồng ý** | **Đồng ý** (2026-11-30) |

---

## 13. Kết quả

**GĐ 1 xong** (nhánh `feat/issue-50-video-motion`, commit 77eceeb, đã merge `main` e142326; chưa PR). GĐ 2, GĐ 3 chưa làm.

| Việc (§ 5) | Trạng thái |
|------------|------------|
| #2 làm sau #51, đường dẫn theo `video_paths` | ✅ (merge `main`) |
| #3 `video_motion.py` | ✅ |
| #4 `demo.py`: `render_video` gọi module, `VIDEO_MOTION=0`, `SCENE_FILE_EXTS` + khoá có đuôi, `needs_images`, `prompts.txt`, `clip_warning` | ✅ |
| #5 `scripts/selfcheck_motion.py`, #6 `selfcheck_layout.py` thêm ca clip/nhiều đuôi | ✅ |
| #7 Reviewer + Tech Lead | Xong; không còn Bug mở (theo người điều phối) |
| #8 Tester | PASS vòng cuối (bên dưới) |
| #9 MKTG / người dùng xem | Người dùng xem video v2: "80% OK" |
| #10–#14 GĐ 2, GĐ 3 | ☐ |

**Kết quả Tester vòng cuối** (theo báo cáo người điều phối chuyển lại): PASS: 3 selfcheck; video xà bông hình = tiếng 34,8 s, không tiếng "vút"; video chủ đề 15,8 s; clip `canh_1.mp4`; `VIDEO_MOTION=0`; video du lịch cũ; Studio render.

### 13.2 Lệch so với thiết kế (đã chấp nhận)

| Mục DR | Thiết kế | Làm thật | Lý do / nguồn |
|--------|----------|----------|---------------|
| § 4.1 Ba lượt dựng #2 | `slideleft` giữa 2 cảnh `story` | Mọi chỗ nối là `fade` (hoà tan 0,3 s) | `video_motion.py` dòng 323; tránh kéo hình chạy |
| § 4.1 Hình, C-0016-4 | Hộp ảnh cố định, đáy ≤ 1240 | Cảnh đầu: hộp từ đáy chữ hook + 10 px tới 1240 | `demo.py` 1740–1741; ảnh mở đầu to nhất có thể |
| § 4.1 Chữ, D-3 | Phụ đề x 88–870 | x 210–870 (giữa khung, rộng 660) | `demo.py` `CAPTION_W = 660` |
| § 4.1 Cú máy | Mỗi cú ≥ 2 s | Chia đều `ceil(dur/3,5)` cú, có cú < 2 s | `plan_shots`; vẫn đạt C-0016-3 (≤ 3,5 s) |
| § 4.1 Tiếng động, Q-2, D-6 | `VIDEO_SFX=1` mặc định | **Mặc định tắt**, `VIDEO_SFX=1` để bật | Người dùng 2026-11-30 sau khi xem bản mẫu |
| § 4.1 Clip | Giải mã 1 khung | `probe_clip` giải mã đúng 1 khung (`-frames:v 1`) | `video_motion.py` dòng 201; khớp thiết kế |

### 13.3 Chưa làm / còn mở

- GĐ 2 (nút "Tải clip"/"Bỏ clip", ô "đã có chữ" trên Studio), GĐ 3 (du lịch).
- Chưa có người nghe/cảm nhận chuyển động trên nhiều video; chưa thử clip quay bằng điện thoại thật (`.mov` xoay chỉ kiểm bằng file tự tạo).
- Lỗi **#54** đọc lặp (người dùng nghe thấy ở giây 13 và 18 của video xà bông v2): lỗi giọng, không thuộc DR này, đi đường `/bug`.
- Cặp từ không ngắt phụ đề (`CAPTION_PAIRS` trong `demo.py`) là danh sách cố định; từ ghép mới có thể bị ngắt dòng giữa chừng.
- RAM: imageio-ffmpeg dựng video 12 cảnh vượt 2 GB (ngưỡng D-27); bộ cũ cũng vượt. Nợ kỹ thuật, ghi `TODO.md`.

### 13.4 Góp ý review DR (2026-11-29) và cách xử lý

| Nguồn | Mục | Xử lý |
|-------|-----|-------|
| Tech Lead Chặn 1 (lệch tiếng/hình) | § 4.1 Thời gian, C-0016-2, D-1, D-22, Q-1 | Nhận |
| Tech Lead Chặn 2 (đổi tên nhiều đuôi) | § 4.2, C-0016-8, D-18 | Nhận; lỗi `png`+`jpg` có sẵn trên `main` sửa cùng nhánh này |
| Tech Lead Chặn 3 (kiểm clip, xoay) | § 4.1 Clip, D-11, D-13 | Nhận |
| Tech Lead Nên sửa 4–7 | § 4.1 Ba lượt dựng, cú máy; C-0016-10; D-27, D-39 | Nhận. Mục 7 "mỗi cú ≥ 2 s" có ngoại lệ ở cảnh đầu (cú 1 dài 1,5 s, theo MKTG #5, để 3 giây hook có chuyển động) |
| Tech Lead Gợi ý 8–10 | § 4.3, D-22, § 1.4, § 5 #2 | Nhận |
| MKTG Chặn 1–4 | § 4.1 Hình/Chữ, C-0016-4, C-0016-7, E-1, Q-4 | Nhận. Chặn 3b (ô bấm cùng đợt): không kéo Studio vào GĐ 1 vì đụng file của #47/#51; thay bằng quy trình tạm "tạo lại ảnh không chữ" (Q-3) |
| MKTG Nên sửa 5–14 | § 4.1, § 4.3, D-3, D-6, D-9, D-13, D-29, D-38 | Nhận. #6 (cắt thẳng) và Tech Lead #7 (không cắt nhảy) gộp thành: khung khác rõ + chồng 0,2 s |
| MKTG Gợi ý 15–17 | R-7, A-1, E-5 | Nhận |

---

## 14. Liên quan

- DR-0001 (C-0001-1/2/3), DR-0003 (vùng an toàn, đề xuất), DR-0009, DR-0013 (CapCut), DR-0014 (C-0014-1/9), DR-0015 (#47, chưa merge); nhánh #51 `feat/issue-51-video-root`.
- Code: `demo.py` `render_video` (1558), `_scene_*`, `write_image_prompts`, `_CANH_RE` (2236), kế hoạch đổi tên (2340–2404); `exercise.py` `render`, `_overlay`, `_clip_input`, `_clip_info`, `GEMINI_MARK`; `travel.py` `_render_scene`, `subtitle_chunks`; `backend/app/api/studio.py` `upload_image`, `SERVED_FILE`, subprocess 346/366.
- Thư mục dẫn chứng: `storage/videos/20261128_082422_xa-bong-sinh-duoc-htx-110g-lam-sach-da-d` (repo gốc).
