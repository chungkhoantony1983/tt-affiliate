# TODO — TikTok Shop Affiliate Pipeline

> Theo dõi tiến độ **riêng phần TikTok Shop Affiliate**: tìm sản phẩm trên TikTok → script → video → đăng TikTok (gắn giỏ hàng) → analytics.
> Cập nhật file này mỗi khi xong 1 việc. Thiết kế chi tiết xem `docs/specs/`, chiến lược xem `FEASIBILITY.md`.
>
> **Ngoài phạm vi hiện tại:** mọi thứ liên quan đến Shopee (sync, API, link affiliate Shopee).
>
> Ký hiệu: ✅ xong · 🟡 đang làm / làm dở · ⬜ chưa làm · ⛔ bị chặn (chờ bên ngoài)
>
> Cập nhật lần cuối: 2026-11-22

---

## 1. Pipeline

```
[1] Tìm sản phẩm ──▶ [2] Chấm điểm & chọn ──▶ [3] Script ──▶ [4] TTS + Video
     (TikTok Shop)        (products.csv)                          │
                                                                  ▼
[7] Analytics ◀── [6] Đăng TikTok + gắn giỏ hàng ◀── [5] Duyệt thủ công
     │
     └──▶ quay lại [2]: sản phẩm/hook nào thắng thì làm thêm
```

| # | Bước | Trạng thái | Hiện có gì | Còn thiếu |
|:-:|---|:-:|---|---|
| 0 | Điều kiện tài khoản | ⬜ | Kênh 1,100+ followers | Kiểm tra đã đủ điều kiện TikTok Shop Affiliate (VN) chưa, bật tính năng giỏ hàng / showcase |
| 1 | Tìm sản phẩm | ⬜ | — | Quy trình lấy sản phẩm từ TikTok Shop + tín hiệu trend |
| 2 | Chấm điểm & chọn | ⬜ | — | Tiêu chí chấm điểm, file `products.csv` |
| 3 | Script gen | ✅ | `demo.py`: prompt TikTok Shop (hook style, key_points, CTA giỏ hàng, caption), đọc `products.csv`; đã test với Groq thật | — |
| 4 | TTS + Video | ✅ | `demo.py`: edge-tts + hook → 1 cảnh/ảnh sản phẩm (tối đa 10) → CTA, zoom chậm, chữ tránh vùng UI TikTok | Chưa dùng clip video sản phẩm (chỉ ảnh) |
| 5 | Duyệt thủ công | ✅ | Trang **Studio** `http://127.0.0.1:8000/studio` (DR-0001, DR-0007): tạo video sản phẩm mới (từ link TikTok hoặc dòng Google Sheet, thêm ảnh, nhập/sửa giá có đọc chữ tiếng Việt), xem, sửa caption/hook/giá/lời đọc/ảnh, dựng lại, duyệt. `APPROVAL_MODE=terminal` giữ cách y/n cũ | — |
| 6 | Đăng + gắn giỏ hàng | 🟡 | Đăng tay: `post.txt` (caption + checklist) cạnh mỗi video · `tiktok_service.py` cho API sau này | API chờ TikTok duyệt. Gắn sản phẩm làm tay trong app (xem §5) |
| 7 | Analytics | ⬜ | `get_video_stats()` trong `tiktok_service.py` | Chưa thu thập; tạm ghi tay ở §4 |

**Tóm lại:** công cụ tạo video + bộ đăng tay đã sẵn sàng. **Đang thiếu:** tài khoản đủ điều kiện affiliate (M0), sản phẩm thật trong `products.csv` (M1), `GROQ_API_KEY`.

### Cách chạy

```bash
# Lần đầu
python3 -m venv .venv && .venv/bin/pip install -r requirements-demo.txt
cp .env.example .env      # điền GROQ_API_KEY

# Tạo video trên web Studio (khuyên dùng): bấm đúp scripts/mo-studio.command → "+ Tạo video mới"
# Hoặc tạo từ CLI:
.venv/bin/python demo.py --sheet-row 2
.venv/bin/python demo.py --csv products.csv
.venv/bin/python demo.py --product "Tên SP" --price 189000 --images a.jpg,b.jpg --points "Ý 1|Ý 2|Ý 3"
```

Kết quả nằm trong `storage/videos/<ngày>_<tên-sp>/`: `video.mp4`, `post.txt` (caption + checklist đăng), `script.json`, `audio_N.mp3`.

Tạo mới, duyệt và sửa: bấm đúp `scripts/mo-studio.command` → trang Studio (`http://127.0.0.1:8000/studio`). Video mới dừng ở `status=review`, duyệt trên web (DR-0001, DR-0007).

Style `story` (mặc định) cần ảnh nhân vật:
1. Lần chạy đầu tạo `video.mp4` bản nháp + `prompts.txt` (nhãn **Cần ảnh** trên Studio)
2. Mở Gemini app, dán gợi ý từng cảnh (nút **Chép gợi ý tạo ảnh**) trong cùng 1 chat → tải ảnh → **Tải ảnh lên** từng cảnh trên Studio
3. **Dựng lại video** trên Studio (không gọi lại AI, giữ nguyên script và giọng). Cách cũ vẫn chạy: `canh_N.png` + `demo.py --rerender`
Trong `products.csv`, đặt `status=done` cho sản phẩm đã làm để lần sau bỏ qua.

---

## 2. Mốc (Milestones)

### M0 — Sẵn sàng bán hàng trên TikTok
- [x] Tài khoản đủ điều kiện TikTok Shop Affiliate (người dùng xác nhận 2026-10-20)
- [x] Đã bật showcase / giỏ hàng
- [ ] Thử tay: thêm OMNIEAR vào showcase → đăng 1 video gắn sản phẩm đó (lần đăng 2026-10-20 chưa thấy mục "Sản phẩm" — xem §5)

### M1 — Tìm & chọn sản phẩm (bán thủ công, có cấu trúc)
Nguồn dữ liệu (miễn phí trước):
- **Affiliate Center / Sàn tiếp thị liên kết trong TikTok Shop:** danh sách sản phẩm, % hoa hồng, số đã bán
- **TikTok Creative Center** (Top Products, hashtag đang trend, top ads): xem sản phẩm nào đang được quảng cáo/viral
- **Video trend theo từ khoá:** tìm thủ công trên TikTok; sau này có thể dùng Apify TikTok Scraper (xem `affiliate-skills-main/shared/references/social-data-providers.md`)
- (Trả phí, để sau) FastMoss / Kalodata: số liệu doanh số TikTok Shop theo sản phẩm

Việc cần làm:
- [ ] Chốt 1–2 ngách phù hợp kênh (nhà cửa, mẹo vặt, làm đẹp…)
- [x] Tạo mẫu `products.csv`: `name, price, category, images, selling_points, product_url, commission_pct, sold_count, notes, status`
- [ ] Điền 5 sản phẩm thật đầu tiên (ảnh: lưu ảnh từ trang sản phẩm vào máy rồi ghi đường dẫn, hoặc dán URL ảnh)
- [ ] Định nghĩa điểm ưu tiên, ví dụ: `hoa hồng (₫) × độ hot (số bán / video trend) ÷ độ cạnh tranh`
- [ ] Mỗi tuần chọn 5–10 sản phẩm đưa vào CSV

### M2 — Tạo video từ CSV
- [x] Thêm `GROQ_API_KEY` vào `.env.example`; `demo.py` tự đọc `.env`
- [x] Prompt mới: hook style, `key_points` hiện trên màn hình, CTA giỏ hàng vàng, caption + hashtag
- [x] `demo.py` dùng ảnh sản phẩm thật (`--images` hoặc cột `images`, nhận cả đường dẫn và URL)
- [x] Chế độ batch: `demo.py --csv products.csv` → 1 video / sản phẩm
- [x] Cảnh CTA hướng đến giỏ hàng vàng + dòng "Video có gắn link tiếp thị liên kết"
- [x] Xuất `post.txt` (caption + checklist đăng tay) cho mỗi video
- [x] Cài môi trường: `.venv` + `requirements-demo.txt` (ffmpeg qua `imageio-ffmpeg`, không cần Homebrew)
- [x] Chạy thử với Groq thật (sản phẩm mẫu): ổn; đã chặn bịa thông số, bịa trải nghiệm cá nhân, hashtag có dấu
- [x] Chạy với sản phẩm thật đầu tiên (OMNIEAR tai nghe khuếch đại âm thanh) → video 14.8s, 5 cảnh
- [x] Đổi model mặc định sang `qwen/qwen3.8-27b` (gpt-oss-120b sai chính tả "khuế đại"); chuẩn hoá hashtag bằng code
- [x] Giá trống → video không hiện giá, script không nhắc giá
- [x] Mỗi key point 1 cảnh (dùng lại ảnh nếu ít ảnh)
- [x] Layout v2: ảnh sản phẩm full-width, mỗi cảnh chỉ 1 nhãn ngắn (giọng đọc đã đủ nội dung)
- [x] Style `story` (mặc định): tiểu phẩm nhân vật người Việt → sản phẩm → CTA; mỗi cảnh khớp đúng thời lượng câu thoại
- [x] Nhiều giọng: narrator, con_gai, con_trai, me, bo, ba, ong (edge-tts, chỉnh pitch/tốc độ cho người già)
- [x] `--style simple` / cột `style` trong CSV cho sản phẩm không cần tiểu phẩm
- [x] Gemini API key: hợp lệ nhưng free tier quota tạo ảnh = 0 (gói AI Plus không bao gồm API) → chọn làm ảnh thủ công
- [x] Chế độ ảnh thủ công (mặc định): `prompts.txt` cho từng cảnh nhân vật → tạo ảnh trong Gemini app → lưu `canh_N.png` → `demo.py --rerender <thư mục>`
- [ ] Tạo ảnh cho video OMNIEAR (cảnh 1, 2, 5) và rerender → **đăng video đầu tiên**
- [ ] (Khi có doanh thu) Bật billing Gemini API → `IMAGE_PROVIDER=gemini` để tự động hoá; truyền ảnh cảnh trước làm tham chiếu để giữ nhân vật
- [ ] Đưa tín hiệu trend vào prompt (cột `notes`: hook của video trend đang chạy)
- [ ] (Sau) Dạng `scenes[]` chi tiết theo `affiliate-skills-main/skills/content/tiktok-script-writer/SKILL.md`; hỗ trợ clip video sản phẩm
- [x] Bug #41 (2026-11-28): ghi chú quyết định câu chuyện và giọng nam/nữ (`scripts/check_persona.py`). Còn lại: kịch bản có thể bỏ sót chứng chỉ/chứng nhận → người vận hành sửa tay khi duyệt

