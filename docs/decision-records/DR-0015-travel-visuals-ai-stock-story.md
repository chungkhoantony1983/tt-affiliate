# DR-0015: Video du lịch có hình đúng nội dung (ảnh AI tự tạo + ảnh/clip miễn phí có kiểm khớp) và kịch bản có câu chuyện

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| ✅ Đã duyệt. **GĐ 1 + § 4.9 (xác nhận hình) đã code và kiểm** (commit 3c75ac2, merge origin/main 45a6c13, nhánh `feat/issue-47-travel-visuals`). **GĐ 2 (kịch bản câu chuyện) và GĐ 3 (chọn hình trong Soạn bố cục) chưa làm**; thứ tự hai giai đoạn này đang mở (`TODO.md`) | 2026-11-28 | Claude (BA) | Người dùng (2026-11-29, qua người điều phối) |

Capability: `travel-content` (chính), `video-render` (Studio) · GitHub issue: #47 · Nhánh: `feat/issue-47-travel-visuals` (worktree `.worktrees/issue-47`) · Cấp: L

> **Số DR**: quét 2026-11-28 sau `git fetch` (mọi ref local/remote, thư mục DR của repo gốc và worktree `issue-46`, `issue-47`): số lớn nhất là DR-0014, nên DR này là **0015**. Không thấy trùng số.
>
> **supersedes (một phần)**: **DR-0010** (đề xuất, chưa duyệt, chưa có code) phần **nguồn hình**: thư viện cảnh quay tự quay, `--broll-add`, mã 8 `needs_broll`, loại cảnh `observe`, C-0010-1/2/5/6/8/10/11, U5. DR-0010 nằm trên `main` nên không sửa file; § 3 ghi rõ phần nào giữ, phần nào bỏ. **DR-0011** (đã duyệt): với video du lịch, cổng `media_review` gộp vào bước "Soạn bố cục" của DR-0014 (C-0015-9). **DR-0002 D-8** (loại stock gắn thẻ AI): **giữ nguyên**.
>
> **Ngoài phạm vi**: công cụ kiểm thử video travel (issue #46, phiên khác, `scripts/` + `agent/commands/`).

---

## 1. Bối cảnh

### 1.1 Vấn đề gốc (video `storage/videos/20261118_083204_travel_vn_en-us_what-s-the-difference-between-northern-a`)

Câu hỏi "What's the difference between Northern and Southern pho?". Video có 4 cảnh: hook, 2 cảnh trả lời, outro. Dài khoảng 15 giây, dùng 2 dữ kiện (`f1`, `f2` từ vietnam.travel, tier 1). Cảnh 1 là đồi sương, cảnh 2 là cối xay gió, cảnh 3 là đàn gia súc. Không cảnh nào có hình phở.

Nguyên nhân, đọc trong `travel.py` trên `main` (a8bd698):

| # | Chỗ trong code | Hành vi | Hậu quả |
|---|----------------|---------|---------|
| 1 | `_queries` (1313) | Truy vấn là `"vietnam " + visual`. `visual` là chữ tự do do Groq viết ("steaming bowl of pho"). Truy vấn cuối luôn là **`"vietnam"`** đứng một mình | Hết kết quả khớp thì tìm "vietnam" và lấy được bất kỳ clip nào về Việt Nam |
| 2 | `candidate_ok` (1225) | Chỉ kiểm thẻ AI (D-8), giấy phép, và thẻ có **một chữ** trong `required_tags_any` ("vietnam", "hanoi"...) | Clip cối xay gió gắn thẻ "vietnam" vẫn qua. Code không kiểm clip có đúng món đang nói không |
| 3 | `build_media` (1365–1371) | Không có clip mới thì "dùng lại clip của cảnh trước" | Hình lạc đề lan sang cảnh sau |
| 4 | `write_script` (900–934) | Cấm mọi nhận xét, lời dẫn ("No personal recommendation, opinion, praise, tip or remark"); mỗi câu ≤ 15 từ (`MAX_SENTENCE_WORDS`); 2–4 cảnh trả lời (`pillars.json → food.answer_segments`) | Lời là danh sách dữ kiện, không có câu chuyện, video ngắn |
| 5 | `content/travel/destinations/vn.json → pronunciations.en` | `"Pho": "fuh"`, `"Phở": "fuh"` (có từ 2026-11-16, bản chụp trong `topic.json` của video phở cũng có). `tts_text` thay cả chữ viết thường vì so không phân biệt hoa thường | Phiên #46 cho Whisper chép cảnh 1 và nhận được "Fa". Đây chỉ là tín hiệu: chuỗi "fuh" gửi cho edge-tts có thể đọc thành "fa", cũng có thể chỉ là Whisper chép sai. **Cần người nghe kiểm.** Bộ cách đọc chưa có "Phở Bắc", "Phở Nam", "Sai Gon" |

Không còn xem lại được thẻ của 3 clip đã chọn vì `storage/travel_cache/` đã bị xoá. Kết luận trên dựa vào đọc code.

### 1.2 Yêu cầu của người dùng (nguyên văn)

> "Tôi muốn hình do AI tạo và tự tìm trên mạng các nguồn ảnh miễn phí chất lượng nhiều. Tôi không tự quay được do không có năng khiếu. Tôi ở hà nội"

- **Ai được lợi**: người vận hành (không rành kỹ thuật, không tự quay) và người xem (thấy đúng món đang nói).
- **DR-0010 không làm được**: DR-0010 dựa vào 16 clip tự quay (U5, chưa xác nhận). Người dùng nay nói rõ là không quay được.

### 1.3 Đã có sẵn (đọc code)

| Có sẵn | Ở đâu | Dùng lại thế nào |
|--------|-------|------------------|
| Tìm Pixabay video, Pexels video, ảnh Wikimedia Commons; cache 24 giờ; tải về có kiểm host CDN, ≤ 80 MB, ghi `.part` | `travel.py` 1114–1310 | Giữ. Chỉ đổi cách tạo truy vấn và cách lọc |
| Dựng ảnh tĩnh bằng `zoompan` | `_render_scene` (1607) | Ảnh AI và ảnh Wikimedia đi chung đường này |
| Dòng ghi công `Photo: {author}, {license}` trên khung; `credits.txt`; bình luận ghim cho ảnh CC | H-7, `write_credits`, `write_post_kit` | Giữ, thêm dòng cho ảnh AI |
| Nhãn "Cần ảnh" trên Studio khi thư mục có `prompts.txt`; nút Duyệt bị khoá | `studio.py _label` (209), `studio.html` (1480, 1485) | Video du lịch dùng lại đúng cơ chế này (GĐ 1) |
| Tải ảnh lên theo cảnh `canh_{i+1}.<ext>` (kiểm kiểu ảnh, ≤ 15 MB, `X-Studio: 1`); nút "Chép gợi ý tạo ảnh" | `studio.py upload_image` (660), `studio.html` (1352) | Hiện chặn video du lịch (dòng 677–678). GĐ 1 mở cho du lịch |
| `IMAGE_PROVIDER=manual`: người dùng tạo ảnh trong Gemini app theo `prompts.txt` | `demo.py` 1353–1390, `CLAUDE.md` | Cùng quy trình người vận hành đã quen với style story |
| Bước "Soạn bố cục" (`stage: script_review`, `--continue`, `--rewrite`, `layout_rules.py`) | DR-0014 PR 1 (sản phẩm, chủ đề) | GĐ 3 làm phần du lịch của DR-0014 và thêm hình vào đó |
| `pronunciations` theo ngôn ngữ, `tts_text` | `vn.json`, `travel.py` 1404 | Giữ, bổ sung từ và thêm bước nghe (§ 4.6) |

### 1.4 Ràng buộc ngoài

- App TikTok đang xét duyệt: không đổi `app.html`, không đổi scope. Video vào inbox nháp, đăng tay.
- Shopee tạm dừng. Kênh chưa có quyền affiliate nên video du lịch không bán hàng.
- Nhãn nội dung AI của TikTok: trang trợ giúp "About AI-generated content" (support.tiktok.com) yêu cầu gắn nhãn cho nội dung AI trông như thật (theo issue #47). **BA chưa đọc được nguyên văn**: ngày 2026-11-28 tải tự động `https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content` chỉ nhận về khung trang dựng bằng JS, không có chữ. Vì vậy DR chọn mức an toàn: video có ảnh AI **luôn** bật nhãn (C-0015-6). Người vận hành mở trang bằng trình duyệt, ghi URL và ngày vào `TODO.md` (giữ ý của C-0010-9).
- Ràng buộc dữ kiện giữ nguyên: C-0002-1 (bị C-0008-1 thay), C-0002-3, C-0002-4, C-0002-5, C-0008-1, C-0008-2, DR-0008 quyết định 3 (travel chỉ edge-tts).

---

## 2. Quyết định

> **Mỗi cảnh du lịch có danh sách `subject` (món, vật, nơi cụ thể bằng tiếng Anh). Code lấy truy vấn tìm stock từ danh sách này, không dùng chữ tự do. Stock chỉ được dùng khi thẻ, tiêu đề hoặc mô tả chứa đúng `subject`. Với câu hỏi so sánh (vd phở Bắc và phở Nam), cảnh hook và các cảnh trả lời dùng ảnh AI trước, vì stock không phân biệt được hai kiểu. Không có hình đúng thì cảnh được để trống, không lấy bừa và không dùng lại hình cảnh trước. Code ghi gợi ý tạo ảnh vào `prompts.txt`; người vận hành tạo ảnh trong Gemini app ($0) rồi tải lên Studio. Cảnh có ảnh AI hiện nhãn nhỏ "AI-generated image", và video có ảnh AI luôn bật nhãn nội dung AI khi đăng. Còn cảnh trống thì không duyệt được. Làm theo 3 giai đoạn nhỏ: GĐ 1 làm hình đúng (ít code; chỉ để nghiệm thu nội bộ, chưa đăng vì lời vẫn khoảng 15 s kiểu liệt kê), GĐ 2 làm kịch bản câu chuyện 4 nhịp (lấy từ DR-0010; video đầu tiên được đăng là bản GĐ 2), GĐ 3 cho xem và chọn hình từng cảnh trên Studio, nằm trong bước Soạn bố cục của DR-0014.**

| # | Quyết định | GĐ | Chi phí |
|---|-----------|----|---------|
| Q1 | Groq trả thêm `subject` (1–3 cụm, mỗi cụm ≤ 3 từ, tiếng Anh, danh từ cụ thể) và `image_prompt` cho mỗi cảnh **trong cùng lượt gọi viết kịch bản**. Bỏ `visual` khỏi truy vấn | 1 | $0, 0 lượt Groq thêm |
| Q2 | Lọc khớp nội dung: stock phải chứa nguyên từ ≥ 1 `subject` (đã chuẩn hoá số nhiều, gạch nối, bỏ dấu). Vẫn giữ luật thẻ nơi (R-4), trừ khi `subject` khớp nằm trong `media_keywords.local_subjects` (món/vật chỉ có ở điểm đến, vd "pho", "banh mi") | 1 | $0 |
| Q3 | Không có hình đúng: cảnh có `media_flag: "missing"`, khung là thẻ tối ghi "Thiếu hình cảnh N". **Mọi** cảnh thiếu (kể cả cảnh 1, kể cả cảnh không được dùng AI, kèm lý do và việc cần làm) đều được ghi vào `prompts.txt`. Sheet ghi `needs_images`, Studio hiện "Cần ảnh", `--approve` thoát mã **4**. Không bao giờ xoá thư mục vì thiếu hình. Không dùng lại hình cảnh khác, trừ outro dùng lại hình **hiện tại** của hook (C-0015-3) | 1 | $0 |
| Q4 | Ảnh AI: người vận hành tạo trong Gemini app, tải lên Studio cho từng cảnh (`canh_{i+1}.*`). Ảnh tải lên thắng stock của cảnh đó, có nút "Bỏ ảnh này". Không gọi API ảnh (cần billing). Trần số ảnh AI mỗi video: Q-5 | 1 | $0 |
| Q5 | Luật cảnh nào được dùng AI (§ 4.3) **chỉ xét `subject`**, không xét lời. Luật kiểm trong `travel.py` từ hồ sơ, không tin cờ trong `script.json` | 1 | $0 |
| Q6 | Ảnh AI có nhãn nhỏ "AI-generated image" trên khung (cả khi outro dùng lại ảnh AI của hook). `post.txt` có một dòng "Giọng đọc máy và ảnh AI ở cảnh …: BẮT BUỘC bật nhãn 'Nội dung do AI tạo'". `credits.txt` có dòng cho ảnh AI | 1 | $0 |
| Q7 | Cách đọc: bổ sung `pronunciations` ("Phở Bắc", "Phở Nam", "Sai Gon"...); `post.txt` và Studio liệt kê các từ đã được thay cách đọc để người vận hành nghe kiểm (§ 4.6) | 1 | $0 |
| Q7b | Outro theo trụ cột: `pillars.json → <pillar>.outro_line` (vd `food`: lời chào kênh). Câu "Check the official site before you go" chỉ xuất hiện khi video có dữ kiện thuộc `tier1_categories`. Như vậy vẫn đúng C-0002-4, vì C-0002-4 chỉ bắt câu này cho video visa, y tế, an toàn, luật | 1 | $0 |
| Q8 | Kịch bản câu chuyện 4 nhịp **30–60 s** (hook → a → b → teaser) với loại cảnh `bridge` và `teaser`, lấy từ DR-0010 (bỏ `observe`). Dài bao nhiêu là do số dữ kiện có nguồn quyết định, không độn. Khung 30–60 s nằm trong T11 của `travel-review` (15–60 s), nên không sửa skill. DR-0010 đặt 60–90 s, nhưng phở chỉ có 2–5 dữ kiện, nên DR này không lấy khung đó | 2 | $0 |
| Q9 | Studio, du lịch trong bước Soạn bố cục (DR-0014 phần du lịch): mỗi cảnh hiện lời, dữ kiện và **hình**: tối đa 6 ứng viên stock để chọn, nút "Tìm thêm hình", ô tải ảnh AI. Gộp cổng `media_review` của DR-0011 vào cùng màn hình | 3 | $0 |
| Q10 | Giữ D-8: stock gắn thẻ AI vẫn bị loại | 1 | $0 |

---

## 3. Giữ và bỏ gì của DR-0010

| Phần của DR-0010 | Quyết định | Lý do / GĐ |
|------------------|------------|------------|
| Cấu trúc 4 nhịp hook → a → b → teaser, không outro cho series phở, nguồn + tháng năm ở cảnh teaser và caption (Q3, § 5.2) | **Giữ**, khung thời lượng đổi thành 30–60 s, số cảnh theo số dữ kiện | GĐ 2 (Q8) |
| Loại cảnh `bridge`, `teaser` và kiểm (C-0010-4: ≤ 12 từ, không chữ số, không từ so sánh/tuyệt đối, chạy cả `strict=False`) | **Giữ** | GĐ 2 |
| Loại cảnh `observe` | **Bỏ** | Chỉ đúng khi tả clip tự quay. Ảnh AI và stock không cho phép "tả điều thấy" như dữ kiện |
| Quy tắc lời "như người" (§ 6.4), từ cấm (best, top, authentic, worth...), cảnh báo tự động | **Giữ** | GĐ 2 |
| edge-tts cải tiến (§ 6.3), Groq backoff + ghi `usage` (T13, T14) | **Giữ** | GĐ 2 |
| Dissolve frame-exact giữa nhịp, kiểm tổng khung, RAM ≤ 1 GB mỗi lệnh (§ 6.5, C-0010-7) | **Giữ** | GĐ 2 |
| Phụ đề EN theo cụm 3–6 từ; `subtitles_vi` tắt mặc định cho series phở (U3) | **Giữ** | GĐ 2 |
| Không nêu tên quán ở video đầu; tên quán chỉ khi có fact (U4, C-0010-3) | **Giữ** | GĐ 1. Thêm: ảnh AI không bao giờ vẽ quán có tên (C-0015-4) |
| Checklist nhãn AI trong `post.txt` (C-0010-9) | **Giữ, siết lại** | C-0015-6 |
| File series `content/travel/series/pho-north-south.json`, cột Sheet `series` | **Giữ**, bỏ phần `shots`/`variants_min`/`mandatory` của thư viện | GĐ 2 |
| Thư viện cảnh quay `BROLL_DIR`, `index.json`, `--broll-add`, `.command` nhập clip, chuẩn hoá clip điện thoại, `library_problem` (§ 5.3, 5.4, C-0010-6, C-0010-8) | **Bỏ** | Người dùng không tự quay |
| Mã 8 `needs_broll` trước khi gọi Groq, `--resume` (C-0010-10) | **Bỏ** | Thiếu hình nay xử lý bằng `needs_images` (GĐ 1) và mã 9 trong bước bố cục (GĐ 3). Mã 8 vẫn để trống |
| Nhịp a/b chỉ dùng clip thư viện (C-0010-2); `style`/`filmed_at` (C-0010-5) | **Bỏ**, thay bằng C-0015-4 | Phở Bắc/Nam phân biệt bằng ảnh AI theo dữ kiện, người duyệt kiểm |
| Hướng dẫn quay, quy tắc quay (§ 6.9, C-0010-11), U5 | **Bỏ** | — |
| DR-0010b (Gemini TTS cho travel) | Không đổi, ngoài DR này | — |

---

## 4. Chi tiết thiết kế

### 4.1 Dữ liệu `script.json` (thêm, mọi chỗ đọc đều dùng `.get` để thư mục cũ vẫn chạy)

```jsonc
"segments": [{
  "kind": "hook|answer|outro" /* GĐ 2: + "bridge" | "teaser", + "beat" */,
  "subject": ["pho", "noodle soup"],          // Q1; outro: []; sửa được trên Studio (§ 4.5)
  "image_prompt": "A bowl of pho with clear broth, lemon and sliced chili ...",  // Q1; Groq KHÔNG ghi tỉ lệ khung; code ghép đuôi cố định sau khi kiểm (C-0015-8)
  "ai_first": true,                            // cảnh hook + answer của câu hỏi so sánh (hook có "compare": true): không tìm stock, vào thẳng prompts.txt
  "ai_ok": true,                               // do travel.py tính lại mỗi lần (C-0015-5); Studio chỉ đọc để hiện
  "media_flag": "missing",                     // chỉ khi cảnh chưa có hình
  "candidates": [ /* GĐ 3: ≤ 6 ứng viên stock đã qua lọc */ ]
}],
"media": [
  {"file": "clip_1.mp4", "provider": "pixabay", ... },   // như cũ
  {"file": "canh_3.png", "provider": "ai", "type": "image", "license": "AI-generated",
   "author": "AI-generated image (Gemini app), operator", "page": "", "id": "canh_3"}
]
```

- Mục `provider: "ai"` **không** vào `PROVIDER_DOMAIN`/`PROVIDER_CDN`/`download_media`. Có hàm kiểm riêng `ai_media_problem(m, out_dir, seg, snap)`: tên file khớp `^canh_\d{1,3}\.(png|jpg|jpeg|webp)$` và `Path(file).name == file`; file có thật; cảnh dùng nó có `ai_ok` (tính lại). Trong `render`, vòng kiểm `media[]` xử lý mục `ai` bằng `ai_media_problem` rồi bỏ qua `media_problem` (C-0015-7).
- **Gán hình mỗi lần dựng** (`render_only`, `_run_row_body`, sau này `--continue`), theo thứ tự: (1) xoá mọi mục `ai` cũ khỏi `media[]`; (2) với từng cảnh `i`, nếu có `canh_{i+1}.*` (lấy file đầu tiên theo thứ tự `.png, .jpg, .jpeg, .webp`, giống `studio.py _scene_image`) thì tạo mục `ai` mới, gán cho cảnh, và bỏ clip stock cũ khỏi cảnh đó; (3) cảnh có `media_flag` hoặc `subject` đã đổi thì tìm stock lại ($0); (4) outro gán lại `media` = `media` hiện tại của hook (kể cả mục `ai`, kèm nhãn). Studio chỉ lưu hoặc xoá file ảnh, không ghi `media[]` (C-0001-2).
- Hồ sơ: `vn.json → media_keywords.local_subjects` (mới), `media_keywords.deny_tags` (mới, lấy từ DR-0010), `ai_forbidden_subjects` (mới, § 4.3). `audiences/en-us.json → labels.ai_image` = "AI-generated image" (mới), `ai_prompt_suffix` (mới). `pillars.json → <pillar>.ai_images: true|false` (mới; `food`, `culture` = true; `prep` = false), `<pillar>.outro_line` (mới, Q7b).
- Dò tên nơi (trong `_queries` và trong luật AI) so **cả khoá lẫn mọi giá trị** của `media_keywords.places` sau `_plain`. Ví dụ "Hanoi", "Saigon", "Ho Chi Minh City" đều nhận ra. Hiện tại `_queries` (dòng 1318–1320) chỉ so khoá.

### 4.2 Tìm và lọc stock (GĐ 1)

1. **Truy vấn**: với mỗi `subject` s, theo thứ tự: `s` và `"<nơi> s"` (nơi lấy từ `media_keywords.places` nếu câu hỏi hoặc lời có tên nơi). **Không có truy vấn chỉ gồm tên nước.** Pixabay → Pexels → Wikimedia như hiện nay. Cache 24 giờ giữ nguyên (tài liệu Pixabay API yêu cầu cache 24 giờ).
2. **Khớp** (`subject_match(c, subjects)`): gộp `tags` + tiêu đề + mô tả + slug, rồi `_plain` (bỏ dấu NFD, chữ thường), thay `-`/`_` bằng dấu cách, bỏ đuôi số nhiều `s`/`es` ở cả hai bên. Khớp nguyên cụm theo ranh giới từ, ví dụ "noodle soup" khớp cả cụm, "pho" không khớp "phone".
3. **Đạt khi**: không có thẻ AI (D-8) **và** giấy phép hợp lệ (C-0002-3) **và** không có `deny_tags` **và** ≥ 1 `subject` khớp **và** (có thẻ nơi theo `required_tags_any` **hoặc** `subject` khớp nằm trong `local_subjects`).
4. **Xếp hạng**: số `subject` khớp nhiều hơn → độ dài phù hợp (như T-9) → thứ tự nhà cung cấp.
5. Mỗi `(provider, id)` chỉ dùng một lần trong video. Hết ứng viên → `media_flag: "missing"` (Q3). Bỏ lệnh `raise` khi cảnh đầu không có hình (`build_media` 1366–1368), vì lệnh này làm `_drop_if_no_video` xoá thư mục.
6. **Câu hỏi so sánh**: Groq đặt `"compare": true` ở hook khi câu hỏi so sánh hai kiểu của cùng một thứ (Bắc/Nam). Khi đó hook và các cảnh `answer` có `ai_first` (không tìm stock), vì stock "pho" không phân biệt được hai kiểu (thẻ chỉ ghi "pho"). `image_prompt` của hook vẽ **hai bát cạnh nhau** theo đúng dữ kiện của hai kiểu. Cảnh `ai_ok = false` không bao giờ có `ai_first`.
7. Stock khớp `subject` vẫn có thể sai chi tiết so với dữ kiện. Studio hiện quote cạnh **mọi** hình (stock lẫn AI), và mọi cảnh `ai_ok` đều có "Chép gợi ý tạo ảnh" và "Tải ảnh lên" để thay (§ 4.5, R-1).
8. Video, ảnh Pixabay: GĐ 1 chỉ tìm **video** Pixabay như hiện nay. Ảnh Pixabay qua API có `largeImageURL` tối đa 1280 px (tài liệu Pixabay API), khi cắt 9:16 thì mờ, nên chưa dùng.

### 4.3 Ảnh AI: khi nào được dùng, tạo thế nào

**Cách tạo (Q4)**: `prompts.txt` cho du lịch liệt kê mọi cảnh thiếu hình, đánh số "Cảnh N" giống Studio (bắt đầu từ 1). Cảnh `ai_ok` có `image_prompt` của Groq ghép thêm `ai_prompt_suffix` của hồ sơ, ví dụ: "vertical 9:16, photorealistic food photography, natural light, no text, no letters, no logos, no signboards, no recognisable faces, no real landmark". Kèm hướng dẫn tiếng Việt: mở gemini.google.com → dán gợi ý → tải ảnh về → Studio → Cảnh N → Tải ảnh lên. **Tải đủ ảnh cho mọi cảnh rồi mới bấm Dựng lại video, chỉ bấm một lần.** Cảnh không được dùng AI có dòng lý do và việc cần làm (xem dưới). Studio có nút "Chép gợi ý tạo ảnh" (đã có cho video sản phẩm).

**Luật (chỉ xét `subject`, Q5)**: `ai_ok = pillar.ai_images` **và** không `subject` nào thuộc `ai_forbidden_subjects`. Danh sách cấm gồm mọi khoá và giá trị của `media_keywords.places`, cộng các từ trong hồ sơ: landmark, temple, pagoda, bay, lake, citadel, museum, shop, restaurant, sign, passport, visa, map, document, police. Ví dụ: với lời "In Hanoi, pho has a clear broth" và `subject=["pho"]`, cảnh được dùng AI (lời có thể nhắc thành phố; bức ảnh chỉ vẽ món). Với `subject=["hoan kiem lake"]` thì bị cấm.

**Cảnh không được dùng AI** (`ai_ok = false`), vì ảnh AI trông như thật dễ bị xem là ảnh thật và có thể vẽ sai:
- Địa danh, công trình có thật (Hồ Gươm, Vịnh Hạ Long, phố cổ Hội An).
- Quán hay thương hiệu có tên, biển hiệu, chữ viết.
- Người thật, người nổi tiếng (`TODO.md` § 5).
- Giấy tờ, bản đồ, biển báo; trụ cột có `ai_images = false` (`prep`: visa, nhập cảnh, y tế, an toàn, luật).

**Cảnh `ai_ok = false` không có stock khớp**: không kẹt mãi. Studio GĐ 1 cho sửa ô "Chủ đề hình" (`subject`, tiếng Anh, 1–3 cụm) và lời đọc của cảnh. Bấm Dựng lại thì `travel.py` tính lại `ai_ok` và tìm stock lại cho cảnh đó ($0). `prompts.txt` và Studio ghi đúng thao tác: "Cảnh N vẽ địa danh/giấy tờ thật nên không dùng ảnh AI được, và chưa tìm thấy ảnh thật khớp. Đổi Chủ đề hình sang món ăn hoặc đồ vật trong cảnh (vd `pho`) hoặc sửa lời cảnh này, rồi bấm Dựng lại video". Ở GĐ 3 người vận hành chọn thêm từ ứng viên stock.

**Trần ảnh AI mỗi video**: chưa chốt (Q-5). Video phở GĐ 1 cần khoảng 3 ảnh (hook + 2 cảnh trả lời); GĐ 2 cần nhiều hơn.

**Rủi ro AI vẽ sai** (vd phở Bắc có giá đỗ, trái với `f1`): trên Studio, ngay cạnh ảnh của cảnh `answer` là câu trích nguyên văn của dữ kiện. Checklist duyệt có mục "Ảnh AI khớp dữ kiện của cảnh (không thêm món/rau/chi tiết mà nguồn không nói)". Code không chứng minh được ảnh đúng nên người duyệt là cửa chốt (R-1).

**Chi phí thật**:

| Cách | Giá | Nguồn | Chọn |
|------|-----|-------|------|
| Gemini app (web/điện thoại), người vận hành tự tạo | $0. Giới hạn số ảnh/ngày của gói miễn phí: **chưa rõ**. Ảnh có dấu mờ nhìn thấy được hay không: **chưa rõ** (người dùng kiểm ảnh đầu tiên) | `CLAUDE.md` (`IMAGE_PROVIDER=manual`) | ⭐ |
| Gemini API `gemini-2.5-flash-image` | Free tier: "Not available". Trả phí **$0.039/ảnh**. Model sẽ ngừng ngày **15/03/2027** | ai.google.dev/gemini-api/docs/pricing (đọc 2026-11-28) | Không (cần billing, trái P02) |
| Gemini API `gemini-3.1-flash-lite-image` | Free tier: "Not available". **$0.0336/ảnh 1K** | như trên | Không. Nếu sau này bật billing: 6 ảnh/video ≈ $0.20/video (6 × $0.0336) |
| Pollinations | Không dùng được: ảnh 576 px, có watermark, sai prompt, sau đó trả 402 | `TODO.md` § 5 | Không |

### 4.4 Nguồn miễn phí

| Nguồn | Key | Giấy phép / ghi công | Giới hạn có nguồn | Quyết định |
|-------|-----|----------------------|-------------------|------------|
| Pixabay video | `PIXABAY_API_KEY` (đã có) | Pixabay Content License; credits đã ghi | 100 request / 60 giây; bắt buộc cache 24 giờ; không tải hàng loạt (tài liệu Pixabay API, đọc 2026-11-28) | Giữ (GĐ 1) |
| Pexels video | `PEXELS_API_KEY` (tuỳ chọn, `.env.example`) | Pexels License | **Chưa rõ** (trang tài liệu dựng bằng JS, tải tự động không đọc được) | Giữ (GĐ 1), khuyến khích đặt key |
| Wikimedia Commons ảnh | Không cần | CC0 / PD / CC BY / CC BY-SA; ảnh CC BY phải có ghi công trên khung (H-7) và bình luận ghim | Chưa rõ | Giữ (GĐ 1). Tiêu đề kiểu "Pho bo Hanoi.jpg" đi qua cùng bộ lọc |
| Ảnh Pexels (photo) | như Pexels | Pexels License | chưa rõ | GĐ 3: thêm khi Studio chọn ứng viên, ảnh thường lớn hơn 1280 px |
| Unsplash API | Cần đăng ký | Unsplash License | Chế độ demo: 50 request/giờ. Tài liệu bắt buộc **hotlink** URL ảnh trong app (unsplash.com/documentation, đọc 2026-11-28) | **Không**: video cần tải ảnh về và ghép vào khung, không thể hotlink |
| Openverse | Chưa rõ | Nhiều loại CC (phải loại NC/ND) | **Chưa rõ**: `api.openverse.org` trả 403 khi tải tự động 2026-11-28 | **Không** ở DR này. Wikimedia đã phủ phần ảnh CC. Xét lại nếu GĐ 1 thiếu hình |

### 4.5 Studio

**GĐ 1 (nhỏ, chỉ cho thư mục du lịch đã dựng, không có `stage`)**:
- `studio.py _upload_image`: bỏ lệnh chặn du lịch ở dòng 677–678 cho `target=scene`. Cần `0 ≤ index < len(segments)`, cảnh không phải `outro`, và `segments[index].ai_ok` là true (Studio chỉ dùng để báo lỗi sớm; `travel.py` vẫn kiểm lại, C-0015-5). Lưu thành `canh_{index+1}.<ext>`, đặt `needs_render`.
- Thêm `DELETE /videos/{f}/image?target=scene&index=N` (cần `X-Studio: 1`, `_job_lock`, chỉ cho thư mục du lịch). Endpoint xoá `canh_{N+1}.*` và đặt `needs_render`, phục vụ nút **"Bỏ ảnh này, dùng lại hình tự tìm"**.
- `SegmentEdit` của du lịch nhận thêm `subject` (list 1–3 chuỗi, mỗi chuỗi ≤ 3 từ, chỉ chữ/số/khoảng trắng/gạch nối; `travel.py` kiểm lại theo C-0015-1).
- `studio.html travelSceneMarkup`: mỗi cảnh hiện hình hiện tại trong khung **9:16 đã cắt** như trên video (CSS `object-fit: cover`), ngay cạnh là câu trích của dữ kiện cảnh đó. Thêm chip "Thiếu hình" khi có `media_flag`, ô "Chủ đề hình", nút "Chép gợi ý tạo ảnh", ô "Tải ảnh AI cho cảnh này" kèm câu "Chỉ tải ảnh bạn tự tạo bằng Gemini. Không tải ảnh lấy trên mạng (bản quyền)." và nút "Bỏ ảnh này". Cảnh `ai_ok = false` không có ô tải ảnh, hiện lý do và thao tác như § 4.3. Câu chặn Duyệt ở dòng 1480 viết riêng cho du lịch: "Còn cảnh chưa có hình. Bấm Chép gợi ý, tạo ảnh trong Gemini, tải lên rồi bấm Dựng lại video." (câu "ảnh nhân vật" hiện tại sai với video du lịch).
- `studio_travel.travel_detail`: thêm `subject`, `image_prompt`, `ai_ok`, `media_flag`, tên ảnh của cảnh (dùng `SERVED_FILE` đã có cho `canh_N`), danh sách từ đã thay cách đọc (§ 4.6).
- Nhãn "Cần ảnh" vẫn dựa vào `prompts.txt` (`_label` không đổi), vì `travel.py` ghi **mọi** cảnh thiếu vào file này (Q3).

**GĐ 3 (bước Soạn bố cục cho du lịch, DR-0014 phần du lịch + Q9)**:
- Làm phần du lịch DR-0014 đã duyệt (tạo từ Studio, dừng sau `write_and_check` ở `script_review`, luật bố cục du lịch trong `layout_rules.py`, thêm `bridge`/`teaser` của GĐ 2).
- Trong cùng bước (C-0015-9): sau `write_and_check`, `travel.py` chạy tìm stock ($0) và lưu ≤ 6 ứng viên mỗi cảnh vào `segments[i].candidates`, ảnh xem trước nhỏ ở `_cand_<sid>_<k>.jpg`. Tải qua `download_media` nên được kiểm host CDN; tên bắt đầu `_` nên Drive bỏ qua (C-0014-4). Mỗi cảnh hiện lưới ứng viên kèm nguồn và giấy phép (tài liệu Pixabay API yêu cầu ghi nguồn khi hiện kết quả tìm). Người vận hành bấm chọn một ứng viên (Studio ghi `segments[i].pick`), hoặc bấm "Tìm thêm hình" (`demo.py --rematch DIR --scenes <sid>` theo DR-0011, $0), hoặc tải ảnh AI.
- "Dựng video theo bố cục này" (`--continue`): cảnh nào chưa có hình thì thoát mã **9** với câu "Cảnh N chưa có hình: chọn một ảnh gợi ý, bấm Tìm thêm hình, hoặc tải ảnh AI". Không có mã mới.
- Đổi chỗ/xoá cảnh theo C-0014-1: `canh_{i+1}` thuộc cảnh `i`, việc đổi tên do `travel.py` làm theo nhật ký `_rename_plan.json`.

### 4.6 Kiểm cách đọc tên món, địa danh (Q7)

- `vn.json → pronunciations.en` hiện có `"Pho"/"Phở": "fuh"`. Video phở cũ đã đọc qua mapping này. Phiên #46 cho Whisper chép ra "Fa", nhưng đó chỉ là tín hiệu (C-0004-3), chưa chứng minh máy đọc sai.
- GĐ 1: (a) Dev thêm "Phở Bắc", "Pho Bac", "Phở Nam", "Pho Nam", "Sai Gon", "Ho Chi Minh City", "Bắc", "Nam" với cách đọc **do người dùng chốt sau khi nghe** (Q-2). Không tự đoán thêm chuỗi khác cho "pho". (b) `post.txt` có mục "Nghe kiểm cách đọc", liệt kê từng từ đã thay, ví dụ `Pho → fuh (cảnh 1, 2, 3)`. Studio hiện cùng danh sách dưới phần Lời đọc. Hàm `respelled_words(script, snap)` dùng chung logic `apply_pronunciations`. (c) Thêm vào checklist duyệt của hướng dẫn vận hành: nghe đúng các chỗ đó. Sai thì báo để sửa `pronunciations` (hoặc dùng `/bug`).
- Thử nhanh không tốn tiền: `edge-tts` (miễn phí) đọc lần lượt 3–4 cách viết ("fuh", "fuh?", "phuh", "pho") cùng giọng `en-US` của hồ sơ ra file mẫu cho người dùng nghe và chọn (việc #3 trong § 6).

### 4.7 Kịch bản câu chuyện (GĐ 2, từ DR-0010)

- Chữ trên màn hình của hook lấy từ series (`hook_text`, vd "Northern vs Southern pho?"), không dùng luật cắt câu hỏi của H-5. GĐ 1 giữ H-5: câu hỏi phở có 9 từ nên hiện nguyên câu.
- Nhịp: hook (câu hỏi nguyên văn + 1 câu `bridge` "Planning a trip to Vietnam? Here's the catch.") → a (phở Bắc: `bridge` + `answer` theo dữ kiện) → b (phở Nam: như a) → `teaser` ("Next time: where to try it in Hanoi. Follow so you don't miss it.") kèm dòng nguồn + tháng năm. Series `pho-north-south.json` cho `hook_text`, `next_teaser`, `subtitles_vi=false`, `outro=false`.
- `write_script` bỏ câu cấm chung "No ... remark". Thay bằng luật theo loại cảnh: `answer` chỉ nói điều dữ kiện nói (C-0008-1 giữ). `bridge`/`teaser` không mang dữ kiện: ≤ 12 từ, không chữ số, không so sánh/xếp hạng/khen, tên riêng chỉ thuộc điểm đến/series (C-0010-4 giữ). `MAX_SENTENCE_WORDS` = 15 giữ cho `answer`. Câu dài ngắn xen kẽ, dạng rút gọn, nói với "you" (§ 6.4 DR-0010).
- **Độ dài theo dữ kiện**: mục tiêu ≥ 2 dữ kiện cho mỗi nhịp a/b (tối đa `MAX_FACTS`). Chỉ có 2 dữ kiện thì video khoảng 20–30 s (hook + bridge + 2 answer + teaser), **không độn**, và không kỳ vọng 30 s. Muốn dài hơn thì người vận hành thêm URL nguồn hợp lệ (`source_urls`, các nguồn tier 1/2 trong `vn.json`) hoặc `facts_manual`. Ngoài 30–60 s chỉ cảnh báo; dài quá 60 s thì cảnh báo vì vượt T11.
- Có thể dùng chung một ảnh cho nhiều cảnh trong cùng nhịp, mỗi cảnh cắt một khung khác nhau, để giảm số ảnh AI. Chỉ làm khi Q-5 chọn cách này; nếu làm thì nới C-0015-3 trong phạm vi một nhịp.
- Dissolve 3 ranh giới nhịp, kiểm tổng khung (C-0010-7), edge-tts cải tiến, phụ đề EN theo cụm: theo DR-0010 § 6.3–6.6.

### 4.8 Luồng

```
GĐ 1  demo.py --travel --sheet
 research → write_and_check (Groq: + subject, image_prompt) → build_media (truy vấn theo subject, lọc khớp)
   ├ cảnh có stock khớp → clip_/img_
   └ cảnh không có → media_flag=missing, thẻ "Thiếu hình", prompts.txt (cảnh ai_ok) ── Sheet needs_images
 → voice (edge) → render → Studio "Cần ảnh" → tải canh_N (Gemini app) → Dựng lại (--render-only nhận canh_N)
 → hết cảnh thiếu: prompts.txt bị xoá → "Chờ duyệt đăng" → --approve (post.txt: nhãn AI + nghe kiểm cách đọc)

GĐ 3  Studio "+ Tạo video mới" → Du lịch (DR-0014) → write_and_check → tìm ứng viên ($0) → stage=script_review
 → Soạn bố cục: lời + dữ kiện + hình từng cảnh (chọn / Tìm thêm / tải AI) → --continue (thiếu hình → mã 9)
 → giọng → dựng → Chờ duyệt đăng
```

---

### 4.9 Xác nhận hình từng cảnh (GĐ 1b, người dùng chốt 2026-11-29: "#47 thêm xác nhận hình")

**Vì sao**: vòng kiểm 2 trên video thật (tester `test47-r2.md`, marketing `marketing47.md`) cho thấy khớp tên file không chứng minh được nội dung ảnh. Trong 8 ảnh stock có 4 ảnh sai: ly cà phê thay bánh mì, túi lộ tên quán kèm số điện thoại, 2 ảnh phố đêm thay phở (có băng rôn chính trị). Dù vậy video bánh mì vẫn vào thẳng "Chờ duyệt đăng". Người duyệt phải là cửa chốt có ghi lại, không chỉ là một dòng trong checklist.

**Quyết định**: mọi cảnh có hình (stock lẫn ảnh AI) phải được người vận hành bấm "Dùng hình này" trên Studio thì video mới duyệt được. Cảnh hình sai thì bấm "Hình sai, đổi hình khác": máy lấy ứng viên kế tiếp ($0), hết ứng viên thì cảnh thành "Thiếu hình". Làm ngay sau GĐ 1, trước GĐ 2 và trước video đầu tiên được đăng.

**Màn hình (Studio, mỗi cảnh trừ outro)**:
- Một hình lớn đúng khung 9:16 như trên video. Clip chạy không tiếng, lặp lại; bấm vào thì xem to. Bên cạnh: "Hình phải cho thấy: <phụ đề Việt của cảnh>" và câu trích dữ kiện.
- Ba câu hỏi ngay trên khung: "Món được nói tới có phải thứ chính trong hình không? Có tên quán, số điện thoại hay chữ lạ không? Có nhìn rõ mặt ai không?"
- Hai nút: **"Dùng hình này"**. Với stock là **"Hình sai, đổi hình khác"**; với ảnh AI là nút đã có **"Bỏ ảnh này"**. Hết ứng viên mà cảnh được dùng AI thì hiện ô tải ảnh AI như GĐ 1; cảnh không được dùng AI thì hiện câu thao tác "đổi Chủ đề hình" (§ 4.3).
- Outro không có nút: outro dùng lại hình hook (C-0015-3), nên xác nhận hook là xác nhận cả outro.
- Còn cảnh chưa xác nhận (và không còn cảnh thiếu) thì nhãn là **"Cần xem hình"** (mới, `needs_check`), không phải "Chờ duyệt đăng". Nút Duyệt bị khoá, câu chặn là "Còn cảnh N chưa xác nhận hình. Xem từng hình rồi bấm Dùng hình này hoặc Hình sai, đổi hình khác."

**Bảng quyết định thiết kế**

| Chủ đề | Chốt |
|--------|------|
| Lưu ở đâu, gắn với file nào | `script.json → segments[i].visual_ok = {"file": "<tên file media của cảnh>", "sha256": "<băm file trên đĩa>", "at": "<giờ ISO>"}`. `studio.py` tự tính `sha256` từ file trong thư mục video, không nhận từ trình duyệt. Xác nhận chỉ có hiệu lực khi `file` và `sha256` trùng với file media **hiện tại** của cảnh (`media[seg.media].file`). Hình đổi (stock mới, tải/bỏ ảnh AI, đổi Chủ đề hình) thì tự hết hiệu lực, phải xác nhận lại. Không cần code xoá cờ |
| Khi nào bấm được "Dùng hình này" | Khi video không `needs_render`, không có job đang chạy, cảnh có media. Ngược lại API trả 409 kèm câu "Hãy bấm Dựng lại video trước, rồi xem hình" |
| Outro | Không có `visual_ok` riêng. `--approve` coi outro đạt khi `media` của outro trùng `media` của hook và hook đạt |
| "Đổi hình khác" chạy ở đâu (C-0001-2) | Studio chỉ ghi JSON: thêm `[provider, id]` của stock hiện tại vào `script.json → rejected_media` (danh sách cấp video), đặt `needs_render`, rồi chạy subprocess **`demo.py --render-only DIR`** có sẵn (một job một lúc). `travel.build_media` bỏ cảnh có stock nằm trong `rejected_media`, tìm ứng viên kế tiếp (cache 24 giờ nên thường không gọi mạng lại), tải bằng `download_media`, dựng. Studio không tải mạng, không ghi `media[]` |
| Hình đã loại | `rejected_media` chỉ được thêm, không được bớt, trong suốt đời thư mục. Mục đã loại không bao giờ được chọn lại cho **bất kỳ** cảnh nào của video đó (gộp vào tập `used` của `_find_stock`), kể cả khi đổi Chủ đề hình hay dựng lại. Studio kiểm dạng mục: `provider` thuộc pixabay/pexels/wikimedia, `id` khớp `^[A-Za-z0-9_-]{1,40}$`, tối đa 200 mục |
| Ảnh AI | Cũng phải "Dùng hình này" (AI vẽ sai được, R-1). "Bỏ ảnh này" xoá `canh_N` như GĐ 1, không ghi vào `rejected_media` |
| Sheet / status | Không thêm status Sheet mới. Còn cảnh thiếu thì vẫn `needs_images`; đủ hình nhưng chưa xác nhận thì Sheet `review`, Studio hiện nhãn "Cần xem hình". Nhãn đọc từ `script.json` (`studio_travel`), không cần file mới |
| `--approve` | Thứ tự kiểm: chưa dựng (4) → còn cảnh thiếu (4) → **còn cảnh chưa xác nhận hoặc xác nhận không khớp file (4)**, câu tiếng Việt liệt kê cảnh → kiểm dữ kiện (5) → quá hạn (6). Không thêm mã thoát |
| CLI không có Studio | **Không có đường xác nhận bằng CLI**, vì người xem hình là mục đích của bước này. `--skip-approval` và `APPROVAL_MODE=terminal` (`_approve_now`) với video du lịch bị `approve` từ chối (4), dòng Sheet về `review`, log ghi "Mở Studio để xem và xác nhận hình từng cảnh". Hành vi `_approve_now` khi bị từ chối giữ nguyên như hiện nay |
| Thư mục travel cũ (không có `subject`, vd `20261118_083204_…` phở cối xay gió) | `--render-only` vẫn chạy (D-19 giữ). `--approve` từ chối (4): "Video này tạo bằng bản cũ, hình chưa được kiểm. Tạo lại video từ Sheet." Studio hiện nhãn "Chỉ xem lại" cho nút Duyệt. Lý do: video cũ có hình sai, MKTG kết luận không đăng |
| Video sản phẩm, chủ đề, bài tập | Không đổi |
| Đường dẫn thư mục video | Code không ghép cứng `storage/videos`. Dùng thư mục video đã được truyền vào và gốc thư mục mà Studio đang dùng (`_videos_root`; nhánh khác sẽ đổi sang `video_paths.py`) |

**Chia việc nhỏ nhất** (3 nhóm không sửa chung file):

| # | Nhóm | File | Việc |
|---|------|------|------|
| X-1 | Dev A | `travel.py` | `rejected_media` vào tập `used` của `_find_stock`; `build_media` bỏ `stock` đã giữ của cảnh nếu nằm trong `rejected_media`; hàm `unconfirmed_scenes(script, d)` (so `file` + `sha256` với file hiện tại, outro theo hook); `approve` thêm hai lần kiểm (chưa xác nhận, thư mục cũ) |
| X-2 | Dev B | `backend/app/api/studio.py`, `studio_travel.py` | `POST /videos/{f}/visual {index, action: "ok" \| "reject"}` (`X-Studio: 1`, `_job_lock`, 409 khi `needs_render`/job/`stage`, 400 cho outro hoặc ảnh AI + `reject`). `ok` → ghi `visual_ok` (studio tự băm). `reject` → ghi `rejected_media`, đặt `needs_render`, chạy job `--render-only`. Nhãn `needs_check`, cờ `visual_ok`/`needs_check` của từng cảnh trong `travel_detail` (cùng hàm so khớp như X-1, viết lại trong `studio_travel`, không import `travel.py`). Thêm `clip_\d+\.mp4` vào danh sách file được phục vụ (chỉ GET) |
| X-3 | Dev B | `backend/app/web/studio.html` | Khung "Xem hình" như trên, nhãn "Cần xem hình", câu khoá Duyệt; giữ được trên màn hình 390 px (hình rộng hết khung, bấm để phóng to) |
| X-4 | BA | Hướng dẫn vận hành § 4c, spec travel, `TODO.md` | Ba câu hỏi, hai nút, nhãn mới |

**Bảng quyết định (kiểm được)**

| # | Loại | Điều kiện | Kết quả mong đợi | Cách kiểm |
|---|------|-----------|------------------|-----------|
| D-28 | Bình thường | Đủ hình, chưa xác nhận | Studio nhãn "Cần xem hình", Duyệt khoá; `--approve` mã 4, log liệt kê cảnh; Sheet `review` | Bản sao + TestClient |
| D-29 | Bình thường | "Dùng hình này" cho mọi cảnh (trừ outro) | `visual_ok` có `file` + `sha256` đúng file trên đĩa; nhãn "Chờ duyệt đăng"; `--approve` chạy qua bước này | TestClient + `shasum` |
| D-30 | Bình thường | "Hình sai, đổi hình khác" ở cảnh 2 (stock id X) | `rejected_media` có X; job `--render-only` chạy; cảnh 2 có stock khác X hoặc "Thiếu hình"; `visual_ok` cũ của cảnh 2 hết hiệu lực; cảnh khác giữ nguyên xác nhận | Searcher giả, đọc `script.json` |
| D-31 | Biên | Đổi hình 2 lần liền, sau đó đổi Chủ đề hình rồi dựng lại | X và Y không bao giờ xuất hiện lại ở cảnh nào | Searcher giả trả lại X, Y đầu danh sách |
| D-32 | Biên | Hết ứng viên sau khi đổi | Cảnh "Thiếu hình", có trong `prompts.txt`, nhãn "Cần ảnh"; cảnh `ai_ok` có ô tải ảnh AI | Bản sao |
| D-33 | Bình thường | Hook xác nhận, outro dùng hình hook | Outro không có nút; `--approve` không đòi xác nhận outro | Bản sao |
| D-34 | Lỗi | Xác nhận rồi thay file (tải ảnh AI mới cùng tên `canh_2.png`, hoặc sửa tay `sha256`/`file` trong `script.json`) | Xác nhận không còn hiệu lực; `--approve` mã 4 | Bản sao |
| D-35 | Lỗi | `POST /visual` khi `needs_render`, khi đang có job, thiếu `X-Studio`, `index` = outro, `reject` trên ảnh AI | 409 / 409 / 403 / 400 / 400, không ghi gì | TestClient |
| D-36 | Lỗi (bảo mật) | Sửa tay `rejected_media` có mục lạ (`provider` "x", `id` "../a") | Studio từ chối khi ghi; `travel.py` bỏ qua mục sai dạng, không lỗi | Hàm kiểm |
| D-37 | Lỗi | `--travel --sheet --skip-approval` với video mới | Không duyệt; Sheet `review`; log "Mở Studio để xem và xác nhận hình" | Bản sao, Sheet giả |
| D-38 | Hồi quy | Thư mục phở cũ: `--render-only`, rồi `--approve` | Dựng được; duyệt bị từ chối mã 4 với câu "bản cũ" | Bản sao |
| D-39 | Hồi quy | Video sản phẩm/chủ đề: `--approve`, Studio Duyệt | Không đổi | Bản sao |
| D-40 | Bình thường | Ảnh AI đã tải, dựng lại, "Dùng hình này" | Xác nhận như stock; "Bỏ ảnh này" làm mất xác nhận | TestClient |

**E2E**

| # | Kịch bản | Mong đợi |
|---|----------|----------|
| V-6 | Video bánh mì vòng 2 (cảnh 1 ly cà phê, cảnh 2 lộ tên quán): trên Studio bấm "Hình sai" ở 2 cảnh đó, xác nhận cảnh 3, rồi xác nhận các cảnh mới | Không ảnh cũ nào quay lại; đủ xác nhận mới duyệt được; MKTG chấm T5, T6 không "Không đạt" |
| V-7 | Người vận hành (không code) làm V-6 trên điện thoại 390 px | Làm được không cần lệnh; MKTG chế độ 2 xác nhận |

### 4.10 Cách đọc tên món (cập nhật 2026-11-29)

Người dùng đã nghe 4 file mẫu: **giữ "fuh"** (mẫu 1). Mẫu 2 cũng được; mẫu 3 và 4 sai. Vậy `"Pho"/"Phở": "fuh"` giữ nguyên, Q-2 đã xong. "Phở Bắc", "Phở Nam" và "Bắc", "Nam" **chưa thử**. Dev tạo mẫu edge-tts cho hai cụm này như việc #3 ($0) để người dùng nghe trước khi thêm vào `pronunciations`. Chưa nghe thì không thêm.

## 5. Các phương án

| Chủ đề | Phương án | Chọn | Lý do |
|--------|-----------|------|-------|
| Nguồn hình | **A. Stock có kiểm khớp theo `subject` + ảnh AI tự tạo (Gemini app) cho cảnh được phép, thiếu thì dừng** | ⭐ | Đúng yêu cầu người dùng; $0; tận dụng `IMAGE_PROVIDER=manual` và nhãn "Cần ảnh" đã có |
| | B. Chỉ siết lọc stock | — | Stock không phân biệt phở Bắc/Nam; ít clip phở (số lượng thật **chưa rõ**, Dev đo bằng 1 lần tìm) |
| | C. Ảnh AI qua Gemini API (tự động) | — | Cần billing: $0.0336–0.039/ảnh (§ 4.3), free tier "Not available". Để sau khi có doanh thu (`TODO.md` mục billing) |
| | D. Thư viện cảnh tự quay (DR-0010) | — | Người dùng không quay được |
| | E. Video AI (Veo/Kling) | — | Trả phí (DR-0010 § 3.3, `CLAUDE.md`), trái P02 |
| Khi thiếu hình | **A. Dựng với thẻ "Thiếu hình", khoá Duyệt (`needs_images`)** ở GĐ 1; mã 9 trong bước bố cục ở GĐ 3 | ⭐ | Studio hiện thư mục để tải ảnh mà không cần sửa `_folders`. Không có mã thoát mới |
| | B. Dừng trước TTS, không tạo video (mã 8) | — | Studio GĐ 1 không liệt kê thư mục chưa có `video.mp4` và chưa có `stage`, người vận hành không tải ảnh được |
| | C. Lấy clip gần đúng nhất | — | Đúng là lỗi đang muốn sửa |
| Chọn hình trên Studio | **A. Gộp vào bước Soạn bố cục DR-0014 (một màn hình)** | ⭐ | Người vận hành sửa lời và hình cùng lúc; dùng lại `--continue`, `--rematch`, mã 9 |
| | B. Cổng `media_review` riêng sau bước bố cục (DR-0011 nguyên bản) | — | Hai màn hình, hai lần bấm; sửa lời ở bước 1 làm đổi `subject` thì lại phải tìm hình |
| Kiểm ảnh tự tìm (GĐ 1b, § 4.9) | **A. Người vận hành xác nhận từng hình + nút "Hình sai, đổi hình khác"** | ⭐ (người dùng chốt 2026-11-29) | Lát nhỏ nhất đủ chặn ảnh sai; dùng lại `--render-only`, mã 4 |
| | B. Chỉ thêm câu nhắc trong hộp Duyệt | — | Dễ bấm cho qua, không có lối ra khi ảnh sai (MKTG) |
| | C. Làm luôn GĐ 3 trước GĐ 2 | — | Phải viết luật bố cục du lịch hai lần |
| | D. Chỉ dùng ảnh AI cho món ăn | — | Ảnh AI cũng sai được; bỏ mất ảnh thật đúng (bún chả 3/3); thêm việc tạo ảnh |
| | E. Lọc tên quán theo chữ trong tên file | — | Bớt được vài ca, không chứng minh được ảnh đúng |
| Thứ tự GĐ 2 / GĐ 3 | **A. GĐ 2 (kịch bản) trước GĐ 3 (Studio)** | ⭐ (Q-3) | GĐ 2 chỉ sửa `travel.py` và hồ sơ; GĐ 3 cần các loại cảnh `bridge`/`teaser` của GĐ 2 để viết luật bố cục một lần |
| | B. GĐ 3 trước | — | Luật bố cục du lịch phải viết lại khi thêm loại cảnh |

---

## 6. Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | DR này; trả lời câu hỏi mở | BA, người dùng | Issue #47 | DR đã duyệt | `docs/decision-records/` |
| 2 | Soát DR: lọc khớp, `ai_media_problem`, mở upload Studio cho du lịch (bề mặt ghi file), ảnh xem trước GĐ 3 | Tech Lead | DR | Góp ý | — |
| 3 | Tạo 4 file mẫu đọc "pho" bằng edge-tts (giọng hồ sơ `en-us`) cho người dùng nghe | Dev | § 4.6 | `storage/review-frames/pronounce/*.mp3` (gitignored) | — |
| 4 | **GĐ 1, nhóm A** (`travel.py`, hồ sơ `content/travel/`): Q1–Q7b, `subject_match`, `compare`/`ai_first`, dò nơi theo khoá + giá trị, `ai_media_problem`, gán hình mỗi lần dựng (§ 4.1), bỏ `raise` cảnh đầu, thẻ "Thiếu hình", `prompts.txt` cho mọi cảnh thiếu, `needs_images` + C-0015-11, `--approve` mã 4 khi thiếu, `outro_line`, `post.txt`, `credits.txt`, nhãn "AI-generated image" | Dev | § 4.1–4.4, 4.6 | Code | root, `content/travel/` |
| 5 | **GĐ 1, nhóm B** (không sửa chung file với nhóm A): `studio.py _upload_image` + `DELETE /image` cho du lịch, `SegmentEdit.subject`, `studio_travel.travel_detail`, `studio.html travelSceneMarkup` (khung 9:16, quote, Chủ đề hình, Bỏ ảnh này, câu chặn Duyệt) | Dev | § 4.5 GĐ 1 | Code | `backend/app/` |
| 6 | Soát diff GĐ 1 theo C-0015-x, C-0001-2/3, C-0002-3, hồi quy | Reviewer + Tech Lead | Diff | Ghi chú | — |
| 7 | Bảng D-1…D-20 trên bản sao (edge-tts, searcher giả, không Gemini/Drive/Sheet/TikTok thật) | Tester | § 9 | Báo cáo nguyên văn | thư mục tạm |
| 8 | E2E V-1 (video phở mới, người dùng tạo ảnh AI thật trong Gemini app) | Người dùng + Tester | GĐ 1 | Video | `storage/videos/` |
| 9 | Review video phở, kiểm Studio dễ dùng | MKTG | V-1 | `marketing-review.md` | — |
| 10 | **GĐ 2** (`travel.py`, series JSON, hồ sơ): § 4.7 | Dev | DR-0010 § 5–6 phần giữ | Code | root, `content/travel/` |
| 11 | **GĐ 3** (`travel.py`, `layout_rules.py`, `demo.py` hunk nhỏ, `studio.py`, `studio_travel.py`, `studio.html`): DR-0014 phần du lịch + Q9 | Dev (2 nhóm như DR-0014) | DR-0014 § 4, § 4.5 | Code | — |
| 12 | Cập nhật SSoT (§ 8), điền Kết quả | BA | Báo cáo Tester | Docs | — |

Mỗi giai đoạn một PR, cùng issue #47, đều qua reviewer + tester. Nếu người điều phối muốn tách thì GĐ 2 và GĐ 3 có thể thành issue con. Trước GĐ 3 chạy `branch_observer report --fetch` vì DR-0014 phần du lịch đụng `studio.py`/`studio.html`.

---

## 7. Ràng buộc mới

| Mã | Nội dung | Lý do | Phạm vi | Điều kiện gỡ |
|----|----------|-------|---------|--------------|
| C-0015-1 | Truy vấn tìm stock chỉ được ghép từ `segments[i].subject` (đã kiểm: 1–3 cụm, mỗi cụm ≤ 3 từ, chỉ chữ/số/khoảng trắng/gạch nối) và tên nơi của hồ sơ. Không có truy vấn chỉ gồm tên nước/điểm đến | Truy vấn "vietnam" là nguồn gốc hình lạc đề | `travel.py` | — |
| C-0015-2 | Stock chỉ được dùng khi qua `subject_match` (≥ 1 `subject` khớp nguyên cụm) cùng các kiểm D-8, C-0002-3, `deny_tags`, R-4/`local_subjects` | Hình phải đúng nội dung cảnh | `travel.py` | Khi có kiểm bằng hình ảnh (DR mới) |
| C-0015-3 | Không cảnh nào dùng hình của cảnh khác, trừ outro: mỗi lần dựng, outro được gán lại hình **hiện tại** của hook (lời outro không nói về hình). Thiếu → `media_flag: "missing"`, ghi vào `prompts.txt`, Sheet `needs_images`, không duyệt được (mã 4; trong bước bố cục: mã 9). Thiếu hình không bao giờ làm xoá thư mục | Không lấy bừa, không mất việc | `travel.py` | Q-5 (dùng chung trong một nhịp, GĐ 2) |
| C-0015-4 | Ảnh AI chỉ dùng ở cảnh `ai_ok` theo § 4.3, luật **chỉ xét `subject`** (cấm khi `subject` thuộc `ai_forbidden_subjects`, gồm mọi khoá và giá trị của `places`). Không bao giờ dùng cho địa danh/công trình có thật, quán/thương hiệu có tên, người thật, giấy tờ/biển báo/bản đồ, trụ cột `ai_images = false` | Ảnh AI trông như thật dễ làm người xem hiểu sai | `travel.py`, hồ sơ, `studio.py` (chỉ báo sớm) | — |
| C-0015-5 | `ai_ok` do `travel.py` tính lại từ hồ sơ (`profile_snapshot`) mỗi lần dựng. `render` từ chối `canh_N` của cảnh không `ai_ok`, dù `script.json` ghi gì | Không tin dữ liệu Studio/trình duyệt ghi | `travel.py` | — |
| C-0015-6 | Mọi cảnh có ảnh AI (kể cả outro dùng lại ảnh AI của hook) hiện nhãn `labels.ai_image` ("AI-generated image") trên khung, ở góc trên trái, ngoài vùng UI TikTok. `post.txt` có một dòng gộp: "Giọng đọc máy và ảnh AI ở cảnh …: BẮT BUỘC bật nhãn 'Nội dung do AI tạo'", liệt kê đủ các cảnh. `credits.txt` có dòng cho từng ảnh AI | Theo trang trợ giúp TikTok về nội dung AI (§ 1.4); người xem không bị lừa | `travel.py` | Khi người vận hành đã đọc nguyên văn trang TikTok, ghi URL + ngày, và có DR mới |
| C-0015-7 | Mục `media` có `provider: "ai"` chỉ đi qua `ai_media_problem` (tên `^canh_\d{1,3}\.(png\|jpg\|jpeg\|webp)$`, nằm ngay trong thư mục video, file có thật); không bao giờ vào `PROVIDER_DOMAIN`, `PROVIDER_CDN`, `download_media` | Mở rộng C-0002-3 mà không nới kiểm stock | `travel.py` | — |
| C-0015-8 | Kiểm số chỉ chạy trên phần `image_prompt` do Groq viết, **trước** khi ghép `ai_prompt_suffix`: không có chữ số nào nằm ngoài quote dữ kiện của cảnh (`numbers_missing`). Prompt yêu cầu Groq không ghi tỉ lệ khung hay kích thước. Sau khi kiểm, code luôn ghép `ai_prompt_suffix` của hồ sơ (vertical 9:16, no text, no logos, no signboards, no recognisable faces, no real landmark). Lý do làm vậy: "9:16" trong đuôi sẽ bị kiểm số coi là số lạ | Prompt không được thêm chi tiết bịa | `travel.py` | — |
| C-0015-9 | Video du lịch: hình từng cảnh được xem và chọn trong bước Soạn bố cục (`script_review`) của DR-0014; không có `stage: media_review` riêng. supersedes: DR-0011 (dòng "Du lịch" § 2 và D-8, D-9, D-10 phần travel về `media_review`) | Một màn hình cho người vận hành | `travel.py`, `studio.py` | — |
| C-0015-10 | `post.txt` và Studio liệt kê mọi từ đã thay cách đọc (`pronunciations`) kèm số cảnh | Edge-tts có thể đọc sai tên Việt; người nghe là cửa chốt | `travel.py`, `studio_travel.py` | — |
| C-0015-11 | `_set_sheet_status` của travel được đổi từ `needs_images` (thêm vào `only_from` ở `render_only` và `approve`), để dòng Sheet chuyển `needs_images → review → done`. Status người vận hành gõ tay vẫn không bị ghi đè | Dòng `needs_images` không bị kẹt | `travel.py` | — |
| C-0015-12 | Video du lịch chỉ duyệt được khi mọi cảnh (trừ outro, đi theo hook) có `visual_ok` với `file` và `sha256` trùng file media hiện tại của cảnh. Áp cho cả stock lẫn ảnh AI. Không đạt thì `--approve` mã 4 | Khớp tên file không chứng minh nội dung ảnh (vòng kiểm 2: 4/8 ảnh stock sai) | `travel.py`, `studio.py` | Khi có kiểm ảnh bằng máy đáng tin (DR mới) |
| C-0015-13 | `sha256` trong `visual_ok` do `studio.py` tính từ file trên đĩa, không nhận từ trình duyệt. "Đổi hình" chỉ ghi JSON (`rejected_media`, `needs_render`) rồi chạy `demo.py --render-only`; Studio không tải mạng, không ghi `media[]` | C-0001-2, chống giả xác nhận | `studio.py` | — |
| C-0015-14 | `rejected_media` chỉ thêm, không bớt; mục đã loại không bao giờ được chọn lại cho bất kỳ cảnh nào của video đó | Hình đã loại không quay lại | `travel.py`, `studio.py` | — |
| C-0015-15 | Không có đường bỏ qua xác nhận hình: `--skip-approval`, `APPROVAL_MODE=terminal`, CLI đều không xác nhận được. Thư mục travel không có `subject` (bản cũ) không duyệt được | Người xem hình là cửa chốt | `travel.py` | — |

**Ràng buộc cũ giữ nguyên**: C-0001-1/2/3, C-0002-1 (qua C-0008-1), C-0002-3 (stock), C-0002-4, C-0002-5 (mọi danh sách mới nằm trong hồ sơ, không trong code), C-0008-1, C-0008-2, C-0010-3, C-0010-4, C-0010-7 (từ GĐ 2), C-0014-1…12 (GĐ 3). DR-0008 quyết định 3 (edge-tts) giữ nguyên.

**supersedes**: DR-0010 C-0010-1, C-0010-2, C-0010-5, C-0010-6, C-0010-8, C-0010-10, C-0010-11, và phần `observe` của C-0010-4; C-0010-9 được siết thành C-0015-6. DR-0011: xem C-0015-9.

---

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Cập nhật | Xong |
|----------|----------|------|
| `docs/specs/architecture/capabilities/travel-content.md` | Thay "Kế hoạch v2 (DR-0010)" bằng DR-0015; `subject`, lọc khớp, ảnh AI, `needs_images`, luật cảnh dùng AI; GĐ 2: 4 nhịp; GĐ 3: Studio | ✅ GĐ 1 + § 4.9 (2026-11-30); GĐ 2, 3 khi làm |
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Tải ảnh AI cho cảnh du lịch; GĐ 3 hình trong Soạn bố cục | ✅ GĐ 1 + § 4.9; GĐ 3 khi làm |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Nhãn "Cần xem hình": ba câu hỏi, "Dùng hình này" / "Hình sai, đổi hình khác"; thêm `needs_images` vào bảng status. Video du lịch "Cần ảnh": bấm gì (Chép gợi ý → Gemini → Tải ảnh lên → Dựng lại); cảnh không dùng ảnh AI được; kiểm ảnh AI khớp dữ kiện; nghe kiểm cách đọc; bật nhãn AI khi đăng; không đăng bản GĐ 1 | ✅ § 4c (2026-11-30) |
| `.claude/CLAUDE.md` § Du lịch | Ảnh AI qua Studio, `needs_images` cho travel, Studio tải ảnh cảnh du lịch, xác nhận hình | ✅ |
| `.env.example` | Ghi chú `PEXELS_API_KEY` nên đặt (thêm ứng viên); không có biến mới | ✅ |
| `TODO.md` | DR-0010: bị DR-0015 thay phần hình, bỏ việc **[Bạn]** U5; dòng DR-0015 theo giai đoạn; **[Bạn]** đọc trang nhãn AI của TikTok, ghi URL + ngày | ✅ |
| `content/travel/destinations/vn.json`, `audiences/en-us.json`, `pillars.json`, `series/pho-north-south.json` (GĐ 2) | Khoá mới § 4.1, § 4.6 | ✅ GĐ 1 (Dev); `series/` ở GĐ 2 |
| `agent/commands/travel-review.md` | Không cần sửa: khung GĐ 2 (30–60 s) nằm trong T11 | — |

## 9. File thay đổi (cho Dev; BA không sửa code)

| File | GĐ | Thay đổi |
|------|----|----------|
| `travel.py` | 1 | `write_script` (`subject`, `image_prompt`), `build_script`, `_queries`, `candidate_ok` + `subject_match`, `build_media` (bỏ dùng lại hình, `media_flag`), `ai_ok`, `ai_media_problem`, `render`/`_render_scene` (thẻ "Thiếu hình", nhãn AI), `render_only` (nhận `canh_N`, cập nhật `prompts.txt`), `approve` (mã 4 khi thiếu), `write_post_kit`, `write_credits`, `respelled_words` |
| `content/travel/*.json` | 1 | Khoá mới |
| `backend/app/api/studio.py`, `studio_travel.py`, `backend/app/web/studio.html` | 1 | § 4.5 GĐ 1 |
| `travel.py`, `content/travel/series/` | 2 | § 4.7 |
| `travel.py`, `layout_rules.py`, `demo.py` (hunk nhỏ), `studio.py`, `studio_travel.py`, `studio.html` | 3 | DR-0014 phần du lịch + § 4.5 GĐ 3 |
| **Không đổi** | — | `app.html`, `api/creator.py`, `drive_upload.py` (`canh_*` của du lịch được tải lên Drive như video sản phẩm; `clip_`/`img_`/`_` vẫn bỏ qua), `exercise.py`, luồng sản phẩm/chủ đề |

---

## 10. Tiêu chí hoàn thành (DoD)

### 10.1 Bảng quyết định cho code (GĐ 1 trừ khi ghi khác)

Mọi kiểm chạy trên bản sao, searcher/downloader giả, edge-tts. Không gọi Gemini, Drive, Sheet, TikTok thật.

| # | Loại | Điều kiện đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|-------------------|------------------|-----------|
| D-1 | Bình thường | Cảnh `subject=["pho"]`; searcher trả clip A thẻ "pho, noodle soup, vietnam" và clip B thẻ "vietnam, windmill" | Chọn A; B bị loại; `media[].id` = A | Searcher giả, đọc `script.json` |
| D-2 | Bình thường | Truy vấn đã gửi cho searcher khi `subject=["pho","noodle soup"]`, câu hỏi không có tên nơi | Danh sách truy vấn = `["pho", "noodle soup"]` theo thứ tự; **không** có `"vietnam"` đứng một mình | Searcher giả ghi lại truy vấn |
| D-3 | Biên | Thẻ "Phở-bò, noodle-soups" (có dấu, gạch, số nhiều) với `subject=["pho","noodle soup"]` | Khớp cả hai | Gọi `subject_match` |
| D-4 | Biên | Thẻ "phone, saxophone" với `subject=["pho"]` | Không khớp | Gọi `subject_match` |
| D-5 | Biên | Clip thẻ "pho, noodle" không có thẻ nơi; `"pho"` có trong `local_subjects` | Đạt. Cùng clip với `subject=["noodle soup"]` (không thuộc `local_subjects`) thì bị loại | Hàm kiểm |
| D-6 | Bình thường | Tiêu đề Wikimedia "File:Pho bo Hanoi.jpg", không có thẻ, CC BY-SA 4.0 | Đạt; dòng `Photo: <tác giả>, CC BY-SA 4.0` trên khung; `post.txt` có bình luận ghim | Searcher giả + khung hình |
| D-7 | Lỗi | Không ứng viên nào khớp cho cảnh 2 (`ai_ok`) | Cảnh 2 có `media_flag: "missing"`, khung là thẻ "Thiếu hình cảnh 2"; `prompts.txt` có "Cảnh 2" với `image_prompt` + đuôi `ai_prompt_suffix`; log không có dòng "dùng lại clip"; Sheet `needs_images` | Bản sao, `grep` log, đọc `prompts.txt` |
| D-7b | Biên | Searcher trả rỗng cho **mọi** cảnh, kể cả cảnh 1 | Không `raise`; thư mục và `video.mp4` (toàn thẻ "Thiếu hình") còn; `prompts.txt` đủ mọi cảnh | Searcher giả trả `[]` |
| D-7c | Bình thường | Câu hỏi phở Bắc/Nam (hook `compare: true`) | Hook và 2 cảnh `answer` có `ai_first`, searcher **không** được gọi cho các cảnh này; `prompts.txt` có 3 cảnh; gợi ý của hook vẽ hai bát cạnh nhau | Searcher giả ghi lại truy vấn |
| D-7d | Bình thường | Dòng Sheet `needs_images`, tải đủ ảnh, `--render-only` rồi `--approve` | Sheet `needs_images → review → done` (C-0015-11) | Sheet giả |
| D-8 | Lỗi | Cảnh 3 không có ứng viên, cảnh 2 có clip | Cảnh 3 **không** dùng clip cảnh 2 (`segments[2].media` ≠ `segments[1].media`) | Đọc `script.json` |
| D-9 | Bình thường | Studio tải `canh_3.png` cho cảnh 2 (index 2, `ai_ok`) rồi Dựng lại | `--render-only` thành công; `media_problem` không bị gọi với mục `ai`; `media[]` có đúng một mục `provider: "ai"`, file `canh_3.png` (dựng lại lần 2 không sinh mục trùng); khung cảnh có nhãn "AI-generated image"; không còn cảnh thiếu → `prompts.txt` bị xoá, nhãn Studio "Chờ duyệt đăng" | TestClient + chạy `--render-only` 2 lần trên bản sao |
| D-9b | Bình thường | Tải `canh_1.png` cho hook, Dựng lại | Outro dùng `canh_1.png` và có nhãn AI; `post.txt` liệt kê cả cảnh hook và cảnh outro | Khung hình + đọc file |
| D-9c | Bình thường | "Bỏ ảnh này" ở cảnh 2 (`DELETE /image`) rồi Dựng lại | `canh_3.*` bị xoá; cảnh 2 tìm stock lại hoặc thành "Thiếu hình"; thiếu `X-Studio` → 403 | TestClient |
| D-10 | Bình thường | Tải ảnh cho cảnh **đã có** stock khớp | Ảnh tải lên thắng stock ở cảnh đó; clip cũ không còn được cảnh nào dùng | Đọc `script.json` |
| D-11 | Lỗi | Cảnh có `subject=["hoan kiem lake"]`, `["Hanoi"]` (giá trị của `places`), hoặc pillar `prep` | `ai_ok=false`; Studio `POST /image` trả 400 câu tiếng Việt; `prompts.txt` có cảnh đó kèm lý do + thao tác "Đổi Chủ đề hình…"; Studio hiện "Cần ảnh" (không phải "Chờ duyệt") | TestClient + hàm kiểm |
| D-11b | Biên | Lời "In Hanoi, pho has a clear broth", `subject=["pho"]`, pillar `food` | `ai_ok=true` (luật không xét lời) | Hàm kiểm |
| D-11c | Bình thường | Cảnh D-11 không có stock; sửa "Chủ đề hình" thành `["pho"]` trên Studio, Dựng lại | `ai_ok` tính lại = true, tìm stock lại; hết thiếu thì hết "Cần ảnh" | TestClient + bản sao |
| D-11d | Biên | Câu hỏi có "Saigon" / "Ho Chi Minh City" (giá trị, không phải khoá `places`) | `_queries` nhận ra nơi và thêm truy vấn `"<nơi> <subject>"` | Searcher giả |
| D-12 | Lỗi (bảo mật) | Sửa tay `script.json`: `ai_ok=true` cho cảnh cấm AI, đặt `canh_N.png` cho cảnh đó | `render`/`--render-only` từ chối, nêu cảnh; không ra `video.mp4` mới | Bản sao |
| D-13 | Lỗi (bảo mật) | Mục `media` `provider: "ai"` với `file: "../x.png"` hoặc `"clip_1.mp4"`; hoặc mục `ai` có `page` tới host lạ | `ai_media_problem` từ chối; `download_media` không bao giờ được gọi với `ai` | Hàm kiểm |
| D-14 | Lỗi | `--approve` khi còn cảnh `media_flag` / còn `prompts.txt` | Mã **4**, câu tiếng Việt nêu cảnh thiếu; không `post.txt`, không Drive | Bản sao |
| D-15 | Bình thường | `--approve` video có ảnh AI ở cảnh 2, 3 | `post.txt` có **một** dòng "Giọng đọc máy và ảnh AI ở cảnh 2, 3: BẮT BUỘC bật nhãn 'Nội dung do AI tạo'"; `credits.txt` có 2 dòng ảnh AI | Đọc file |
| D-15b | Bình thường | Video `food`, không có dữ kiện `tier1_categories` | Outro dùng `outro_line` của `food`, không có "Check the official site before you go". Video có dữ kiện visa thì vẫn có câu này (C-0002-4) | Script giả |
| D-16 | Bình thường | Lời có "pho", "Phở Nam", "Hanoi" | `post.txt` và `GET /videos/{f}` liệt kê `Pho → fuh (cảnh …)`, `Phở Nam → …`; chữ gửi TTS đã thay (`tts_text`); chữ trên màn hình không đổi | Đọc file + TestClient |
| D-17 | Lỗi | `image_prompt` do Groq viết có "3 herbs" không có trong quote của cảnh | `check_script` báo `[FACT_CHECK]`, viết lại 1 lần như luồng cũ | Script giả |
| D-17b | Biên | `image_prompt` hợp lệ, không có số; đuôi hồ sơ có "9:16" | Không `[FACT_CHECK]`; `prompts.txt` có đuôi "vertical 9:16" | Script giả |
| D-18 | Hồi quy | Stock thẻ "pho, ai generated" | Bị loại (D-8 DR-0002 giữ) | Hàm kiểm |
| D-19 | Hồi quy | Thư mục phở cũ `20261118_083204_…` (không có `subject`, `ai_ok`, `media_flag`) chạy `--render-only` trên bản sao | Dựng được như trước, không `KeyError`; Studio mở được, cảnh không có ô tải ảnh khi `ai_ok` không có (coi như false) | Bản sao |
| D-20 | Hồi quy | Video sản phẩm và chủ đề: tải ảnh cảnh story, `--render-only`, `--approve`; `POST /image` cho thư mục sản phẩm | Hành vi không đổi (cùng mã, cùng file) | Bản sao + TestClient |
| D-21 | GĐ 2 | Series phở, đủ 5 dữ kiện | Hook → a → b → teaser; `bridge`/`teaser` qua C-0010-4 (cả `strict=False`); tổng 30–60 s; tổng khung == Σ khung cảnh; ≤ 4 lệnh xfade | Script giả + đếm khung |
| D-22 | GĐ 2 (biên) | Chỉ có 2 dữ kiện | Hook + bridge + 2 answer + teaser, không cảnh `answer` nào thiếu `fact_ids`, log cảnh báo "ngắn hơn 30 s" | Script giả |
| D-23 | GĐ 2 (lỗi) | `bridge` có "best" / chữ số / "than" | `[FACT_CHECK]` | Script giả |
| D-24 | GĐ 3 | `--continue` khi cảnh 2 chưa có hình và chưa `pick` | Mã **9**, câu "Cảnh 2 chưa có hình…", 0 TTS, `stage` giữ | Bản sao |
| D-25 | GĐ 3 | Chọn ứng viên k=2 cho cảnh `s3` rồi `--continue` | Tải đúng ứng viên đó qua `download_media` (kiểm host); `_cand_*` không lên Drive | Searcher giả + Drive giả |
| D-26 | GĐ 3 | `--rematch DIR --scenes s3` | Ứng viên mới khác bộ cũ, cảnh khác không đổi, $0, 0 TTS | Searcher giả |
| D-27 | GĐ 3 (hồi quy) | Đổi chỗ cảnh có `canh_N` | Sau `--continue`, `canh_{i+1}` thuộc cảnh `i` (C-0014-1) | Bản sao |

### 10.2 E2E

| # | Kịch bản | Mong đợi |
|---|----------|----------|
| V-1 (GĐ 1, nghiệm thu nội bộ, **chưa đăng**) | Hàng Sheet phở Bắc/Nam mới, `demo.py --travel --sheet`; người dùng tạo ảnh trong Gemini app cho các cảnh "Thiếu hình", tải đủ lên Studio, bấm Dựng lại một lần | Mọi cảnh có hình đúng chủ đề; cảnh phở Bắc không có giá đỗ/rau thơm, đúng `f1` (không đồi, cối xay gió, gia súc); hook có hai bát; ảnh AI có nhãn; MKTG không "Chặn" về hình; người dùng ghi số ảnh đã tạo và thời gian làm |
| V-2 (GĐ 1) | Câu hỏi về địa danh (vd Hạ Long) không có stock khớp | Không dùng ảnh AI cho cảnh đó; Studio hiện lý do và thao tác "Đổi Chủ đề hình"; không có hình lạc đề |
| V-3 (GĐ 1) | Nghe video V-1 | Người dùng (người Hà Nội) xác nhận cách đọc "pho", "Phở Bắc/Nam"; ghi kết quả vào "Kết quả" |
| V-4 (GĐ 2, **video đăng đầu tiên**) | Video phở 4 nhịp | 30–60 s (T11), có câu chuyện; mọi câu `answer` có nguồn; MKTG review travel-review T1–T12 không "Chặn" |
| V-5 (GĐ 3) | Tạo video du lịch từ Studio → Soạn bố cục → chọn hình từng cảnh → dựng | Người vận hành làm được không cần lệnh; MKTG xác nhận dễ dùng |

### 10.3 Tài liệu

- [ ] § 8 đủ, đối chiếu tên nút/nhãn với `studio.html` thật.

### 10.4 Cổng chất lượng mỗi giai đoạn

- [ ] Reviewer 0 "Chặn"; Tech Lead 0 Bug mở (GĐ 1 và 3).
- [ ] Tester: mọi D của giai đoạn đạt, trích nguyên văn; D-19, D-20 (hồi quy) bắt buộc.
- [ ] `.venv/bin/python -c "import travel"` chạy được sau mỗi merge đụng `demo.py`/`exercise.py` (H-8).
- [ ] Không có ảnh/clip/`_cand_*` trong git.

---

## 11. Rủi ro và giả định

| # | Rủi ro / giả định | Ảnh hưởng | Cách xử lý |
|---|-------------------|-----------|------------|
| R-1 | Ảnh AI **hoặc stock** sai chi tiết so với dữ kiện (phở Bắc có giá đỗ, trái `f1`; stock "pho" chung cho cả hai cảnh Bắc/Nam) | Video sai thông tin | Câu hỏi so sánh dùng AI trước (§ 4.2 mục 6). Studio hiện quote cạnh mọi hình. Checklist duyệt "Hình khớp dữ kiện của cảnh (không thêm món/rau/chi tiết mà nguồn không nói)" áp cho cả stock. Mọi cảnh `ai_ok` có nút thay ảnh. Nhãn AI. MKTG review |
| R-1b | Groq ghi `subject` chung chung (vd "lake" thay "hoan kiem lake") nên lọt luật cấm AI | Ảnh AI một địa danh | Danh sách cấm có cả từ chung (lake, bay, temple…); người duyệt là chốt cuối |
| R-2 | Thẻ stock do người tải lên gán, có thể sai; `subject_match` chỉ chứng minh người tải *nói* là phở | Vẫn lọt hình sai, ít hơn | Người duyệt xem; GĐ 3 cho chọn trong nhiều ứng viên |
| R-3 | Stock phở ít, phần lớn cảnh phải dùng AI | Người vận hành tạo nhiều ảnh mỗi video (khoảng 3–6). Số thật **chưa đo** | V-1 ghi số ảnh và thời gian; đặt `PEXELS_API_KEY`; GĐ 3 thêm ảnh Pexels |
| R-4 | Giới hạn ảnh/ngày của Gemini app miễn phí và dấu mờ trên ảnh: **chưa rõ** | Có thể chậm, hoặc ảnh có dấu ở góc | Người dùng kiểm ở V-1; nếu có dấu mờ ở góc dưới phải thì phần đó nằm trong vùng UI TikTok (≥ 380 px đáy) |
| R-5 | Nguyên văn quy định nhãn AI của TikTok chưa đọc được | Gắn nhãn chưa đủ hoặc thừa | C-0015-6 luôn bật nhãn; việc **[Bạn]** ghi URL + ngày |
| R-6 | Dữ kiện có nguồn về phở ít (hiện 2) | GĐ 2 không đạt 60 s | Độ dài theo dữ kiện (§ 4.7); thêm `source_urls`/`facts_manual` |
| R-7 | Phần du lịch của DR-0014 và GĐ 3 đụng `studio.py`/`studio.html` | Xung đột merge | Chạy `branch_observer report --fetch`; GĐ 3 làm sau GĐ 1, GĐ 2 |
| R-8 | "fuh" là cách đọc đúng hay không vẫn chưa rõ (Whisper "Fa") | Người xem nghe tên món lạ | V-3, việc #3; người dùng chốt (Q-2) |
| A-1 | Video đầu vẫn là phở hai miền (người dùng chưa trả lời) | — | Q-1 |
| A-2 | Không có ảnh/video cũ tự có để dùng (người dùng chưa trả lời) | — | DR không làm đường nhập ảnh/clip có sẵn; nếu có thì DR riêng |
| A-3 | Người dùng có tài khoản Google, dùng được Gemini app (đã dùng tạo clip bài tập, theo ghi nhớ dự án) | — | — |

## 12. Chi phí (P02)

| Việc | Chạy bằng | $ / video | Lượt Gemini | Nguồn |
|------|-----------|-----------|-------------|-------|
| Trích dữ kiện + viết kịch bản (thêm `subject`, `image_prompt` trong cùng lượt) | Groq free | 0 | 0 | `CLAUDE.md`. Token thêm mỗi video: **chưa đo**, hạn mức free Groq **chưa rõ** (như DR-0010 R-7) |
| Tìm stock (Pixabay/Pexels/Wikimedia) | API free | 0 | 0 | Pixabay: 100 request/60 s, cache 24 h (tài liệu Pixabay) |
| Ảnh AI | Gemini app, người vận hành | 0 | **0** (không dùng API) | `CLAUDE.md`; giới hạn app **chưa rõ** |
| Giọng | edge-tts | 0 | 0 | DR-0008 |
| Dựng | FFmpeg máy nhà | 0 | 0 | — |
| **Tổng** | | **$0** | **0** | |
| (Không chọn) Gemini API ảnh | billing | $0.0336–0.039/ảnh | — | ai.google.dev pricing, 2026-11-28 |

Công sức người vận hành mỗi video: tạo và tải 0–6 ảnh AI, nghe kiểm cách đọc, duyệt. Thời gian **chưa đo** (ghi ở V-1).

## 13. Những gì KHÔNG làm

- Không gọi API tạo ảnh/video trả phí (Gemini image API, Veo, Kling), không bật billing.
- Không dùng Unsplash API, Openverse ở DR này (§ 4.4).
- Không nhập ảnh/clip người vận hành có sẵn (A-2), không thư viện cảnh quay.
- Không kiểm ảnh bằng mô hình thị giác (vision), không lấy ảnh từ Google/Instagram/TikTok/blog (C-0002-3).
- Không đổi `app.html`, scope TikTok, luồng sản phẩm/chủ đề.
- Không Gemini TTS cho travel (DR-0010b).
- Không làm công cụ kiểm thử travel (#46).

## 14. Câu hỏi mở cho người dùng

| # | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Video đầu vẫn là "phở Bắc và phở Nam" chứ? Bạn có ảnh/video phở sẵn trong máy không? | Có, vẫn là phở (dữ kiện vietnam.travel đã có). Không dùng ảnh có sẵn | **Đồng ý** (người dùng, 2026-11-28: "1. ok") |
| Q-2 | Sau khi nghe 4 file mẫu (việc #3), bạn chọn cách máy đọc "phở" nào? | Giữ "fuh" nếu nghe gần "phở"; nếu không thì chọn bản gần nhất | **Giữ "fuh"** (mẫu 1; mẫu 2 cũng được; 3, 4 sai), 2026-11-29. "Bắc"/"Nam" chưa thử (§ 4.10) |
| Q-7 | Video travel cũ tạo trước DR này (phở cối xay gió) có bị khoá Duyệt hẳn không? | Có khoá. Muốn đăng thì tạo lại từ Sheet | **Có khoá** (người dùng, 2026-11-29: "đồng ý cả 2. duyệt xác nhận hình") |
| Q-8 | Khi bấm "Hình sai, đổi hình khác", máy dựng lại cả video (vài phút) rồi mới hiện hình mới. Chấp nhận được không? | Chấp nhận ở GĐ 1b (ít code nhất). GĐ 3 đổi hình ngay trong bước Soạn bố cục, không phải dựng | **Chấp nhận** (người dùng, 2026-11-29, cùng câu trên) |
| Q-3 | Làm kịch bản câu chuyện (GĐ 2) trước, rồi mới làm chọn hình trên Studio (GĐ 3)? | Có: GĐ 1 → GĐ 2 → GĐ 3 | **Đồng ý** (2026-11-28) |
| Q-4 | Cảnh dùng ảnh AI có thêm dòng chữ nhỏ "AI-generated image" trên video? | Có: rõ ràng với người xem, nhất là ảnh món ăn trông như thật | **Đồng ý** (2026-11-28) |
| Q-5 | Mỗi video tối đa bao nhiêu ảnh AI bạn chịu tự tạo? Có cho dùng chung một ảnh cho các cảnh trong cùng một nhịp (cắt khung khác nhau) không? | Trần **4 ảnh/video**. GĐ 1 phở cần 3 ảnh. GĐ 2 cho dùng chung trong một nhịp để giữ trong 4 ảnh. Nếu một video cần nhiều hơn trần thì log cảnh báo và Studio ghi số ảnh còn thiếu | **Đồng ý** (2026-11-28); GĐ 1 chặn hẳn ảnh thứ 5 (B-5) |
| Q-6 | Bản GĐ 1 chỉ để kiểm nội bộ, video đăng đầu tiên là bản GĐ 2 (lời câu chuyện)? | Có. Bản GĐ 1 vẫn khoảng 15 s kiểu liệt kê (MKTG) | Chưa trả lời, tạm theo đề xuất |

### Xử lý review DR (Tech Lead TL1–7, Marketing MK1–9, 2026-11-28)

Đã nhận **mọi** mục, không mục nào bị bỏ:

| Mục | Sửa ở |
|-----|-------|
| TL1 (Chặn) | Q5, § 4.1 (dò nơi theo khoá + giá trị), § 4.3 (luật chỉ xét `subject`), C-0015-4, D-11, D-11b, D-11d |
| TL2 | § 4.1, C-0015-8, D-17b |
| TL3 | C-0015-11, D-7d |
| TL4 | Q3 (mọi cảnh thiếu ghi vào `prompts.txt`, `_label` giữ nguyên), D-11 |
| TL5 | § 4.2 mục 5, D-7b |
| TL6, MK9 | § 4.1 gán hình mỗi lần dựng, C-0015-3, C-0015-6, Q6, D-9b, D-15 |
| TL7 | § 4.1, D-9 |
| MK1 (Chặn) | § 4.2 mục 6–7 (`compare` → AI trước; quote cạnh mọi hình), R-1, V-1 |
| MK2 (Chặn) | § 4.3 (ô Chủ đề hình, tìm lại, câu thao tác), § 4.5, D-11c |
| MK3 | § 4.2 mục 6 (hook hai bát), § 4.7 (`hook_text` series ở GĐ 2) |
| MK4 | Q7b, D-15b; V-1 không đăng (Q-6) |
| MK5 | Q8, § 4.7, D-21, D-22, V-4 (30–60 s theo T11, không sửa skill) |
| MK6 | § 4.3, Q-5 |
| MK7 | § 4.3 (cùng số "Cảnh N", tải đủ rồi Dựng lại một lần), § 4.5 (khung 9:16 đã cắt, "Bỏ ảnh này"), D-9c |
| MK8 | § 4.5 |

## 15. Kết quả

*(BA điền 2026-11-30 từ báo cáo trong scratchpad của phiên: `test47.md`, `test47-r2.md`, `test47-r3.md`, `test47-r4.md`, `marketing47.md`. Bảng Tester chép nguyên văn.)*

### 15.1 Việc đã xong

| Phần | Trạng thái |
|------|-----------|
| GĐ 1 (Q1–Q7b, B-1…B-7): lọc stock theo `subject`, câu so sánh dùng AI trước, thẻ "Thiếu hình" + `prompts.txt` + `needs_images`, tải/bỏ ảnh AI trên Studio, nhãn "AI-generated image", trần 4 ảnh AI, outro `food`, liệt kê cách đọc | ✅ commit 3c75ac2 |
| § 4.9 xác nhận hình: `visual_ok` theo `sha256`, "Dùng hình này" / "Hình sai, đổi hình khác", `rejected_media`, nhãn "Cần xem hình", `--approve` mã 4, khoá thư mục cũ, CLI không bỏ qua được | ✅ commit 3c75ac2 |
| Hồi quy sau merge PR #52 (`VIDEO_ROOT`) | ✅ 45a6c13 (bảng r4) |
| Cách đọc: giữ "Pho/Phở → fuh" (người dùng chọn mẫu 1) | ✅. "Bắc"/"Nam", "Phở Bắc"/"Phở Nam" chưa thử đọc |
| GĐ 2, GĐ 3 | ⬜ chưa làm |

### 15.2 Review

- **Reviewer**: vòng cuối không còn mục Chặn hay Nên sửa.
- **Tech Lead**: góp ý DR (TL1–7) đã nhận hết (§ "Xử lý review DR"). Mục **#2 dọn clip thừa** (clip stock bị loại hoặc bị ảnh AI thay vẫn nằm trong thư mục video) chưa làm, ghi nợ kỹ thuật ở `TODO.md`.
- **Marketing** (`marketing47.md`, vòng 2): GĐ 1 chưa đạt phần hình. Phở lần 1 và bánh mì "Không nên đăng"; bún chả "Sửa rồi đăng"; T11 (< 15 s) không đạt ở cả 4 video, thuộc GĐ 2. Marketing đề xuất xác nhận từng hình cộng nút "Hình sai, đổi hình khác"; người dùng đã chọn cách này (§ 4.9). Sau vòng 3 chưa có lượt chấm marketing mới; V-6 (chất lượng hình) và V-7 (người vận hành thật) còn "Cần người kiểm".

### 15.3 Kết quả Tester, vòng 3 (§ 4.9, 2026-11-29), nguyên văn

| ID | Điều kiện | Thực tế (bằng chứng) | Kết quả |
|----|-----------|----------------------|---------|
| D-28 | đủ hình, chưa xác nhận | nhãn needs_check, nút Duyệt khoá, câu chặn liệt kê cảnh 1,2,3; API 409; CLI exit 4; không post.txt; Sheet giả `review` | PASS |
| D-29 | Dùng hình này đủ cảnh | sha256 lưu = băm file trên đĩa; sha/file giả gửi trong body bị bỏ qua; nhãn review; duyệt được | PASS |
| D-30 | Hình sai cảnh 1, 2 | id vào rejected_media, job render chạy, cảnh đổi hình, outro theo hook, xác nhận cảnh 3 giữ nguyên | PASS |
| D-31 | loại 2 lần, đổi chủ đề đi rồi về (stock thật) | 136009632, 92984757 không quay lại ở cảnh nào | PASS |
| D-32 | loại tới hết (bánh mì mới, cảnh 2: 5 lần) | không lặp ứng viên; lần 5 thành "Thiếu hình", prompts.txt có "CẢNH 2", mất nút Hình sai, còn ô tải ảnh AI; cảnh 1, 3 giữ xác nhận | PASS |
| D-33 | outro | không có nút; duyệt không đòi outro; POST outro 400 | PASS |
| D-34 | sửa tay sha256 / file / visual_ok=true / đổi byte ảnh / tải ảnh AI mới cùng tên canh_2 | đều về "Cần xem hình"; CLI exit 4; API 409 | PASS |
| D-35 | thiếu X-Studio, outro, index 99/-1, action lạ, thư mục cũ, needs_render, đang có job | 403/400/400/400/400/409/409; script.json không đổi | PASS |
| D-36 | rejected_media rác; id "../a" | GET 200, render xong; reject id lạ 400, không ghi. Chưa thử trần 200 mục | PASS |
| D-37 | `demo.py --travel --sheet --skip-approval` (bánh mì) và APPROVAL_MODE=terminal trả lời y (bún chả), Sheet giả | cả hai bị từ chối "Mở Studio để xem và xác nhận hình"; Sheet `review`; exit 0; không post.txt | PASS |
| D-38 | thư mục phở cũ | render được; CLI exit 4 "bản cũ"; API 409 | PASS |
| D-39 | sản phẩm story | upload, render, approve đúng | PASS |
| D-39 | topic | tạo + chặn duyệt khi đang soạn đúng; `--continue` lỗi 2 lần chạy vì edge-tts giọng Việt không kết nối được (thử trực tiếp `edge-tts` vi: ConnectionTimeoutError; en: được). demo.py/layout_rules.py không khác main; vòng 1 đã pass | Cần chạy lại khi mạng ổn |
| D-40 | ảnh AI giả | phải Dùng hình này; không có nút Hình sai; thay ảnh hoặc Bỏ ảnh làm mất hiệu lực | PASS |
| V-6 | bánh mì vòng 2, 390 px, bấm thật | loại cảnh 1 (119672816) và 2 (151094332), xác nhận 3 rồi 1, 2; ảnh cũ không quay lại; đủ 3 mới mở Duyệt; duyệt (có hộp hỏi lại) xong: nhãn approved, post.txt | PASS (cơ chế); chất lượng hình: Cần người kiểm |
| V-7 | 390 px | bấm được hết, overflowX=0, phóng to có nút Đóng, nút cao 44 px; không lỗi JS | Cần người kiểm (người vận hành thật, MKTG) |
| "pho Ha Noi" | subject cũ, nhập tay, probe stock, Groq thật | rút về "pho", ai_first, không tìm stock; thư mục lỗi vòng 2 dựng lại hết ảnh phố; "Saigon pho" tương tự; probe "pho"/"hanoi pho": không ảnh đường phố nào qua; Groq lần này trả "pho" | PASS |
| selfcheck_travel_media.py | | OK | PASS |

Tester ghi thêm (vòng 3): bánh mì cảnh 2 có hình tốt nằm ở ứng viên thứ 5 (phải bấm đổi 4 lần, mỗi lần dựng lại cả video); cảnh 1 hiện đầu tiên vẫn là ly cà phê PaMi; bún chả sau 2 lần loại ra nem rán; một ứng viên "pho" có tên quán "Phở Lý Quốc Sư" trong tên file. Lỗi UX nhỏ, không chặn: (1) hết ứng viên rồi nút vẫn ghi "Bỏ ảnh này, dùng lại hình tự tìm"; (2) ở 390 px không thấy câu hỏi và nút cùng lúc; (3) tải lại đúng file giống từng byte thì xác nhận cũ sống lại (đúng thiết kế theo băm); (4) ô Chủ đề hình vẫn hiện "pho Ha Noi" dù máy dùng "pho". Chưa thử được clip stock chạy lặp trong khung xem hình.

### 15.4 Kết quả Tester, vòng 4 (hồi quy sau merge PR #52 `VIDEO_ROOT`, 2026-11-29/30), nguyên văn

| # | Kiểm | Thực tế | Kết quả |
|---|------|---------|---------|
| 1a | Studio liệt kê theo loại | product / sport / travel đều hiện, đúng thư mục; /api/creator/videos 200 (8 video) | PASS |
| 1b | Hai tab: tab B đổi hình, tab A (cũ) bấm Dùng hình này và Hình sai | cả hai 409 "Hình đã đổi, tải lại trang"; visual_ok trống, rejected_media chỉ có lần của tab B | PASS |
| 1c | Xác nhận, đổi hình, duyệt (bánh mì) | đổi hình 151094332 -> 92984775; xác nhận 3 cảnh; duyệt xong approved, post.txt trong travel/ | PASS |
| 2 | `demo.py --travel --csv` không --output-dir (Groq thật) | thư mục mới trong VIDEO_ROOT/travel; needs_images; storage/videos của code không có gì | PASS |
| 3a | `demo.py --product` không --output-dir | VIDEO_ROOT/product, review | PASS |
| 3b | Video sản phẩm story (bản sao): tải ảnh, dựng, duyệt trên Studio | approved, post.txt | PASS |
| 3c | Topic: tạo, --continue, duyệt | VIDEO_ROOT/sport; continue lần đầu lỗi edge-tts "No audio was received", chạy lại sau thì xong; approved, post.txt | PASS |
| 4 | Thư mục phở cũ | `--render-only <tên>` tìm ra trong VIDEO_ROOT/travel; CLI --approve exit 4 (cả đường dẫn kiểu storage/videos/<tên>); API 409; nút "Chỉ xem lại" bị khoá; không post.txt | PASS |
| - | selfcheck_travel_media.py, selfcheck_layout.py | OK, ALL OK | PASS |
| - | VIDEO_ROOT thật | chỉ 2 file .DS_Store khác (Finder), không file video/JSON nào đổi | PASS |

Tester ghi thêm (vòng 4): edge-tts giọng Việt chập chờn (probe trực tiếp ngoài code dự án cũng có lúc NoAudioReceived), là dịch vụ ngoài, không phải lỗi merge. Thư mục phở cũ vẫn mang nhãn "Chờ duyệt đăng" trong danh sách dù không duyệt được.

### 15.5 Còn mở (đã ghi `TODO.md`)

- Stock món ăn vẫn kém: bánh mì phải đổi 4 lần mới tới hình hợp, mỗi lần dựng lại cả video. Đề xuất làm GĐ 3 (chọn trong lưới ứng viên, không phải dựng lại) **trước** GĐ 2, đảo thứ tự Q-3. **Chưa quyết**, chờ người dùng.
- Thư mục phở cũ vẫn hiện nhãn "Chờ duyệt đăng" dù Duyệt bị khoá.
- Bug [#49](https://github.com/chungkhoantony1983/tt-affiliate/issues/49) (theo người điều phối).
- Tech Lead #2: dọn clip/ảnh stock thừa trong thư mục video.
- Chưa thử cách đọc "Bắc"/"Nam", "Phở Bắc"/"Phở Nam".
- Bản GĐ 1 không đăng (Q-6, T11 < 15 s). Video đăng đầu tiên là bản GĐ 2.

### Quyết định bổ sung sau vòng kiểm GĐ 1 (2026-11-28, Dev ghi theo yêu cầu người điều phối; BA rà lại)

Tester chạy video thật thấy stock sai món (bánh mì ra đĩa thịt bò ở Thái Lan, bún chả ra món ở quán Hong Kong). Luật dưới đây **siết hơn C-0015-2** và thay các chỗ tương ứng ở § 4.2; nguyên tắc: thà thiếu hình còn hơn sai hình.

| # | Luật bổ sung | Thay cho |
|---|--------------|----------|
| B-1 | Chỉ `subject` **đầu tiên** (chủ đề chính) dùng để tạo truy vấn và nhận stock | § 4.2 mục 1, 3, 4 và D-2 (nay truy vấn của `["pho","noodle soup"]` chỉ là `["pho"]`) |
| B-2 | Khớp `subject` và chữ nơi chỉ tính trên thẻ, tiêu đề, tên file; không tính mô tả dài, category | § 4.2 mục 2 |
| B-3 | Loại ứng viên có metadata nêu nước/nơi khác (`media_keywords.foreign_places`), món khác có tên chứa tên món (`other_dishes`), từ đồng dạng khi bỏ dấu (`homographs`, vd "phố"), hoặc nhồi hơn 2 địa danh trong thẻ | mới |
| B-4 | Bỏ từ thừa khỏi `subject` (`filler_words`; `serving_words` khi phần còn lại là món trong `local_subjects`) | mới |
| B-5 | Trần 4 ảnh AI mỗi video: `food`, `culture` còn tối đa 3 cảnh trả lời; hồ sơ vượt trần bị từ chối; Studio từ chối ảnh thứ 5 | § 14 Q-5 |
| B-6 | Danh sách cấm AI thêm người (person, people, man, woman, vendor, chef, face, portrait), tên nơi viết thiếu, quán/thương hiệu đã biết | § 4.3 |
| B-7 | `subject` là món trong `local_subjects` cộng tên nơi hoặc chữ vùng (`places`, `media_keywords.region_words`: bac, nam, mien bac, mien nam, north, south, northern, southern) thì rút về tên món ("pho Ha Noi", "Saigon pho", "pho Nam" → "pho"). Nhờ vậy cảnh vẫn được dùng AI và vẫn `ai_first`, không tìm stock ra ảnh phố (lỗi R2-1 vòng 2). Ô Chủ đề hình trên Studio vẫn hiện chữ đã lưu (tester r3, UX 4) | § 4.2, § 4.3 |

## 16. Liên quan

- DR-0002 (travel, C-0002-3, D-8), DR-0008 (C-0008-1/2, edge-tts), DR-0010 (bị thay phần hình), DR-0011 (cổng, `--rematch`, mã 9), DR-0014 (Soạn bố cục, phần du lịch để PR sau), DR-0007 (C-0007-1: dữ liệu người vận hành nhập thắng dữ liệu tự lấy).
- Code: `travel.py` (`_queries` 1313, `candidate_ok` 1225, `build_media` 1326, `write_script` 900, `render` 1646, `write_post_kit` 1741), `backend/app/api/studio.py` (`_upload_image` 674, `_label` 204), `studio_travel.py`, `content/travel/destinations/vn.json`.
- Issue #47; phát hiện Whisper "pho" → "Fa" từ phiên #46.
