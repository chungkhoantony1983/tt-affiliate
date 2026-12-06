# DR-0023: Mở đầu (hook) cho video chủ đề và video du lịch, ghi kiểu hook để đo

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| 📋 Đề xuất (Chờ duyệt) | 2026-12-06 | BA (Issue #89) | |

Capability: `video-render` (Studio, video chủ đề), `travel-content` · GitHub issue: #89 · Nhánh: `feat/issue-89-hook-travel-sport` · Cấp: L

Số DR: đã fetch và quét mọi ref local/remote và mọi worktree ngày 2026-12-06; số lớn nhất là DR-0022, nên dùng DR-0023.

## 1. Bối cảnh

- **Vấn đề gốc**: video du lịch "Do Canadians / Americans need a visa to visit Vietnam?" có dưới 100 lượt xem sau 3 ngày và khoảng 2% người xem hết (số người vận hành báo, `storage/analytics/hook-visa-diagnosis-2026-12.md`). Chẩn đoán của marketing (ý kiến, chưa có số kiểm chứng): hook chỉ là câu hỏi tra cứu, cảnh 2 là câu đệm không có thông tin (luật bridge C-0010-4), nên khoảng 5 giây đầu chưa cho người xem điều gì.
- **Đã có**: DR-0022 gợi ý 3 kịch bản mở đầu, nhưng **chỉ cho video sản phẩm**. `_scenes_prompt` bỏ `concept` khi `kind == "topic"`; `run_topic` không nhận `concept`. Ở travel, `build_script` luôn đặt lời hook bằng nguyên văn câu hỏi, `hook_text()` lấy chữ hook từ câu hỏi, và `write_script` bắt Groq viết 1 bridge ngay sau hook.
- **Chưa có**: cách ghi lại video nào dùng kiểu hook nào. `generate_script` của video sản phẩm có ghi `hook_style` vào `script.json`, video chủ đề và video du lịch thì không. Thư mục video bị xoá sau khi tải lên Drive, nên post-analytics không đọc lại được `script.json` ở máy.
- **Studio du lịch**: Studio có ô chọn dòng tab Travel (`POST /create-travel`, rồi chạy `demo.py --travel --sheet --sheet-row N`), dựng luôn tới Chờ duyệt, **không** có form nhập nội dung hay bước Soạn bố cục.
- **Ràng buộc ngoài**: không đổi `app.html` (C-0001-4, app TikTok đang xét duyệt). Shopee đang tạm dừng. Video du lịch và video chủ đề không bán hàng (không giỏ hàng, không `#tiktokshop`).
- **Chi phí** (theo P02):

| Việc | Tốn gì | Nguồn |
|------|--------|-------|
| Gợi ý 3 hook cho video chủ đề | 1–2 lượt Groq (free) mỗi lần bấm, như DR-0022 | `demo.suggest_concepts` (`range(2)`) |
| Kiểu hook du lịch | 0 lượt thêm: vẫn đúng 1 lượt `write_script` (cộng lượt thử lại khi kiểm lỗi, như hiện nay) | `travel.write_script` |
| Ghi `hook_style`, dòng trong `post.txt` | $0 | — |
| Giọng | không đổi: travel chỉ dùng edge-tts, chủ đề mặc định edge; 0 lượt Gemini | CLAUDE.md |

Tổng: **$0, 0 lượt Gemini**.

## 2. Quyết định

**Video chủ đề: dùng lại nguyên cơ chế gợi ý 3 hook của DR-0022 (thêm prompt riêng cho chủ đề, không bước chọn ảnh). Video du lịch: không dùng Groq gợi ý hook. Thêm cột tuỳ chọn `hook_style` ở tab Travel, có 2 giá trị an toàn với dữ kiện. `question` (mặc định) giữ như hiện nay. `answer_first` bỏ bridge sau hook để cảnh 2 là câu trả lời có nguồn. Luật bridge C-0010-4 và luật "lời hook = câu hỏi nguyên văn" giữ nguyên. Ghi `hook_style` vào `script.json` và `post.txt` của mọi loại video, người vận hành chép sang TODO.md § 4 khi đăng.**

| # | Quyết định |
|---|-----------|
| Q-1 | `demo.py --suggest-json FILE`: khi JSON có `kind: "topic"`, dùng prompt chủ đề. Đầu vào là tên chủ đề, người xem, sườn và lưu ý. Kiểu hook vẫn thuộc `CONCEPT_STYLES`. Luật: không hứa chữa bệnh hay hiệu quả cơ thể; không số nào ngoài sườn/lưu ý; không giỏ hàng, giá hay mua hàng; hook phải khớp một ý có trong sườn. `image_prompt` luôn để rỗng. |
| Q-2 | `POST /suggest-concepts` nhận thêm `kind`, `audience`, `outline`. Với `topic` thì bắt buộc tên 1–120 ký tự và sườn hợp lệ theo `layout_rules.check_outline`, sai thì trả 400 trước khi gọi Groq. Studio form "Bài tập, mẹo, kiến thức" có nút "Gợi ý 3 kịch bản mở đầu" và 3 thẻ như DR-0022, **không** có bước chọn ảnh mở đầu. Bấm "Dùng kịch bản này" thì `concept` đi cùng `POST /create`. |
| Q-3 | `_create_topic` gửi `concept` (đã qua `_clean_concept`) sang `run_topic`; `run_topic` lưu vào `product.json → concept`. `_scenes_prompt` đưa `_concept_block` vào cả video chủ đề, khi viết lại cả bài hoặc khi cảnh đầu nằm trong danh sách cần viết. |
| Q-4 | `script.json → hook_style`: có `concept` thì lấy `concept.hook_style` (ghi đè giá trị Groq tự ghi), video chủ đề không chọn thì để `""`. Video sản phẩm không chọn thì giữ giá trị Groq trả như hiện nay. |
| Q-5 | Tab Travel có thêm cột tuỳ chọn `hook_style`, được nhận `""`/`question` hoặc `answer_first`. Cột này vào `TRAVEL_OPTIONAL_COLUMNS` như `series`, nên tab cũ không có cột vẫn chạy. Gặp giá trị lạ thì dừng dòng đó với thông báo tiếng Việt, chưa gọi Groq, chưa tạo thư mục. Giá trị được ghi vào `topic.json → hook_style` và `script.json → hook_style`, ô trống ghi `question`. |
| Q-6 | Với `answer_first`: (a) prompt `write_script` đổi mục 2 thành "No bridge after the hook. The first answer comes right after the hook; its first sentence gives the direct answer (yes/no, the amount or the condition) from its cited fact". (b) Code `_shape_story` **bỏ mọi bridge có beat `hook`** dù Groq có viết, không tin Groq. (c) Bridge trước beat `b` vẫn được phép, vẫn theo C-0010-4. Lời hook vẫn là câu hỏi nguyên văn; chữ hook vẫn do `hook_text()` tính. |
| Q-7 | Khi audio hook dài quá 3,0 giây, log in `[HOOK_LONG] <số giây>` (chỉ cảnh báo, không chặn), vì câu trả lời của `answer_first` chỉ bắt đầu sau câu hỏi. |
| Q-8 | `post.txt` (sản phẩm, chủ đề, du lịch) có thêm một dòng `Kiểu mở đầu (hook_style): <giá trị>. Ghi vào TODO.md § 4 khi đăng.` |
| Q-9 | Studio, ô chọn câu hỏi du lịch: dòng có `hook_style = answer_first` hiện thêm "(mở đầu: trả lời ngay)", giống cách đang hiện series. Không thêm ô chọn mới. Muốn đổi kiểu thì sửa ô trên Sheet. |

### 2.1 Thử A/B (theo H2 / H4 / H7 của marketing)

Mỗi video chỉ đổi một yếu tố. Đọc số cùng mốc 48 giờ, không đổi giờ đăng trong cả đợt thử.

| Thử | Câu hỏi (cột `question`) | `hook_style` | Mẫu | So với |
|-----|--------------------------|--------------|-----|--------|
| T-A | "Canadian passport. Vietnam. Do you need a visa?" | `question` | H2: câu hỏi hẹp (người vận hành viết, không cần code) | Video visa cũ |
| T-B | Câu hỏi về phí e-visa, ≤ 10 từ | `answer_first` | H4: cảnh 2 nói ngay số tiền và số ngày có trong quote | T-A |
| T-C | "How long must your passport last for Vietnam?" | `answer_first` | H7 | T-B (cùng kiểu, khác chủ đề) |

Dữ kiện visa trong seed được kiểm ngày 2026-11-16 và là volatile. Sau 2026-12-16 thì `--approve` exit 6 (C-0002-2), phải chạy `--refresh-facts` trước khi làm T-B/T-C. Mẫu H3, H6, H8 bị **khoá** vì chưa có nguồn tier 1. Video chủ đề: 3 video cùng bài tập, mỗi video chọn một thẻ kiểu khác nhau (S1 relatable / S2 question / S3 bold_claim).

### 2.2 Cách đo

- Ghi vào TODO.md § 4, mỗi video một dòng. Cột "Hook style" lấy từ dòng `hook_style` trong `post.txt`. Cột "Views (48h)" lấy từ TikTok Studio. Cột "Ghi chú" theo mẫu `xem hết X% · giữ 3s Y% · For You Z% · TB/thời lượng W%`; số nào TikTok Studio không có thì ghi "chưa có".
- Chưa đủ 3 video mỗi nhóm thì post-analytics ghi "chưa đủ dữ liệu", không kết luận. Skill post-analytics đã đọc `script.json → hook_style` và TODO.md § 4, không cần sửa code.

## 3. Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| P1 | Chủ đề: dùng lại DR-0022. Du lịch: cột `hook_style` với 2 kiểu an toàn, bỏ bridge sau hook khi `answer_first` | ⭐ | Nhỏ nhất. Không đổi luật dữ kiện nào: hook không mang dữ kiện mới, câu trả lời ở cảnh `answer` vẫn qua `fact_check` / C-0002-4 / C-0002-2 / soát lời DR-0018. $0 |
| P2 | Du lịch cũng gọi Groq gợi ý 3 hook tự do | Loại | Lời hook đang bị khoá bằng câu hỏi nguyên văn. Hook tự do có thể nói "many travelers…" hay chứa số, nên phải gắn `fact_ids` và kiểm số cho hook, tức đổi luật hook. Thêm 1–2 lượt Groq mỗi video. Studio du lịch không có bước dừng để chọn thẻ (dựng luôn) |
| P3 | Đổi C-0010-4: cho bridge mang dữ kiện ("trả lời sớm" ở bridge) | Loại | Bridge sẽ phải có `fact_ids`, kiểm số và kiểm tier, không khác gì một cảnh `answer`. Cho cảnh `answer` lên vị trí 2 thì đạt cùng mục tiêu mà không nới luật nào |
| P4 | Thêm bước Soạn bố cục cho travel để chọn hook trước khi dựng | Loại (để sau) | Đó là DR-0015 GĐ 3 (chưa làm), quá lớn cho một thử A/B |

## 4. Thay đổi cấu trúc

| Dữ liệu / file | Trước | Sau | Lý do |
|----------------|-------|-----|-------|
| `--suggest-json` input | chỉ sản phẩm | thêm `kind: "topic"` + `audience`, `outline` | Q-1 |
| `product.json` (topic) | không có `concept` | `concept` (tuỳ chọn) | Q-3 |
| `script.json` | `hook_style` chỉ ở video sản phẩm (Groq tự ghi) | mọi loại; chủ đề/sản phẩm theo `concept`; travel `question`/`answer_first` | Q-4, Q-5 |
| Tab Travel | cột tuỳ chọn `series` | thêm cột tuỳ chọn `hook_style` | Q-5 |
| `topic.json` | — | `hook_style` | Q-5 |
| `post.txt` | — | 1 dòng `hook_style` | Q-8 |

Luồng travel khi `answer_first`: hook (câu hỏi) → answer a1 (câu đầu trả lời thẳng) → … → [bridge b] → answer b → teaser/outro.

## 5. Kế hoạch công việc

Hai nhóm Dev không sửa chung file, chạy song song được.

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | DR này, TODO.md | BA | issue #89, chẩn đoán MKTG | DR-0023 | `docs/decision-records/` |
| 2 | Nhóm A (chủ đề): Q-1, Q-3, Q-4 phía `demo.py`; Q-2 API + Studio form chủ đề; Q-8 cho `demo.py` | Dev | DR § 2 | code + mở rộng `scripts/selfcheck_concepts.py` (prompt chủ đề, `_scenes_prompt` topic có concept, `hook_style` ghi đè) | `demo.py`, `backend/app/api/studio.py`, `backend/app/web/studio.html`, `scripts/selfcheck_concepts.py` |
| 3 | Nhóm B (du lịch): Q-5, Q-6, Q-7, Q-8 cho travel; Q-9 nhãn Studio (chỉ hàm `travelFormMarkup`, `list_travel_rows`) | Dev | DR § 2 | code + self-check `_shape_story` với `answer_first` (script giả) | `travel.py`, `product_sources.py`, `studio.html` (một hàm), `studio.py` (một hàm) |
| 4 | Soát diff theo bảng D, C-0010-4, C-0002-1/2/4, C-0001-2/3 | Reviewer | diff | báo cáo | — |
| 5 | Soát validate đầu vào `/suggest-concepts` (kind/outline), timeout subprocess | Tech Lead | diff `studio.py` | báo cáo | — |
| 6 | Test bảng D trên bản sao, Groq giả hoặc thật (free), edge-tts, không Drive/Sheet thật | Tester | DR § 7 | báo cáo | thư mục tạm |
| 7 | Review 3 thẻ chủ đề (không hứa y tế); review 1 video `answer_first` theo T1–T12 | MKTG | video bản sao | `marketing-review.md` | — |
| 8 | Ghi Kết quả, cập nhật SSoT § 8 | BA | báo cáo các vai | DR, docs | — |
| 9 | Làm T-A/T-B/T-C, ghi số 48 giờ vào TODO.md § 4 | Người vận hành | § 2.1 | số liệu | Sheet, TikTok Studio |

## 6. Ràng buộc mới

| ID | Ràng buộc | Lý do | Phạm vi | Điều kiện gỡ |
|----|-----------|-------|---------|--------------|
| C-0023-1 | Video du lịch: lời hook luôn là câu hỏi nguyên văn, chữ hook luôn do `hook_text()` (hoặc `series.hook_text`) tính, với mọi `hook_style`. Hook không có `fact_ids` | Hook không bao giờ mang dữ kiện chưa kiểm | `travel.py` | DR mới cho phép hook có `fact_ids` và qua kiểm số/tier |
| C-0023-2 | `answer_first` chỉ bỏ bridge beat `hook` bằng code; không nới C-0010-4. Câu trả lời sớm luôn nằm trong cảnh `answer` (qua C-0002-1, C-0002-2, C-0002-4, DR-0018) | Trả lời sớm mà không đổi luật dữ kiện | `travel.py` | — |
| C-0023-3 | `hook_style` travel chỉ nhận `question` hoặc `answer_first`; giá trị lạ thì dừng dòng đó trước khi gọi Groq | Không có kiểu hook ngầm, đo được | `travel.py` | DR mới thêm kiểu (vd H3/H6/H8 khi có nguồn tier 1) |
| C-0023-4 | Gợi ý hook cho video chủ đề: không hứa chữa bệnh hay hiệu quả cơ thể, không số ngoài sườn/lưu ý, không nhắc giỏ hàng/giá; `image_prompt` rỗng | Video chủ đề không bán hàng, không tư vấn y tế | `demo.py` | — |

supersedes: không có. Giữ nguyên C-0001-2/3/4, C-0002-1/2/4, C-0010-4, C-0014-*, C-0022-1/2.

## 7. Tiêu chí hoàn thành (DoD)

### 7.1 Bảng quyết định cho code

| D | Loại | Điều kiện đầu vào | Mong đợi | Cách kiểm |
|---|------|-------------------|----------|-----------|
| D-1 | Bình thường | `--suggest-json` với `{"kind":"topic","name":"Giãn lưng","outline":"a\nb\nc"}`, Groq giả trả 3 concept | Prompt chứa sườn và câu cấm hứa chữa bệnh/giỏ hàng; in 3 concept, `image_prompt` = "" | `selfcheck_concepts.py` (Groq giả, kiểm chuỗi prompt) |
| D-2 | Lỗi | `POST /suggest-concepts` `kind=topic`, sườn 1 dòng hoặc tên trống | 400 tiếng Việt, không chạy subprocess, không tạo file `suggest-*.json` | TestClient + `ls storage/studio-logs` |
| D-3 | Lỗi | `POST /suggest-concepts` thiếu `X-Studio` | 403 | TestClient |
| D-4 | Bình thường | `POST /create` `kind=topic` có `concept` | `product.json → concept` có; prompt `_scenes_prompt` chứa khối concept; `script.json → hook_style` = `concept.hook_style` | Groq giả, đọc JSON |
| D-5 | Hồi quy | `POST /create` `kind=topic` không `concept` | Prompt không có khối concept; `hook_style` = "" | Groq giả |
| D-6 | Hồi quy | Video sản phẩm có `concept`, Groq tự ghi `hook_style` khác | `script.json → hook_style` = `concept.hook_style` | Groq giả |
| D-7 | Hồi quy | Video sản phẩm không `concept` | Như trước DR (DR-0022 D-bảng) | `selfcheck_concepts.py`, `selfcheck_layout.py` OK |
| D-8 | Bình thường | Dòng Travel không có cột `hook_style` (tab cũ) | Chạy như cũ; `script.json → hook_style` = `question`; có bridge sau hook như trước | Script giả qua `build_script` |
| D-9 | Bình thường | `hook_style=answer_first`, Groq giả trả hook + bridge(beat hook) + 2 answer | Kết quả `_shape_story`: segment 2 là `answer`, không còn bridge beat `hook`; lời hook = câu hỏi nguyên văn | Self-check script giả |
| D-10 | Biên | `answer_first`, 4 answer, Groq trả bridge beat `b` | Bridge beat `b` giữ, vẫn qua kiểm C-0010-4 (≤ 12 từ, không số) | Script giả + `check_script(strict=False)` |
| D-11 | Lỗi | `hook_style=foo` | Thông báo tiếng Việt, dòng không đổi status, 0 lượt Groq, không tạo thư mục | Groq giả đếm lượt + `ls` thư mục ra |
| D-12 | Lỗi | `answer_first`, câu đầu answer có số không có trong quote | `[FACT_CHECK]` như hiện nay, exit 5 | Script giả |
| D-13 | Biên | `answer_first`, fact volatile `checked_on` quá 30 ngày | `--approve` exit 6 như hiện nay | Bản sao, sửa `checked_on` |
| D-14 | Biên | Audio hook 3,4 giây | Log có `[HOOK_LONG] 3.4`; vẫn dựng | `grep HOOK_LONG` log |
| D-15 | Bình thường | `--approve` cả 3 loại | `post.txt` có dòng `Kiểu mở đầu (hook_style): …` | `grep hook_style post.txt` |
| D-16 | Bình thường | `GET /travel-rows`, dòng có `answer_first` | Trả `hook_style`; Studio hiện "(mở đầu: trả lời ngay)" | TestClient + xem trình duyệt |
| D-17 | Hồi quy | Video travel `format` cũ / series phở | `scripts/selfcheck_travel_media.py` vẫn OK; series `hook_text` vẫn thắng | chạy lại self-check |

### 7.2 E2E (Tester, bản sao, edge-tts, không Drive/Sheet/TikTok thật)

| E | Kịch bản | Mong đợi |
|---|----------|----------|
| E-1 | Studio → Bài tập → nhập sườn 4 dòng → "Gợi ý 3 kịch bản mở đầu" → chọn thẻ → Tạo | Vào "Đang soạn bố cục"; cảnh 1 theo ý hook; không nhắc giỏ hàng |
| E-2 | `demo.py --travel --csv` 1 dòng câu hỏi phí e-visa, `hook_style=answer_first` (fact còn hạn) | Video có cảnh 2 là câu trả lời có số khớp quote; Chờ duyệt; outro có "Check the official site" |
| E-3 | Như E-2 với ô trống | Video giống luồng hiện nay (có bridge) |

### 7.3 Cổng chất lượng

`scripts/selfcheck_concepts.py`, `selfcheck_layout.py`, `selfcheck_motion.py` in OK. Reviewer không còn mục chặn. MKTG không có mức "Chặn" ở E-1/E-2.

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Gợi ý hook cho video chủ đề | |
| `docs/specs/architecture/capabilities/travel-content.md` | Cột `hook_style`, `answer_first`, C-0023-1/2/3 | |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Bấm gợi ý ở form Bài tập; điền ô `hook_style` tab Travel; chép dòng hook_style trong `post.txt` vào TODO.md § 4 | |
| `.claude/CLAUDE.md` | 1 dòng ở Studio và 1 dòng ở Du lịch | |
| `content/travel/seed-questions.csv` (dòng tiêu đề, hiện kết thúc ở `series`) | Thêm cột `hook_style` (Dev, cùng nhóm B) | |
| `TODO.md` | M2k + cách đo | ✅ (đề xuất) |

## 9. File thay đổi

Sửa: `demo.py`, `travel.py`, `product_sources.py`, `backend/app/api/studio.py`, `backend/app/web/studio.html`, `scripts/selfcheck_concepts.py`. Không đổi: `app.html`, `layout_rules.py`, `video_motion.py`, hồ sơ `content/travel/*.json`.

## 10. Rủi ro và giả định

| ID | Nội dung | Ảnh hưởng | Xử lý |
|----|----------|-----------|-------|
| R-1 | Groq không viết câu đầu answer thành câu trả lời thẳng | `answer_first` thành "không có bridge" mà chưa trả lời sớm | MKTG kiểm E-2; người vận hành sửa lời cảnh 2 trên Studio (kiểm số vẫn chạy) |
| R-2 | Câu hỏi dài làm hook quá 3 giây | Câu trả lời đến muộn | `[HOOK_LONG]`; T-A/T-B dùng câu hỏi ≤ 10 từ |
| R-3 | Kênh mới, lượt xem quá ít nên A/B không phân biệt được | Không kết luận được | Quy tắc "chưa đủ dữ liệu" khi dưới 3 video mỗi nhóm; T-C để tách yếu tố chủ đề |
| R-4 | Fact visa hết hạn 2026-12-16 | T-B/T-C bị chặn duyệt | Chạy `--refresh-facts` trước |
| A-1 | Người vận hành đăng tay và chép được số từ TikTok Studio sau 48 giờ | — | API không đọc được số liệu (CLAUDE.md) |

## 11. Những gì KHÔNG làm

- Không cho Groq viết hook tự do cho travel; không cho hook có `fact_ids`; không đổi C-0010-4.
- Không giảm chữ hook từ 10 xuống 8 từ (`MAX_HOOK_WORDS`, gợi ý số 6 của MKTG). Để DR khác.
- Không thêm form tạo hay bước Soạn bố cục cho travel trên Studio (DR-0015 GĐ 3).
- Không mở khoá H3, H6, H8. Không đổi hashtag travel. Không đổi `app.html`.

## 12. Câu hỏi mở cho người dùng

Không có. Người dùng đã uỷ quyền chọn phương án nhỏ nhất.

## 13. Kết quả

(Điền sau khi Dev, Reviewer, Tester, MKTG xong.)

### 13.1 Lệch phạm vi / ghi chú sau review

1. **Lệch phạm vi (chấp nhận)**: nhãn nút "Viết kịch bản theo hook đã chọn" và phần hướng dẫn bước (`stepsMarkup`) trong `backend/app/web/studio.html` (commit `029ac5b`, issue #89) áp cho **cả video sản phẩm** (DR-0022), không chỉ video chủ đề. Chấp nhận như cải thiện UX nhỏ: chỉ đổi chữ hiển thị, không đổi luồng DR-0014 (vẫn dừng ở Soạn bố cục, 0 TTS).
2. **Hướng dẫn kiểm E-2**: với `hook_style=answer_first`, người duyệt đọc kỹ câu đầu của cảnh 2 (`answer`) và so với quote nguồn trong `facts.json`. Soát lời DR-0018 chỉ gắn cờ, và khi Groq lỗi thì trạng thái là `unchecked` (không chặn duyệt), nên không thể dựa hoàn toàn vào nó.
3. **Rủi ro còn mở (R-1)**: chưa kiểm với Groq thật (a) câu đầu của `answer` có là câu trả lời thẳng không, (b) 3 thẻ hook của video chủ đề có tránh hứa hẹn y tế không. Kiểm ở lần tạo thật đầu tiên rồi ghi kết quả vào đây.

## 14. Liên quan

DR-0022 (gợi ý hook sản phẩm), DR-0010 (C-0010-4), DR-0015 (story, series), DR-0002 (C-0002-1/2/4), DR-0018 (soát lời), DR-0014 (Soạn bố cục, video chủ đề). Chẩn đoán: `storage/analytics/hook-visa-diagnosis-2026-12.md`. Code: `demo.py` (`suggest_concepts`, `_concept_block`, `_scenes_prompt`, `run_topic`), `travel.py` (`write_script`, `_shape_story`, `build_script`, `run_row`), `backend/app/api/studio.py` (`_create_topic`, `suggest_concepts`, `list_travel_rows`).