### M2b — Giọng đọc, lưu trữ (2026-11-11)
- [x] Giọng Gemini TTS có chỉ dẫn cảm xúc thay edge-tts; tự cắt tiếng xoẹt ở mép mỗi câu
- [x] Chọn giọng theo sản phẩm: điện tử / máy móc / tập luyện → nam Hà Nội; sức khỏe / gia đình / còn lại → nữ Sài Gòn
- [x] Video đã duyệt tự tải lên Google Drive (`video_output/<sản phẩm>/`) rồi xoá bản trên máy
- [x] Video sản phẩm đầu tiên có giỏ hàng: Bột mè đen (2026-11-11)

### Giọng đọc (2026-11-13)
- [x] Hết tiếng xoẹt khi chuyển cảnh: Gemini để lại tiếng nổ ~40 ms (−6 dB) cách mép ~20 ms im lặng, hàm cắt cũ
      bỏ sót. Đã sửa `_trim_gemini_edges`; dựng lại (Studio / `--rerender`) tự làm sạch audio cũ, không gọi lại TTS
- [x] Giọng dự phòng: Gemini chính → `GEMINI_TTS_FALLBACK_MODELS` (2 model Gemini khác, 10 lượt/ngày mỗi model)
      → edge-tts. Cả video dùng một model; Studio đọc lại câu sửa bằng đúng model đó
- [ ] Gemini TTS đôi khi đọc bịa thêm câu (trà ô long: "mình mới mua… 120 ngàn"): cân nhắc tự kiểm bằng
      Whisper (Groq) sau khi đọc giọng. DR-0004 thêm cách kiểm tay cho agent (`/audio-check`, `scripts/transcript_check.py`);
      tự chạy trong pipeline/Studio cần DR riêng (DR-0004 Q-5, mặc định: để sau)
- [x] Bug #40 (2026-11-28): clip Gemini đọc cả phần chỉ dẫn → clip dài hơn 3,0 + 0,45 × số từ giây thì đọc lại 1 lần, vẫn dài thì loại. Chỉ đo độ dài, đoạn đọc thừa ngắn vẫn có thể lọt; thông báo khi loại clip còn ghi sai lý do. Chưa thử với Gemini thật
- [x] Bug #40 tiếp (2026-12-03): ngưỡng tuyệt đối để lọt câu dài (video 28/11 cảnh 3: 15 từ, 9,02 s). Thêm so tốc độ từng câu với trung vị cả video (`slow_lines`: > 1,35 × trung vị và dư ≥ 1,5 s) → đọc lại 1 lần (1 lượt Gemini), giữ clip ngắn hơn; chạy sau khi tạo giọng và sau khi sửa lời. Video cũ: `demo.py --render-only DIR --reread-slow`. Chưa chạy trên 2 video hỏng (23/11, 28/11), chưa thử Gemini thật

### M2c — Video bài tập hằng ngày, không bán hàng (2026-11-12)
Khung mọi chuỗi bài: **mở đầu** (gợi tò mò, nguồn gốc, dành cho ai, 1–2 điểm nổi bật có nguồn, tập khi nào) → **mỗi ngày 1 động tác** → **tổng kết** ≤ 3 phút.
- [x] `exercise.py` + `content/exercise_curriculum.json`: lời đọc lấy nguyên văn giáo trình, không qua AI
- [x] Bát Đoạn Cẩm: 8 động tác (đã duyệt), video mở đầu, video tổng kết
- [x] Clip đúng động tác làm bằng app Gemini theo `storage/clips/bdc/prompts_*.txt`; thiếu clip thì dừng trước khi đọc giọng
- [x] Clip bài 1 (01_1…01_4), bài 1 đã duyệt (2026-11-13)
- [x] Dựng: clip ngắn hơn lời đọc thì chạy tới-lui thay vì nhảy về đầu (hết giật); `angles` trong giáo trình
      (bài 2, 5, 6, 7, 8) thêm clip góc nghiêng/sau `NN_K_side|back.mp4`, hiện ở khung nhỏ cạnh clip chính
- [x] Khung cảnh cố định cho mọi clip: mô tả địa điểm chi tiết trong `character_en`; mỗi prompt một chat mới
- [x] Video mở đầu làm lại: đủ 6 clip đồng bộ `intro_1…6` trong `storage/clips/bdc/`, đã dựng `20261113_183051_baitap_bdc_00_gioithieu` (51.8s, 6 cảnh) và tải lên Google Drive (2026-11-13)
- [x] Marketing review video mở đầu (`marketing-review.md`) → tinh chỉnh dựng bài tập: cắt khoảng lặng đầu/cuối audio
      (chuyển cảnh 1,3s → 0,46s), hoà hình 0,3s giữa cảnh, xuất 24 fps theo clip Gemini, che dấu ✦ Gemini (delogo),
      dòng "không phải phương pháp chữa bệnh" ở cảnh cuối video mở đầu, rút gọn chữ cảnh 3 và 5. Video còn 46,9s (2026-11-13)
- [x] Nhân vật nét mực trên cuộn giấy thay clip người thật, máy tự vẽ, $0 (#166, DR-0036, 2026-12-28)
- [ ] Bản mở đầu và bài 1 trên Google Drive là bản người thật → thay bằng bản nét mực
- [ ] Đăng video mở đầu Bát Đoạn Cẩm, rồi bài 1
- [ ] Thái Cực Quyền 24 thức: soạn bước từng thức + mở đầu + tổng kết, người vận hành duyệt, rồi thêm `STEPS["tcq24"]` trong `ink_figure.py`
- [ ] (Sau) Chuỗi Tabata không dụng cụ theo cùng khung

### M2d — Video du lịch Việt Nam tiếng Anh, không bán hàng (2026-11-15)
Capability mới `travel-content`: mỗi video trả lời 1 câu hỏi thật của du khách (visa, đi lại, văn hoá, ẩm thực),
giọng Mỹ + phụ đề tiếng Việt, mọi câu có nguồn uy tín. Thiết kế: DR-0002, `docs/specs/architecture/capabilities/travel-content.md`.
- [x] Lập kế hoạch, người dùng chốt: kênh hiện tại · giọng Mỹ · hình Pixabay / nguồn có giấy phép · có phụ đề VI (2026-11-15)
- [x] DR-0002 + spec L3
- [x] Người dùng duyệt DR-0002 (merge PR #11, 2026-11-15)
- [x] P0: hồ sơ `content/travel/` (điểm đến `vn`, đối tượng `en-us`, `pillars.json`) + 30 câu hỏi đầu ở `content/travel/seed-questions.csv` (2026-11-16, nhánh `feat/travel-p1`). Chi tiết thực thi: spec `travel-content.md` § Chi tiết thực thi P1
- [x] DR-0008 (supersedes C-0002-1, C-0002-2, D-11; số 0008 vì 0002–0007 thuộc nhánh khác): fact quá hạn chặn `--approve` bằng exit 6 (`demo.py --travel --refresh-facts DIR` để làm mới), kiểm số cả `subs`/`hook`/`caption`; P1 chỉ edge-tts; không upload `clip_*`/`img_*` lên Drive. Người dùng duyệt 2026-11-16
- [x] 2 hàng `skip` đã chốt nguồn (2026-11-16): hộ chiếu chỉ dùng trang visa-requirements, tàu Bắc-Nam chỉ dùng FAQ; hết `skip` trong `seed-questions.csv`
- [ ] **[Bạn]** Tạo tab `Travel` trên Google Sheet: Tệp → Nhập → tải `content/travel/seed-questions.csv` lên
- [ ] **[Bạn]** Nghe video phở (V-2) khi có ("Pho → fuh" đã chốt 2026-11-29), ghi từ đọc sai (tên món, địa danh Việt) để sửa `pronunciations` trong `content/travel/destinations/vn.json`
- [x] Bug [#15](https://github.com/chungkhoantony1983/tt-affiliate/issues/15): đã sửa (2026-11-19). `demo.py` chạy là `__main__` nên `exercise.py`/`travel.py` nạp bản `demo` thứ hai; thêm `sys.modules.setdefault("demo", ...)` trước `main()` để dùng chung một bản (`--keep-local` và các biến toàn cục khác nay khớp)
- [x] ~~v2 (DR-0010)~~: phần nguồn hình (thư viện tự quay, mã 8, U5) **bị DR-0015 thay** vì bạn không tự quay. Phần 4 nhịp / dissolve / edge-tts cải tiến chuyển thành GĐ 2 của DR-0015. Gemini cho travel vẫn là DR-0010b (chưa viết)
- [x] **DR-0015 GĐ 1 + xác nhận hình (issue #47, nhánh `feat/issue-47-travel-visuals`, commit 3c75ac2, 2026-11-29)**: stock lọc theo `subject` (không còn cối xay gió), câu so sánh dùng ảnh AI trước, thẻ "Thiếu hình" + `needs_images`, tải ảnh AI tự tạo (Gemini app, $0, tối đa 4/video) trên Studio, nhãn "AI-generated image"; mỗi cảnh phải bấm "Dùng hình này" / "Hình sai, đổi hình khác" thì mới Duyệt được (`--approve` mã 4). Tester vòng 3, 4: PASS (V-6 chất lượng hình và V-7 người vận hành thật: cần người kiểm). Kết quả: DR-0015 § 15. Chi phí $0
- [ ] **[Bạn]** Bản GĐ 1 **chưa đăng** (khoảng 15 s, lời liệt kê, dưới mức 15–60 s của tiêu chí). Video du lịch đăng đầu tiên là bản GĐ 2
- [x] **DR-0015 GĐ 2 + DR-0017 (issue #47, worktree `.worktrees/issue-47-story`, chưa commit, 2026-11-30)**: kịch bản câu chuyện (hook → bridge → answer → teaser → outro), series `content/travel/series/` + cột tuỳ chọn `series`, thẻ chữ cho cảnh `ai_ok = false` (tối đa 2/video + thẻ câu hỏi cho hook), thêm nguồn cho 7 câu ẩm thực/văn hoá. Dissolve hoãn sang DR-0016 GĐ 3. Chi phí $0, 0 Gemini. Kết quả: DR-0017 § 12 (chờ dán nguyên văn báo cáo Tester). Lịch tuần đầu: hướng dẫn vận hành § 4c
- [x] **DR-0018 soát lời với nguồn (issue #47, worktree `.worktrees/issue-47-check`, chưa commit, 2026-11-30)**: 1 lượt Groq so cảnh `answer` + caption với quote, chỉ gắn cờ; còn cờ thì không Duyệt (mã 4), gỡ bằng sửa lời hoặc "Đúng rồi, giữ nguyên"; Groq lỗi = `unchecked`, không chặn. $0, 0 Gemini. Dev đo 3 kịch bản cũ: 5/5 câu sai đã biết, 1 báo nhầm, sót khi bỏ "typically"/"often" (lạc quan vì prompt chỉnh trên chính mẫu). Tester: 2 lỗi đã sửa (caption lọt cổng, `problems` sai khuôn), bản sửa chỉ qua selfcheck
- [ ] Tester chạy lại DR-0018 D-4, D-5 sau bản sửa (hiện chỉ qua selfcheck); đo soát lời trên kịch bản mới, không phải 3 mẫu đã chỉnh prompt
- [ ] Nội dung (MKTG, #47): 3 chi tiết không có trong quote (bánh mì "sot vang/beef", bún chả "meatballs", phở "mint") → nay DR-0018 gắn cờ. Người vận hành vẫn đọc đối chiếu (§ 4c), nhất là từ rào đón bị bỏ
- [ ] Nội dung (MKTG, #47): cảnh bridge ngay sau hook làm chậm nhịp mở đầu; teaser phở hứa video chưa có; chữ outro trên màn hình lệch lời đọc; hook dạng câu hỏi thiếu dấu "?"
- [ ] Câu "How do Vietnamese people say cheers?" ra kịch bản chưa ổn định: không đưa vào lịch tuần đầu. Câu ăn hàng rong: người dùng đồng ý bỏ (2026-11-30)
- [ ] **[Bạn]** Chọn cách đọc "cảm ơn" / "xin chào" (đang chờ, trước ngày 6 của lịch tuần đầu)
- [ ] **[Bạn]** Ngày 7 "Do you tip in Vietnam?" chưa chạy thử; dự phòng "How do you call a waiter in Vietnam?"
- [ ] **[Bạn]** Quyết định mở (DR-0017 Q-1 / trần thẻ): kịch bản có 3 chữ thẻ khác nhau ở cảnh trả lời vẫn kẹt 1 cảnh vì trần 2 thẻ/video. Nâng trần hay giữ
- [ ] Rủi ro (#47): hai lần đo độ dài lời nhắc Groq 803 và 917, sát trần 1000 (người điều phối đo); thêm luật vào prompt `write_script` có thể vượt
- [ ] Tạo video du lịch từ Studio (phần du lịch của DR-0014, đã duyệt, Q-5 để PR sau): việc kế tiếp sau #47
- [ ] **[Bạn] Quyết định mở (DR-0015)**: stock món ăn vẫn kém (bánh mì phải bấm đổi hình 4 lần mới tới hình hợp, mỗi lần dựng lại cả video; bún chả sau 2 lần ra nem rán). BA đề xuất làm **GĐ 3 (chọn trong lưới ảnh gợi ý ở bước Soạn bố cục, không phải dựng lại) trước GĐ 2 (lời kể chuyện)**, đảo Q-3. **Chưa quyết**
- [ ] **[Bạn]** Nghe thử cách đọc "Bắc", "Nam", "Phở Bắc", "Phở Nam" (chưa thử; "Pho → fuh" đã chốt)
- [ ] **[Bạn]** Mở trang "About AI-generated content" của TikTok bằng trình duyệt, ghi URL + ngày đọc vào đây (DR-0015 § 1.4, C-0015-6)
- [x] Bug [#59](https://github.com/chungkhoantony1983/tt-affiliate/issues/59) (DR-0015, xong 2026-12-12: nhãn "Chỉ xem lại"): thư mục phở cũ `20261118_083204_…` vẫn mang nhãn "Chờ duyệt đăng" trong danh sách Studio dù Duyệt bị khoá ("Chỉ xem lại")
- [ ] UX nhỏ (DR-0015, tester r3): hết ảnh gợi ý mà nút vẫn ghi "Bỏ ảnh này, dùng lại hình tự tìm"; ở 390 px không thấy 3 câu hỏi và nút cùng lúc; ô Chủ đề hình vẫn hiện "pho Ha Noi" dù máy dùng "pho"
- [x] **DR-0019 ảnh từng cảnh cho video du lịch (issue [#72](https://github.com/chungkhoantony1983/tt-affiliate/issues/72), nhánh `feat/issue-72-travel-scene-images`, chờ PR, 2026-12-02)**: mỗi cảnh (trừ cảnh cuối) có khối "Ảnh của cảnh": "Thêm ảnh cho cảnh này" → "Ảnh tôi tự chụp" (mọi cảnh, kể cả visa/hộ chiếu; lưu `tu_chup_N`, không nhãn AI, không tính vào 4 ảnh AI; tick cam kết + câu hỏi giấy tờ/tên/mặt lúc tải; xoay EXIF, bỏ GPS, thu nhỏ 2160 px) hoặc "Ảnh AI" (như cũ); "Thay ảnh", "Bỏ ảnh này". Vẫn phải "Dùng hình này". `post.txt` có mục "GHI CÔNG ẢNH" ("Some photos taken by the creator."). Người dùng: Q-1 cho phép, Q-2 không giới hạn (nhắc mềm > 4), Q-3 hỏi lúc tải + khi duyệt. $0, 0 Gemini. Tester 2 vòng không FAIL; reviewer vòng 2: 0 Chặn. Kết quả: DR-0019 § 12
- [ ] **[Bạn]** Kiểm giao diện DR-0019 trên trình duyệt thật (máy tính và điện thoại/375 px): hộp "Ảnh tôi tự chụp" (ô tick tắt sẵn, nút Chọn ảnh chỉ bật sau khi tick + "Không có"), cảnh báo đỏ ở cảnh visa, "Ảnh AI" bị khoá ở cảnh giấy tờ, "Dùng hình này" khoá khi chưa dựng, câu "Bỏ ảnh này" nói đúng cảnh quay về gì (D-26..D-31, E-6, E-8, E-11: tester không có trình duyệt tự động)
- [ ] Tối ưu (reviewer #72 vòng 2): `_clean_own_photo` chạy trong `_job_lock`, `upload_staging_image` (async) lấy `_job_lock` ngay trên event loop nên service có thể treo khoảng 0,5 s; ICC của ảnh xám gắn vào ảnh đã đổi sang RGB
- [ ] Bug riêng, ngoài phạm vi DR-0023 (review #89, chưa có issue → cần `/bug`): nhánh `--sheet` của tab Travel (kể cả launchd 07:00 `travel_daily.py`) luôn làm dòng đầu còn trống status; dòng đầu lỗi (`hook_style` lạ, `destination` sai) thì giữ nguyên status nên không làm được video nào, ngày nào cũng kẹt ở dòng đó
- [ ] Nợ kỹ thuật N-1 (Tech Lead, #72): DR làm Soạn bố cục cho travel (GĐ 3 DR-0015, **vẫn chưa làm**) phải đưa `tu_chup_N` và `own_photo.file` vào `_rename_plan.json` khi đổi chỗ/xoá cảnh (C-0014-1)
- [ ] Nợ kỹ thuật (Tech Lead #2, DR-0015): dọn clip/ảnh stock thừa (đã bị loại hoặc bị ảnh AI thay) trong thư mục video
- [x] Bug [#49](https://github.com/chungkhoantony1983/tt-affiliate/issues/49) (đã sửa trên nhánh `fix/issue-49-month-names`, chờ PR): "tháng N" trong phụ đề VI được qua khi nguồn có tên tháng EN tương ứng (`travel.py` `source_months`; "may"/"march"/"mar" chỉ tính khi viết hoa), số khác kiểm chặt như cũ; log `[FACT_CHECK]` giờ in câu phụ đề + câu trích. Còn việc tay: xoá ô status dòng 24 tab Travel rồi tạo lại bài Tết
- [x] Bug [#69](https://github.com/chungkhoantony1983/tt-affiliate/issues/69) (đã sửa cùng nhánh, chờ PR): Studio tạo xong mà không có thư mục mới thì hiện banner đỏ "Chưa tạo được video" kèm lý do (`notices` từ `/job`), không mở video khác. Ngoài phạm vi, chưa có issue: `create`/`done` có `folder` nhưng không nằm trong danh sách vẫn mở `videos[0]`
- [ ] edge-tts giọng Việt chập chờn (tester r3, r4: `ConnectionTimeoutError`, `NoAudioReceived` cả khi thử ngoài code dự án). Dịch vụ ngoài; video chủ đề `--continue` phải chạy lại. Giọng `en-US` của travel không bị (theo r3, r4). 2026-11-30 (#47) người điều phối báo edge-tts vẫn chập chờn; hướng dẫn § 4c dặn chờ rồi chạy lại
- [ ] Nợ kỹ thuật (Tech Lead 2026-11-16): tách phần dựng clip dùng chung của `exercise.py` / `travel.py` ra `clipkit.py`. `_pingpong` (filter `reverse`) giữ mọi khung hình trong RAM: đo được 688 MB cho clip 720×1280 10 s
- [ ] **[Bạn]** Video visa người Mỹ (V-1): travel.state.gov chặn tải tự động, cần mở trang bằng trình duyệt và chép câu về visa vào cột `facts_manual` (dạng `claim | quote | url`)
- [ ] Nợ kỹ thuật travel (kiểm cuối 2026-11-17, không chặn merge):
  - [x] UX Studio ([#59](https://github.com/chungkhoantony1983/tt-affiliate/issues/59), xong 2026-12-12: dấu `_drive_failed` → nhãn "Tải Drive lỗi"): sau khi Drive lỗi, danh sách vẫn gắn nhãn "Đã duyệt" vì `_label()` chỉ dựa vào `post.txt` (ghi trước khi upload). Đề xuất: ghi dấu riêng (vd `drive.ok`) sau upload thành công, hoặc đọc kết quả job gần nhất; banner và nút Duyệt lại vẫn đúng
  - Reviewer gợi ý: hook dài cắt bằng "…" có thể kết thúc giữa cụm ("…from the…"); Studio báo "N dữ kiện bị ẩn" khi snapshot thiếu danh sách nguồn dù dữ kiện vẫn hiện (không link); tiền tố `refresh.` bỏ qua khi upload Drive hiện chỉ khớp `refresh.log`
  - Đo lại RAM dựng trên máy thật (ffmpeg đỉnh 509 MB với clip 4K trong môi trường kiểm; chưa đo trên máy nhà)
- [ ] Nợ kỹ thuật travel (BA ghi 2026-11-16):
  - Tách `travel.py` (khoảng 2000 dòng) thành `travel_render.py` / `travel_media.py` khi thêm TTS thứ hai hoặc nguồn media thứ 4
  - Module helper dùng chung cho `demo.py` / `exercise.py` / `travel.py` (hiện `travel.py` gọi hàm riêng tư `demo._font`, `_slug`, `_text_block`, `_wrap_px`, `_extract_json`, `_ffmpeg_bin`, `exercise._clip_info`, `_speech_bounds`)
  - Studio: nút **Làm mới nguồn** (hoặc file bấm đúp `.command`) thay cho dán lệnh vào Terminal khi gặp exit 6
  - Kiểm DNS-rebinding / IP riêng khi tải trang nguồn: chấp nhận, rủi ro thấp (chỉ tải host trong danh sách cho phép, https, không cổng lạ)
  - Ghim phiên bản các gói còn lại trong `requirements-demo.txt`: `pillow`, `mutagen`, `groq`, `gspread` (mới ghim `edge-tts==7.3.1`)
- [x] Bug [#16](https://github.com/chungkhoantony1983/tt-affiliate/issues/16): đã sửa (2026-11-19). `move_to_drive` trả `status=drive_failed` khi lỗi, `--approve` thoát mã 7 (như travel), không cập nhật Sheet, giữ thư mục + `post.txt`; Studio hiện thông báo Drive lỗi. Luồng bài tập: lỗi Drive cũng giữ thư mục nhưng curriculum đã đánh dấu done trước đó (nợ nhỏ)
- [x] Thiết kế mở rộng: thêm nước / chủ đề / đối tượng = thêm hồ sơ JSON, không sửa code (C-0002-5, 2026-11-15)
- [x] P1 (code): `travel.py` (research → check nguồn → script EN/VI → Pixabay/Pexels/Wikimedia → edge-tts en-US → dựng), Studio nhận thư mục travel, `--refresh-facts [--confirm]`, mã thoát 5/6/7. Reviewer cuối 0 Chặn / 0 Nên sửa, Tester cuối toàn PASS (2026-11-17), kết quả chi tiết ở DR-0008 § Kết quả. P1 chưa đóng hẳn: còn chờ bạn chạy dữ liệu thật (dòng **[Bạn]** bên dưới)
- [x] Merge `feat/travel-p1` (PR #17) và `feat/gemini-quota` (PR #24) vào `main`. Hai DR trùng số 0002 đã đổi số: clip-trim → DR-0009, gemini-quota → DR-0012 (kiểm 2026-11-19). `feat/studio-create-video` (DR-0007) đã merge (PR #26). Việc kiểm sau merge: DR-0008 § Kết quả
- [x] **V-0 nghe thử model Gemini phụ (DR-0012, 2026-11-20, người dùng nghe):** `gemini-3.1-flash-tts-preview`: không đọc chỉ dẫn, giọng Bắc đúng, đổi chữ nhỏ nhưng giữ ý, phân biệt mẹ/con rõ, vai mẹ "quá AI"; câu 5: người dùng thấy khác giọng chính (chưa nghe so trực tiếp), nhưng **chọn giữ** làm giọng phụ vì một video chỉ dùng một model (C-0012-1) và giọng giống người hơn; Studio vẫn ghi "Gemini phụ" trước khi duyệt. **Giữ trong mặc định.** `gemini-2.5-flash-preview-tts`: đọc sai chữ khi kịch bản đúng ("liên tục" → "liên túc"). **Đã gỡ khỏi `DEFAULT_TTS_FALLBACK_MODELS`** (PR chore/v0-fallback-models). Còn mở: chưa nghe giọng nữ Sài Gòn
- [ ] **[Bạn]** Việc còn lại để P1 xong: dán `seed-questions.csv` vào tab `Travel`; đặt `PEXELS_API_KEY` trong `.env` nếu muốn (tuỳ chọn); nghe phát âm trên video phở; dán `facts_manual` cho video visa người Mỹ; chạy video thật đầu tiên (`demo.py --travel --sheet`)
- [ ] P2: đăng 10–15 video, ghi % người xem US / CA / AU vào §4
- [ ] P3 (DR riêng): tự tìm chủ đề xu hướng (YouTube Data API, Google Trends)

### M2e — Xuất sang CapCut (DR-0013, issue #36, 2026-11-23)

- ✅ Code: `capcut_export.py`, `demo.py --capcut` / `--voice`, nút Studio "Xuất sang CapCut", chọn giọng khi tạo, `tools/capcut-mcp` (hiệu ứng theo bối cảnh, giọng edge-tts theo cảnh, công cụ `affiliate_*`)
- ⬜ Chờ người dùng thử trên CapCut thật (Mac, CapCut 9.8): mở dự án có tiếng, ảnh, chữ, hiệu ứng (E2E-3)
- Khung dự án CapCut 9.8 (`skeleton_v9`) để ngoài git: `~/.capcut-mcp/skeleton_v9`

### M2f — Studio: video chủ đề + soạn bố cục trước khi dựng (DR-0014, issue #38, 2026-11-25)

- ✅ PR 1 (sản phẩm + chủ đề chung), nhánh `feat/issue-38-studio-topic-layout`: video tạo từ Studio dừng ở "Đang soạn bố cục" (0 lượt giọng), sửa/thêm/xoá/đổi chỗ cảnh, AI viết lại một cảnh hoặc cả kịch bản, "Dựng video theo bố cục này" chỉ đọc giọng cảnh mới/đổi lời; "Sửa bố cục" quay lại từ video đã dựng. Ô mới "Bài tập, mẹo, kiến thức" (`kind: topic`, chỉ ảnh, không giỏ hàng, giọng miễn phí mặc định). Lệnh mới `demo.py --continue`, `--rewrite`; mã thoát 9, 12; `layout_rules.py`. Tester: không FAIL (2 vòng sửa), kết quả ở DR-0014 § 12
- ⬜ **[Bạn]** tự kiểm trên máy: giao diện thật + điện thoại 390 px; nghe giọng một video chủ đề thật; video story có ảnh nhân vật rồi dời cảnh (D-11)
- ⬜ PR 2: tạo video du lịch từ Studio + bố cục du lịch (D-3, D-15, D-17, V-3)
- ⬜ Q-2 chưa trả lời: "bát thủ cầm" có phải Bát Đoạn Cẩm không; tạm làm theo mặc định (video chủ đề chỉ dùng ảnh, giáo trình giữ nguyên)

### M2g — Nơi lưu video (issue #51, 2026-11-29)

- ✅ Quyết định: Video mới không lưu trong repo `storage/videos/` mà chuyển sang `VIDEO_ROOT` (biến môi trường, mặc định `~/Documents/tiktok_video` ngoài repo) gồm 3 thư mục con: `product/` (review sản phẩm), `sport/` (bài tập / chủ đề Studio), `travel/` (du lịch). `storage/videos/` cũ vẫn được đọc fallback (Studio, `app.html` liệt kê cả hai nơi).
- ✅ Code hoàn tất: Module `video_paths.py` phân luồng lưu trữ; các tuỳ chọn DIR của `demo.py` và các script kiểm tra (`sandbox_render.py`, `audio_seams.py`, `transcript_check.py`, `review_frames.py`) chấp nhận tên thư mục ngắn hoặc đường dẫn cũ để tự tìm; `scripts/migrate_video_root.py` hỗ trợ dry run và `--yes`.
- ⬜ [Bạn] chạy scripts/migrate_video_root.py --yes sau khi merge (8 video: 6 product, 1 sport, 1 travel), rồi khởi động lại Studio

### M2h — Video có chuyển động (DR-0016, issue #50, 2026-11-30)

- ✅ GĐ 1, nhánh `feat/issue-50-video-motion` (77eceeb, chưa PR): `video_motion.py` dựng theo lớp: mỗi ảnh đổi cú máy tối đa 3,5 s (cảnh đầu đổi ở ~1,5 s), mọi chuyển cảnh là hoà tan 0,3 s, phụ đề chia cụm bật theo giọng, chữ đứng yên phủ sau khi nối. Mỗi cảnh nhận clip `canh_{i+1}.mp4` / `.mov` (bỏ file vào thư mục video); clip hỏng thì dùng ảnh, `[CLIP_SKIPPED]` + `clip_warning`. `VIDEO_MOTION=0` quay về kiểu cũ; tiếng "vút" **mặc định tắt** (`VIDEO_SFX=1` để bật, người dùng chốt 2026-11-30). Chi phí $0, 0 Gemini. Tester vòng cuối PASS; người dùng xem video xà bông v2: "80% OK". Chi tiết: DR-0016 § 13
- ✅ Sửa luôn 2 lỗi có sẵn trên `main`: tiếng ngắn dần so với hình (thời lượng lấy từ giải mã thật, cả kiểu cũ); xoá cảnh có cả `canh_N.png` và `canh_N.jpg` để sót một file gắn nhầm cảnh khác (khoá đổi tên có đuôi)
- 🟡 GĐ 2 (DR-0020, nhánh `feat/issue-50-studio-clip`, 2026-12-01): đã code xong — nút **Tải clip** / **Đổi clip** / **Bỏ clip** theo cảnh (kiểm clip lúc tải + câu tóm tắt), ô **Ảnh/clip đã có chữ sẵn** (`image_has_text`), banner `clip_warning`, nhắc video cũ & badge nhãn AI, timeout job Studio 20 phút (kill cả nhóm tiến trình); reviewer không có mục Chặn, tester D-30..D-47 + E-3 PASS (2026-12-03). Còn: người vận hành tự xem giao diện (phát clip thật, badge AI) và dựng thử một clip thật rồi nghe/xem video; xong thì PR
- ⬜ GĐ 3: áp cho video du lịch (dissolve DR-0015)
- ⬜ **[Bạn]** nghe/xem chuyển động trên thêm vài video; thử 1 clip quay bằng điện thoại
- ✅ Lỗi #54: đọc lặp. `demo._longest_pause` gắn cờ khoảng lặng giữa lời > `PAUSE_MAX_S` (2,0 s) → đọc lại 1 lượt; hết lượt chỉ cảnh báo, giữ clip. 42 clip thật: lặng dài nhất 0,9 s, 0 báo nhầm. Chưa nghe lại clip mẫu (thư mục đã xoá); clip cũ không quét lại; Whisper trước khi Chờ duyệt (E5-1) chưa làm
- Nợ kỹ thuật: cặp từ không ngắt phụ đề (`CAPTION_PAIRS`, `demo.py`) là danh sách cố định; RAM dựng video 12 cảnh bằng imageio-ffmpeg > 2 GB (bộ cũ cũng vậy); gộp `video_motion.py` với `clipkit.py`; CapCut chưa nhận clip `canh_N.mp4` và thời lượng cảnh lệch nhẹ so với `video.mp4`

### M2i — Video thơ Đường – Tống, không bán hàng (DR-0021, 2026-12-04)

- [x] DR-0021 đã được người dùng duyệt ngày 2026-12-05 (dòng trạng thái trong file DR vẫn ghi "Chờ duyệt" vì DR đã merge là bất biến; lấy dòng này làm chuẩn)

- [x] `poetry.py` + `content/poetry/poems.json` (8 bài đợt 1) + tài nguyên trong `content/poetry/assets` (font, bàn tay, nhạc, tiếng bút)
- [x] Tab `Poetry` trên Google Sheet: danh sách ~40 bài, cột `dot` (đợt 1–4)
- [ ] Chạy `.venv/bin/python poetry.py --all` trên máy Mac (cần mạng cho edge-tts), xem lại 8 video
- [ ] Viết nội dung đợt 2 vào `poems.json`
- [ ] Nối duyệt/Drive/Studio cho thư mục thơ; tự ghi `status` về tab `Poetry`

### M2j — Gợi ý 3 kịch bản mở đầu + thêm ảnh sản phẩm (DR-0022, issue #87, 2026-12-05)

- [x] DR-0022 đã được người dùng duyệt ngày 2026-12-06
- [x] Code xong: `demo.py --suggest-json`, `POST /suggest-concepts`, 3 thẻ trên Studio, thêm ảnh SKU/mô tả; `scripts/selfcheck_concepts.py` OK
- [ ] **[Bạn]** thử 1 link TikTok đọc được trang đầy đủ (kiểm ảnh SKU/mô tả) và xem giao diện 3 thẻ trên Studio

### M2k — Hook cho video chủ đề và du lịch, đo theo kiểu hook (DR-0023, issue #89, 2026-12-06)

- [ ] DR-0023 chờ duyệt: gợi ý 3 hook cho form Bài tập; cột `hook_style` tab Travel (`question` | `answer_first`, câu trả lời có nguồn ở cảnh 2, giữ luật bridge C-0010-4); `post.txt` ghi `hook_style`
- [ ] **[Bạn]** Thử T-A (H2) / T-B (H4) / T-C (H7) theo DR-0023 § 2.1. Sau 48 giờ ghi vào § 4: cột Hook style lấy từ `post.txt`, Ghi chú theo mẫu `xem hết X% · giữ 3s Y% · For You Z%`. Chạy `--refresh-facts` trước nếu sau 2026-12-16

### M2l — Agent review kịch bản trên Studio (DR-0024, issue #91, PR #97 merge 2026-12-09)

- [x] Giai đoạn 1 xong: `script_review.py`, `demo.py --review`, `layout_rules.layout_hash`, Studio tự review sau job tạo/viết lại (và tạo du lịch) + nút "Review lại", lệnh `/script-review`. Chỉ gắn cờ vào `_script_review.json`, không sửa `script.json`, không chặn dựng/duyệt (C-0024-1)
- [x] `SCRIPT_REVIEW_AGENT` mặc định tắt (trống); `on` = `claude` (model `haiku`). Agent cô lập: không công cụ, env chỉ `PATH/HOME/LANG/TMPDIR/USER`, cwd tạm rỗng, không MCP/cài đặt; timeout 300 s, quá giờ `killpg` (C-0024-2, C-0024-5). Chi phí: 0 lượt Gemini/Groq; quota `claude -p` và `agy`: chưa rõ
- [x] Giai đoạn 2 (agent tạo ảnh AI) **bỏ**: Dev-0 (2026-12-06) cho thấy `agy` không tạo được file ảnh (DR-0024 § 13). Ảnh AI vẫn tạo tay trong Gemini app
- [x] Mod Claude Code `script-review` nháp (`~/.claude/dev-mods/…/script-review`) đã xoá, thay bằng bản trong Studio
- [ ] **[Bạn]** Đặt `SCRIPT_REVIEW_AGENT=on` trong `.env`, khởi động lại Studio cổng 8000 (tắt service cũ trước, `mo-studio.command` không thay service đang chạy), thử trên 1 video thật; ghi số cờ đúng/sai của 5 video đầu (R-3)
- [ ] Fallback Groq khi agent hay lỗi: cần DR mới sau khi đo tỉ lệ lỗi; chỉ nới tối đa 1 lượt Groq/lần review, C-0024-3 giữ tới khi DR mới duyệt
- [ ] Chạy `agy` thật có kiểm soát để chốt A-2 (`agy -p` không có công cụ ghi file: prompt đòi ghi file → không file nào được tạo). Chưa chốt thì không bật `SCRIPT_REVIEW_AGENT=agy`
- [ ] Xem UI các trạng thái chưa xem: Soạn bố cục, đang chạy / lỗi / bố cục cũ (stale), trang video du lịch, màn hình mobile 390 px
- [ ] Nợ kỹ thuật: gom bộ đọc `.env` vào một chỗ (`script_review._env` là bộ thứ ba)

### M2m — Studio tra lại video đã duyệt sau khi Drive xoá bản trên máy (DR-0026, issue [#103](https://github.com/chungkhoantony1983/tt-affiliate/issues/103), 2026-12-12)

- [x] DR-0026 đã duyệt và làm xong trên nhánh `feat/issue-103-approved-archive` (chờ merge). Gốc: `demo.move_to_drive` / `travel._move_to_drive` upload Drive xong thì `rmtree` thư mục; Studio chỉ liệt kê thư mục còn trên máy → video đã duyệt biến mất khỏi tab "Đã duyệt"
- [x] Trước khi xoá, máy ghi hồ sơ chữ vào `VIDEO_ROOT/_approved/<tên>/` (`script.json`, `post.txt`, `product.json`/`topic.json`/`facts.json`/`credits.txt` + `approved.json` có link Drive, giờ duyệt); ghi lỗi → `[ARCHIVE_FAILED]`, không xoá (C-0026-1). Studio: nhãn "Đã lưu trên Drive" trong tab "Đã duyệt", chỉ xem, nút "Mở video trên Drive" + "Chép chữ đăng kèm". 0 lượt Gemini/Groq, $0; `app.html`/`api/creator.py` không đổi. Tester D-1..D-12, E-1..E-4 PASS (DR-0026 § 13)
- [ ] **[Bạn]** Khởi động lại Studio cổng 8000 sau khi merge; duyệt 1 video với Drive thật, kiểm hồ sơ ở `~/Documents/tiktok_video/_approved` và link mở đúng thư mục
- [ ] Nợ: khôi phục hồ sơ cho video đã duyệt trước ngày triển khai từ Drive (Drive còn `script.json`, `post.txt`, `product.json`; cần token Drive, $0; Q-2). Nút xoá hồ sơ (Q-1), ảnh nhỏ cho hồ sơ (Q-3): chưa làm
- [ ] Nợ: sửa [#59](https://github.com/chungkhoantony1983/tt-affiliate/issues/59) có thể dùng `_approved/<tên>/approved.json` làm dấu "Drive OK" (file chỉ có khi upload thành công)
- [ ] Nợ: sau `[ARCHIVE_FAILED]` thư mục còn trên máy nhưng video đã lên Drive; bấm Duyệt lại ở luồng sản phẩm tải Drive lần nữa (`demo` không `replace_existing`) → có thể tạo thư mục Drive trùng (liên quan [#16](https://github.com/chungkhoantony1983/tt-affiliate/issues/16))
- [ ] Nợ: link Drive ở banner job (`studio.html` ~dòng 2517, `job.drive_link`) chưa kiểm tiền tố `https://drive.google.com/` như trang hồ sơ. Rủi ro thấp (nguồn là log của `demo.py`)
- [ ] Nợ (chore riêng, không nằm trong PR #103): miễn nhóm luật PDF SL-028/029/034/051 của `validate_rules.py` cho `backend/app/web/*.html` (Studio là trang web, không xuất PDF). Hiện mọi Edit trên `studio.html` bị hook chặn. Phải sửa ở SSoT nguồn của `/sync` vì `agent/scripts/sync.sh` ghi đè `hooks/`
- [ ] Giao diện hoãn (MKTG): tooltip phân biệt "Đã duyệt" / "Đã lưu trên Drive"; thumbnail riêng cho thẻ hồ sơ; câu báo trong tab trống rằng video duyệt trước ngày triển khai chỉ tìm được trên Drive

### M2n — Người dẫn AI kiểu Kallaway (DR-0025, issue [#95](https://github.com/chungkhoantony1983/tt-affiliate/issues/95), 2026-12-12)

- [x] DR-0025 đã duyệt 2026-12-12 ("Code, nhưng chưa chi tiền Hedra"). Code xong + 1 vòng sửa trên nhánh `claude/project-thread-p44lr7` (chờ PR): `presenter.py`, `presenter_lipsync.py`, 4 nhân vật `content/presenters/`, bộ dựng sản phẩm/chủ đề/du lịch/bài tập, Studio ô "Người dẫn AI". Reviewer vòng 2 + Tech Lead: không còn Chặn. Tester (cloud, provider giả): sản phẩm + chủ đề PASS; du lịch/bài tập chỉ qua selfcheck (DR-0025 § 13.4)
- [x] Chi phí: ô góc `goc` $0; xen kẽ chỉ tốn khi bấm "Tạo người dẫn nói" (`demo.py --presenter-lipsync`), ≈ $0,50/video ở 720p theo giá bên thứ ba (chưa kiểm); trần `PRESENTER_BUDGET_USD=10`/tháng (tạm). 0 lượt Gemini/Groq. Đã chi Hedra: **$0**
- [ ] **[Bạn]** Trả lời DR-0025 § 12: Q-4 (trần $/tháng), Q-10 (điều khoản Hedra), Q-11 (cho Dev-0 chi ≤ $1), Q-1 (IMG_6596 có cùng cô gái không; hiện đã bỏ), Q-5 (nút đổi giọng nữ cho du lịch), Q-6 (chữ "Người dẫn AI" trên mặt), Q-7 (nhân vật nữ cho sản phẩm)
- [ ] **[Bạn]** Chép ảnh nhân vật vào `~/Documents/tiktok_video/_nguoi_dan/<id>/` (đúng tên file trong JSON), xem ảnh hiện trên Studio. Chưa chép thì người dẫn không hiện
- [ ] **[Bạn + Dev, máy nhà]** Dev-0 (≤ 1 giờ, ≤ $1, khi muốn chi tiền): header auth, model id có khung 9:16, tên trường input/phản hồi, giá thật, giá tối thiểu mỗi job, thời gian chờ, job FAILED có bị trừ tiền không, miệng nói từ giây 0. Ghi vào DR-0025 § 13, sửa `HEDRA_*` trong `.env`. Sau đó E-7 (1 video sản phẩm P2) + MKTG xem khung hình, chỉnh toạ độ `crop`/`portrait`/`mouth` (hiện ước lượng theo mắt)
- [ ] Tester chạy lại E-2 du lịch/bài tập bằng CLI (provider giả) sau vòng sửa 1
- [ ] Việc sau: Studio cho video bài tập (hiện "Chỉ xem", P4 chỉ bật được bằng cách sửa tay `script.json → presenter`); nối `PRESENTER_AUTO` / `presenter.default_setting` khi tạo video mới (cần người dùng đồng ý); cắt đầu chương theo ranh giới cụm từ; trường `eyes` trong JSON
- [ ] Nợ kỹ thuật (Tech Lead): `_alpha_bands` chép ở `travel.py` + `exercise.py` → chuyển vào `presenter.py`; `PRESENTER_DIR/_cache` chưa có chính sách dọn (clip cũ theo khoá audio cũ); `split_filter` chưa `trim` nhánh phụ (+164 MB RAM, +11 % thời gian, chưa cần nếu máy ≥ 8 GB); Studio coi `PRESENTER_LIPSYNC=fake` là dùng được (không đặt `fake` trên máy nhà)

### M2p — Studio bố cục lại: tab + khung việc cần làm (DR-0030, issue [#148](https://github.com/chungkhoantony1983/tt-affiliate/issues/148), 2026-12-23)

- ✅ Dev + reviewer + tester + marketing xong (xem DR-0030 § Kết quả). Merge #148 trước, rebase #150.
- [ ] **[Bạn]** Kiểm trên iPhone thật (Safari): E-17 (ảnh HEIC từ Thư viện), D-29, D-30, nút nổi "▶ Xem video".
- [ ] Việc sau: thanh dưới 390 px phải vuốt ngang mới thấy "Dựng lại video"; thanh dưới 1000 px cao 115 px. Issue liên quan: #151 (edge-tts giọng nam `NoAudioReceived`), #152 (`_read_json` trả không phải dict làm `GET /videos` 500).

### M2q — Studio mở từ iPhone qua Tailscale (DR-0031, issue [#150](https://github.com/chungkhoantony1983/tt-affiliate/issues/150), 2026-12-23)

- ✅ Dev-0 đạt; Dev + Tech Lead (vòng 1 đã sửa) + Tester 0 FAIL, selfcheck OK (xem DR-0031 § Kết quả). Reviewer riêng không chạy (Tech Lead soát cùng diff). Chi phí $0 (Tailscale Personal).
- [ ] **[Bạn]** Sau merge: điền `.env` (`STUDIO_REMOTE_HOST`, `STUDIO_REMOTE_USERS`), restart Studio, `tailscale serve --bg 8000`, rồi kiểm trên iPhone thật: D-22 (ẩn nút "Tạo người dẫn nói") và E-1..E-11 (E-7 Thêm vào Màn hình chính, E-11 giữ thức sau 90 phút). Hướng dẫn: mục 3b `huong-dan-van-hanh-hang-ngay.md`. Merge #148 trước, rebase #150.
- [ ] Việc sau: launchd bật Studio khi khởi động Mac (Q-3); đánh giá TTS/lip-sync miễn phí thay Hedra (issue riêng).

### M2r — Hàng tôi đã mua: hình/clip tự quay (DR-0029, issue [#144](https://github.com/chungkhoantony1983/tt-affiliate/issues/144), 2026-12-25)

- ✅ Đợt 1a: tải tối đa 10 ảnh/clip tự quay khi tạo video, nhãn + ghi chú, 3 ô xác nhận, gán hình từng cảnh, bỏ GPS (xem DR-0029 § Kết quả).
- [ ] **[Bạn]** Thử với 1 món hàng thật: quay 3–5 clip bằng iPhone theo mục "Quay hàng đã mua" trong hướng dẫn, tạo 1 video, xem hình có khớp lời không.
- ✅ Nhận thẳng ảnh HEIC và clip MOV (HDR, tới 1 GB) của iPhone, tự đổi định dạng (issue [#160](https://github.com/chungkhoantony1983/tt-affiliate/issues/160), 2026-12-27).
- ✅ Video kiểu kể chuyện dùng được clip tự quay, ô chọn hình hiện khung hình của clip (DR-0035, issue [#164](https://github.com/chungkhoantony1983/tt-affiliate/issues/164), 2026-12-27).
- [ ] Đợt 1b "Trải nghiệm thật": issue [#158](https://github.com/chungkhoantony1983/tt-affiliate/issues/158).
- [ ] Nợ: CapCut chưa mang hình/clip tự quay (#124); dọn `_trash` > 30 ngày; Duyệt lại sau lỗi Drive tạo file trùng (`replace_existing=True`).

### M2o — Studio tạo video du lịch bằng câu hỏi mới (DR-0028, issue [#136](https://github.com/chungkhoantony1983/tt-affiliate/issues/136), 2026-12-12)

- [x] Ô "Du lịch Việt Nam" có chế độ "Nhập câu hỏi mới" (không cần Sheet) bên cạnh "Chọn từ tab Travel"; Studio kiểm link nguồn trước khi chạy, ghi CSV một dòng rồi chạy `demo.py --travel --csv`, chạy thẳng tới Chờ duyệt. `travel.py`/`demo.py` không đổi. $0, 0 lượt Gemini; 1–4 lượt Groq/video như `--travel --sheet`
- [ ] **[Bạn]** Khởi động lại Studio cổng 8000 sau khi merge; tạo 1 video với câu "Do Canadians need a visa for Vietnam?" + link `https://travel.gc.ca/destinations/vietnam` (E-1 của DR-0028, tốn Groq free)
- [ ] Nợ (R-2, Q-2): `scripts/travel_daily.py` chỉ đếm video chờ duyệt theo tab Travel, không thấy video tạo bằng câu hỏi mới. Mở issue nếu dùng cả lịch 07:00 lẫn form thường xuyên
- [ ] Nợ (R-4): `travel_daily.py` chạy ngoài khoá job Studio, có thể dựng song song với job Studio (có từ #63)
- [ ] Sau: soạn bố cục cho video du lịch (thêm/xoá/đổi chỗ cảnh), gộp với DR-0017 GĐ 3

### M3 — Đăng & học từ dữ liệu
- [ ] Đăng tay 10 video đầu, gắn sản phẩm, ghi kết quả vào §4
- [ ] Sau 2 tuần: rút ra ngách / kiểu hook / thời lượng thắng → cập nhật tiêu chí chấm điểm ở M1

### M4 — TikTok API (khi app được duyệt)
- [x] Đăng ký app TikTok for Developers, verify domain (3 file `tiktok*.txt`)
- [x] Terms / Privacy trên GitHub Pages
- [x] Xác minh URL prefix `https://chungkhoantony1983.github.io/tt-affiliate/` (file `tiktokYUeX…txt`)
- [x] Trang `app.html` + dịch vụ local `backend/app/creator_main.py`: đăng nhập TikTok, xem video, gửi vào inbox. Mới test với TikTok giả, chưa test với sandbox thật
- [ ] Cấu hình sandbox, chạy thử, quay demo theo `docs/operations/tiktok-demo-recording.md`
- [ ] ⛔ TikTok duyệt app. Kiểm tra trạng thái trên developers.tiktok.com
- [ ] Đăng thử 1 video. App chưa qua audit chỉ đăng được ở chế độ **private (SELF_ONLY)**
- [ ] Thay `publish_to_tiktok()` giả lập trong `demo.py` bằng `tiktok_service.py`
- [ ] Lấy stats tự động thay cho ghi tay

### Để sau
- Backend FastAPI / Celery / N8N tự động hoá: chỉ làm khi M1–M3 chứng minh có đơn
- Dashboard

---

## 3. Việc tiếp theo (làm ngay)

1. ~~Lấy `GROQ_API_KEY` → tạo `.env`~~ ✅
2. **[Bạn]** M0: kiểm tra điều kiện TikTok Shop Affiliate, bật showcase, thêm 1 sản phẩm vào showcase
3. **[Bạn]** Điền sản phẩm đó vào `products.csv` (kèm 2–3 ảnh)
4. Chạy `demo.py --csv products.csv` → đăng tay theo `post.txt` → **video đầu tiên lên sóng**

---

## 4. Nhật ký video đã đăng

| Ngày | Sản phẩm | Hoa hồng | Hook style | Thời lượng | Views (48h) | Click giỏ hàng | Đơn | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| 2026-10-20 | OMNIEAR tai nghe khuếch đại âm thanh | ? | story (con gái + mẹ) | 23.4s | | — (chưa gắn được giỏ hàng) | | Kênh SDC. Đăng tay, đã gắn nhãn AI. Thiếu mục "Sản phẩm" khi đăng → tài khoản chưa bật affiliate |
| 2026-11-11 | Bột mè đen | 10% | simple, giọng Gemini nữ Sài Gòn | 19.3s | | | | Đã hiện giỏ hàng |

---

## 5. Vấn đề / quyết định đang mở

- **Không thấy mục "Sản phẩm" khi đăng (2026-10-20) dù tài khoản đã bật affiliate:** nghi do OMNIEAR chưa có trong showcase, hoặc người bán chưa mở hoa hồng affiliate cho sản phẩm này (sản phẩm đang chạy quảng cáo chưa chắc mở affiliate).
- **Đăng tự động:** API không gắn được giỏ hàng → hướng chọn: API đẩy video vào hộp thư nháp theo lịch + gắn sản phẩm tay ~30s/video. Trước mắt dùng TikTok Studio web để hẹn giờ.
- **Lấy dữ liệu sản phẩm TikTok Shop:** trang sản phẩm chặn bằng captcha khi truy cập tự động → không lấy được giá, ảnh phụ, mô tả. Link chia sẻ (`vt.tiktok.com/...`) chỉ cho tên + 1 ảnh (trong tham số `og_info`). Tạm thời: giá + thêm ảnh điền tay vào `products.csv`. Đổi đuôi URL ảnh thành `~tplv-aphluv4xwc-origin-jpeg.jpeg` để lấy ảnh gốc 2048px.
- **Sản phẩm nhạy cảm (sức khỏe):** điền ràng buộc vào cột `notes` (vd OMNIEAR: không phải thiết bị y tế, không chữa lãng tai). Luôn đọc lại script trước khi đăng.
- **Ảnh AI:** Pollinations miễn phí không dùng được (ảnh 576px, có watermark, sai prompt, sau đó trả 402). Đã chọn Gemini API (khoảng 0.04 USD/ảnh nếu hết free tier).
- **Không dùng nhân vật phim / người nổi tiếng:** vi phạm bản quyền / hình ảnh cá nhân, TikTok có thể gỡ video hoặc khoá tính năng affiliate. Chỉ dùng nhân vật AI tự tạo + bật nhãn "Nội dung do AI tạo".
- **Groq hiện chỉ có** `gpt-oss-120b`, `gpt-oss-20b`, `qwen/qwen3.8-27b` cho text (kiểm tra 2026-10-20).
- **Gắn giỏ hàng qua API:** theo tài liệu công khai, Content Posting API không có tham số gắn sản phẩm TikTok Shop. Nghĩa là dù API được duyệt, bước gắn sản phẩm vẫn phải làm tay trong app. Cần kiểm tra lại khi có quyền truy cập.
- **Backend đã merge từ bản update (2026-11-05):** adapter e-commerce (Shopee, Lazada, Google Sheets), TikTok OAuth, API `ecommerce`/`pipeline`/`social`, specs đổi tên `shopee-sync` → `ecommerce-sync`, `tiktok-publish` → `social-publish`. Mới kiểm tra import (18 route), chưa test với Postgres/Redis/API thật.
- **Shopee tạm dừng (quyết định 2026-11-05):** ưu tiên TikTok, không làm thêm gì liên quan Shopee. Code giữ lại nhưng tắt: `SHOPEE_ENABLED=false`, nút dashboard bị vô hiệu, `scripts/run_perfume.py`, `scripts/run_suitcase.py`, `scripts/test_workflow.py`, `scripts/test_pw.py` thoát ngay khi chạy. Khi làm lại: bật cờ và gỡ dòng `raise SystemExit` ở đầu các script.
- **Quyết định nghiệp vụ (từ session 2026-06-26):** niche Nhà cửa, Công nghệ, Đồ bếp, Phụ kiện ô tô · giá mục tiêu 100K–500K ₫ · commission ≥10% · budget 1–2 triệu ₫/tháng × 6 tháng.
- **TikTok app review (từ session 2026-06-26):** quy trình mới ở `docs/operations/tiktok-demo-recording.md`. Chỉ xin 2 scope: `user.info.basic`, `video.upload`, không dùng `video.publish`. Ghi chú cũ lưu ở tag `archive/docs-sa-requirement-design`.
- **TikTok app review bị từ chối (ghi nhận 2026-12-28):** TikTok chỉ duyệt sản phẩm thương mại mở cho người dùng khác, không duyệt công cụ cá nhân / chạy local. Sửa mô tả hay quay lại demo không giải quyết được. Đăng bằng tay qua Drive/AirDrop (vận hành, Bước 6 cách A). Quyết định: không xin duyệt lại; video không bán hàng tự đăng qua Buffer (DR-0037, #169), video bán hàng đăng tay.
- [ ] **[Bạn]** Nối Buffer và thử 1 video thật (vận hành, mục 3c), đúng rồi mới bật `BUFFER_AUTO_POST=1`
- **Studio duyệt & sửa video (DR-0001, 2026-11-12) + Tạo video sản phẩm mới trên Studio (DR-0007, 2026-11-14):** trang riêng `/studio` do service `creator_main` phục vụ, không đụng `app.html` (đang xét duyệt). Hỗ trợ tạo video mới từ link TikTok Shop hoặc dòng trên Google Sheet (`>= 2`), xem trước thông tin (`og_info` fallback khi bị chặn), tải tối đa 3 ảnh sản phẩm đầu vào, nhập/sửa giá có đọc số thành chữ tiếng Việt (ghi đè lên Sheet và kịch bản AI). Mọi xử lý video vẫn ở `demo.py` (`--create-json`, `--sheet-row`, `--render-only`, `--approve`, `--revoice-all edge`). Sửa lời đọc chỉ đọc lại câu đã sửa, bằng đúng bộ giọng của video; Gemini lỗi thì không đổi audio nào. Mỗi câu sửa trên video Gemini tốn 1 lượt, tạo video mới tốn ~4 lượt (10/ngày).
- **Đội vai trò AI (2026-11-12):** subagent `ba`, `dev`, `reviewer`, `tester`, `marketing` trong `agent/agents/`. Lệnh `/feature` (làm tính năng theo vai trò, có cổng duyệt DR) và `/video-review` (marketing review video trước khi duyệt). Đặt ở `agents/` và `commands/` vì `/sync` xoá mọi skill lạ trong `agent/skills/`. Các skill SSoT `/task`, `/fix` bị kẹt vì `workflow_step.py` thiếu module `automation_engine`. Lần chạy thử marketing trên video Bột mè đen phát hiện khung CTA "BẤM GIỎ HÀNG VÀNG" rộng gần hết màn hình, lấn sang cột nút bên phải của TikTok (đề xuất cho Dev, chưa sửa).
- **Duyệt trước khi dựng (DR-0011, đã duyệt 2026-11-19):** cổng duyệt kịch bản / ảnh nhân vật / hình từng cảnh trên Studio TRƯỚC khi đọc giọng và dựng, cho video sản phẩm, bài tập, du lịch. Làm theo thứ tự du lịch → sản phẩm → bài tập, hạ tầng chỉ sau khi PR #17 merge. `--skip-approval` vẫn dừng ở cổng kịch bản (bỏ hết cần `--no-gates`). Chi tiết: `docs/decision-records/DR-0011-duyet-truoc-khi-dung.md`.
- **Gộp MCP CapCut (2026-11-28):** bỏ `tools/capcut_mcp/` (PR #35: chưa code nào gọi, chưa thử trên CapCut thật, cần Python 3.10 + `mcp` 2.x), giữ `tools/capcut-mcp` (DR-0013). Mã của bản bỏ vẫn xem được trong git tại commit `b8e0fef`. **Nợ kỹ thuật** (chuyển dần từ bản bỏ sang `tools/capcut-mcp`, viết lại theo `mcp` 1.x): (a) test pytest cho phần ghi draft; (b) ghi JSON draft kiểu ghi tạm rồi `os.replace` kèm sao lưu `.bak-<time>`; (c) phụ đề SRT (`srt.py`, `add_subtitles`); (d) đọc lại draft (`inspect_capcut_draft`/`get_timeline`), giới hạn đường dẫn trong thư mục `com.lveditor.draft`; (e) báo lỗi rõ khi gặp draft JianYing mã hoá. Rủi ro: pycapcut 0.0.4 + `skeleton_v9` gắn với CapCut 9.8, CapCut tự nâng bản có thể hỏng.
  - [ ] **[Bạn]** Thử 1 draft ngắn trên máy có CapCut, ghi lại bản CapCut và kết quả (mở được / bị từ chối)
- **Skill cho agent vai trò (DR-0004, nhánh `feat/agent-skills`, chưa merge):** 4 skill mới trong `agent/commands/` (`sandbox-render`, `audio-check`, `voice-rules`, `dr-draft`) + 3 script `scripts/sandbox_render.py`, `scripts/audio_seams.py`, `scripts/transcript_check.py`. Chi phí $0, 0 lượt Gemini (Groq Whisper miễn phí). **Trạng thái 2026-11-19: đã sửa vòng 1 và vòng 2, reviewer + tester kiểm lại đạt (7/7 ca), chờ V-1 và PR.** Quyết định vòng 1: `sandbox-render` chưa nhận thư mục travel (báo rõ), `transcript_check` từ chối thư mục travel, kết quả đo bản sao tách khỏi video thật, `post_txt_created` thay `post_txt_in_copy`, sửa frontmatter `travel-review.md` để nạp được skill. Chưa kiểm V-1 (nạp sẵn thực tế). Đồng bộ `.agents/` (Antigravity) để issue riêng [#27](https://github.com/chungkhoantony1983/tt-affiliate/issues/27). Số DR trống tiếp theo (quét 2026-11-19): **0013**.
  - [x] Nợ kỹ thuật: `sandbox-render` hỗ trợ thư mục travel (chạy `demo.py --render-only` bằng subprocess với cùng `SAFE_ENV`; cần soát trước `travel.main_existing` không ghi Sheet/Drive). Ước lượng của người điều phối: khoảng 1–2 giờ (đã làm 2026-11-28, issue #46)
  - [x] Nợ kỹ thuật: `scripts/review_frames.py` dùng cùng `output_dir()` như `audio_seams.py` (bản sao ghi vào `<thư mục>__sandbox/`); hiện khung hình của bản sao ghi đè khung hình của video thật cùng tên (đã làm 2026-11-28, issue #46)
  - [ ] Nợ kỹ thuật: renderer ghi `scene_start` / `scene_dur` vào `script.json` để `audio_seams.py` khỏi tự dựng lại mốc cảnh; gộp các hàm `parse_scenes` đang trùng
  - [x] Nợ kỹ thuật: `transcript_check.py` hỗ trợ tiếng Anh cho video travel (đã làm 2026-11-28, issue #46)
  - [ ] Bug [#57](https://github.com/chungkhoantony1983/tt-affiliate/issues/57): (1) edge-tts không có timeout cho từng lần thử (vòng thử trong `demo.py`, dòng 806–815 sau khi rebase lên 4e348dc), mạng treo thì lệnh treo; (2) `--revoice-all edge` hỏng giữa chừng để lại thư mục trộn giọng cũ và mới, trái C-0001-1
- **Studio chủ đề khác + sửa bố cục (DR-0014, issue #38, 2026-11-25, PR 1 xong):** nợ kỹ thuật chưa làm trong #38:
  - [ ] Phần du lịch từ Studio (DR-0014 Q-5): PR sau
  - [ ] Hoãn (2026-11-25): giọng ElevenLabs có cảm xúc làm lựa chọn thứ 3 khi tạo video. Gói Free chỉ phi thương mại + phải ghi nguồn; cần gói trả phí (Starter, giá xem trang chính thức) mới đăng video thật. Làm khi người vận hành mua gói và chốt vai trò (lựa chọn thứ 3 hay thay Gemini) + cách thêm cảm xúc (AI viết ở bước kịch bản hay thẻ theo cảnh)
  - [ ] Bug [#39](https://github.com/chungkhoantony1983/tt-affiliate/issues/39): `demo.py --csv` (hàng loạt) chỉ bỏ qua `done`/`skip`, nên dòng `script_review`/`review` bị làm lại (`load_products_csv`); `--sheet` không bị. Có từ trước, không do #38
  - [ ] Nợ kỹ thuật (Tech Lead #7): tải ảnh lên Studio đọc cả body (tối đa 15 MB) vào bộ nhớ một lần; nên đọc theo luồng
  - [ ] Nợ kỹ thuật: lần đọc giọng **đầu tiên** của `--continue` bị ngắt đúng sau khi đọc giọng ra file tạm và trước khi ghi nhật ký (cửa sổ rất hẹp) thì lần sau đọc lại các câu đó, tốn lại lượt Gemini (techlead đo được: 2 câu = 2 lượt)
  - [ ] Bug [#60](https://github.com/chungkhoantony1983/tt-affiliate/issues/60) (Tester N-5): sổ lượt Gemini (`storage/gemini-tts-usage.json`) tính theo đường dẫn của `demo.py`, test chạy từ thư mục tạm vẫn ghi vào sổ thật
  - [x] Bug [#58](https://github.com/chungkhoantony1983/tt-affiliate/issues/58) + [#55](https://github.com/chungkhoantony1983/tt-affiliate/issues/55): job tạo lỗi để lại thư mục Studio không thấy (vd `storage/videos/20261119_232612_ten-san-pham/`: `audio_3.mp3` 0 byte, không có `script.json`); thư mục "Đang soạn bố cục" bỏ dở tăng mãi (mỗi thư mục tối đa 10 ảnh × 15 MB). Cần nút "Bỏ video" (DR-0011 Q5, người dùng để sau) và nhãn "Tạo lỗi" trên Studio. #55 (2026-11-30): đã có nút "Xoá video" (chuyển vào `VIDEO_ROOT/_trash/`) cho thư mục Studio nhìn thấy; thư mục tạo lỗi không hiện và nhãn "Tạo lỗi" vẫn còn
  - [x] Bug [#58](https://github.com/chungkhoantony1983/tt-affiliate/issues/58): `api/studio.py` chạy `Popen` không giới hạn thời gian, không có nút huỷ; Groq/edge-tts treo mạng thì job "đang chạy" mãi, mọi nút trả 409. Cần nút "Dừng việc đang chạy" (SIGTERM, dọn dở theo nhật ký đổi tên của DR-0014 C-0014-11)
  - **#58 xong 2026-12-12 (DR-0027, nhánh `fix/issue-58-studio-job-lock-cancel`, chờ merge):** khoá `storage/studio-logs/job.pid` bền qua restart (Tech Lead T-1), nút "Dừng" + `POST /job/cancel` (T-3, không có khi Duyệt), nhãn "Tạo lỗi" cho thư mục không `video.mp4`/không `stage`, chỉ xem/xoá. Tester E-3 trình duyệt PASS. Lưu ý: thư mục chỉ hiện "Tạo lỗi" khi không đổi > 20 phút (thư mục vừa bị Dừng phải chờ). Tự kiểm: `scripts/selfcheck_studio_job.py`. Hướng dẫn vận hành: #113 (PR #135).
  - [ ] Nợ kỹ thuật (DR-0027 → [#117](https://github.com/chungkhoantony1983/tt-affiliate/issues/117) hàng đợi job): so giờ bắt đầu tiến trình (`ps -o lstart`) với `started_at` để loại pid tái dùng; giữ trạng thái job mồ côi tới khi pid chết thật; bộ điều phối chạy định kỳ thay cho kiểm theo request + khoá dạng danh sách
- **Người dẫn AI kiểu Kallaway (DR-0025, issue #95):** 2026-12-12 đã duyệt và code xong, chưa chi tiền Hedra; theo dõi ở mục M2n. Câu hỏi mở còn lại: DR-0025 § 12 (trần $, điều khoản Hedra, Dev-0).
- `.env.example` vẫn liệt kê `OPENAI_API_KEY`, `ELEVENLABS_API_KEY` (phương án C). Giai đoạn này chỉ cần Groq.
