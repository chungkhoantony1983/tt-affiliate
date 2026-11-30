# DR-0017: Thẻ chữ cho cảnh du lịch không có hình

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| 📋 Đề xuất | 2026-11-30 | BA | — |

Capability: `travel-content` · Issue #47 · Nhánh `feat/issue-47-travel-story` (worktree `.worktrees/issue-47-story`) · Cấp M
Số DR: chưa fetch được (lỗi SSL GitHub), dùng ref local/remote theo lần fetch gần nhất; DR-0016 đang nháp ở `.worktrees/issue-50`.
supersedes (một phần): DR-0015 § 4.7 dòng "Dissolve 3 ranh giới nhịp" và phần xfade của D-21 (xem § 6). DR-0015 không sửa.

## 1. Bối cảnh

- Chủ đề như visa, hộ chiếu, cáp treo có `subject` thuộc `ai_forbidden_subjects` (C-0015-4) nên `ai_ok = false`, và stock không có hình khớp (C-0015-2). Cảnh thành `media_flag: "missing"`, `--approve` exit 4, video kẹt "Thiếu hình" mãi. Cách gỡ duy nhất hiện nay là đổi "Chủ đề hình" sang thứ khác, mà với visa thì không có thứ gì đúng nội dung.
- Người dùng duyệt 2026-11-30 ("đồng ý 1 và 2. triển khai lần lượt"): cảnh không có hình được hiện **thẻ chữ** (chữ lớn trên nền đồ hoạ, vd "E-visa: 25 USD"), vẫn phải xác nhận, $0, không ảnh giả. Mục tiêu: đăng video du lịch mỗi ngày.
- Đã có: `_render_scene` vẽ thẻ tối "Thiếu hình cảnh N" bằng Pillow khi `m is None`; `numbers_missing(text, quote)`; dòng nguồn `labels["source"]` + `labels["info_as_of"]` trong `_base_overlay`; xác nhận `visual_ok` theo `sha256` (`unconfirmed_scenes`, `POST /videos/{f}/visual`).
- Chi phí: Pillow + FFmpeg trên máy, **$0**, 0 lượt Gemini. Groq: không thêm lượt (chữ thẻ viết trong cùng lượt `write_script`; thư mục cũ dùng lời đọc, 0 lượt).

## 2. Quyết định

**Máy tự dựng thẻ chữ cho cảnh `answer` thiếu hình mà không được dùng ảnh AI (`ai_ok = false`), tối đa 2 thẻ/video. Chữ thẻ phải qua kiểm số với quote của dữ kiện cảnh đó, sai thì dùng lời đọc của cảnh. Thẻ được coi là hình của cảnh: hết "Thiếu hình", nhưng vẫn phải bấm "Dùng thẻ chữ này" (cùng cơ chế `visual_ok`) thì mới duyệt được. Người không muốn thẻ bấm "Không dùng thẻ chữ", cảnh quay về "Thiếu hình".**

## 3. Các phương án

| Phương án | Chọn | Lý do |
|-----------|------|-------|
| A. Máy đề xuất (tự dựng thẻ), người xác nhận bằng nút có sẵn | ⭐ | 1 lần bấm/cảnh, bằng đúng số lần bấm của cảnh có hình; không thêm lượt dựng; người vẫn là cửa chốt (C-0015-12) |
| B. Người bấm "Dùng thẻ chữ" trên Studio rồi Dựng lại, rồi xác nhận | | 2 lần bấm + 1 lần dựng mỗi cảnh; chậm cho mục tiêu đăng hằng ngày |
| C. Thẻ chữ cho mọi cảnh thiếu hình, kể cả cảnh `ai_ok` | | Thành slideshow chữ, bỏ qua ảnh AI vốn có. Để Q-1 |
| D. Cho dùng ảnh AI cho visa/hộ chiếu | | Ảnh giả giấy tờ thật, trái C-0015-4 và ý người dùng |

## 4. Thiết kế

| Mục | Quyết định |
|-----|------------|
| Bổ sung 2026-11-30 (thay các dòng dưới và § 10, D-6 ở chỗ nói khác) | (1) Hook thiếu hình và `ai_ok = false` dùng **thẻ câu hỏi**: chữ = chữ hook, không dòng nguồn (không mang dữ kiện), vẫn phải xác nhận, không tính vào trần 2 thẻ. Bridge cùng nhóm, teaser, outro đi theo hình hook (teaser/outro hiện chữ của mình trên nền thẻ trống). (2) Cảnh `answer` dùng chung thẻ mà chữ thẻ khác cảnh chủ thì có thẻ riêng, tính trong trần; hết trần thì "Thiếu hình", không hiện thẻ của cảnh khác |
| Khi nào dùng thẻ | Sau `build_media`: cảnh có `media_flag: "missing"`, `kind == "answer"`, `shares is None`, `ai_ok == false` (tính lại, C-0015-5), không có `no_card`, có ≥ 1 `fact_ids` còn trong `facts.json`. Lấy theo thứ tự cảnh, tối đa `MAX_CARDS = 2`; cảnh thứ 3 trở đi vẫn "Thiếu hình" và có trong `prompts.txt` với câu "Video đã có 2 thẻ chữ…". Hook, bridge, teaser không bao giờ là thẻ (không mang dữ kiện); cảnh `shares` và outro đi theo cảnh chủ như hiện nay |
| Chữ thẻ | `segments[i].card_text`: Groq viết trong lượt `write_script` (≤ 8 từ, ≤ 2 dòng). Mỗi lần dựng `travel.py` kiểm lại: `numbers_missing(card_text, quote các fact_ids)` rỗng và ≤ 8 từ. Không đạt hoặc thiếu (thư mục GĐ 1) → dùng `line` của cảnh (đã qua `check_script`), log cảnh báo. Lỗi chữ thẻ **không** gây exit 5. Studio cho sửa ô "Chữ trên thẻ"; kiểm như trên khi dựng |
| Nhãn nguồn | Dưới chữ thẻ: `labels["source"]` với tên nguồn các `fact_ids` của cảnh + `labels["info_as_of"]` (cùng cách lấy như dòng nguồn đang có). Không nhãn AI (thẻ không phải ảnh AI) |
| Hình thẻ | Nền đồ hoạ khác hẳn thẻ "Thiếu hình" (không dùng màu `(28,28,34)`), chữ ≥ 88 px, trong vùng an toàn. Lưu `_the_{i+1}.png` (tên `_`: Drive bỏ qua, C-0014-4), dựng lại mỗi lần, Pillow cùng đầu vào ra cùng byte |
| Dữ liệu | `media[]` thêm mục `{"provider": "card", "file": "_the_{i+1}.png"}`; không vào `PROVIDER_DOMAIN`/`download_media`/`credits.txt` (như C-0015-7). `media_flag` bị xoá → không trong `missing_scenes`, không trong `prompts.txt` |
| Đủ hình / xác nhận | Có thẻ = có hình: Sheet `review` (không `needs_images`). `--approve` vẫn đòi `visual_ok` khớp `file` + `sha256` của `_the_*.png` (dùng lại `unconfirmed_scenes`). Đổi chữ thẻ → băm đổi → phải xác nhận lại |
| Studio | Chip "Thẻ chữ", hiện thẻ 9:16 cạnh quote. Nút "Dùng thẻ chữ này" (= `action: ok`) và "Không dùng thẻ chữ" (`action: reject` cho mục `card` → ghi `no_card: true`, `needs_render`, chạy `--render-only`). Phục vụ GET `_the_\d{1,3}\.png` |
| Thư mục cũ | Thư mục GĐ 1 (có `subject`): bấm Dựng lại video ($0, không Groq) là có thẻ với chữ = lời đọc. Thư mục trước DR-0015 (không `subject`): giữ C-0015-15, không duyệt được |

## 5. Ràng buộc mới

| Mã | Nội dung | Phạm vi | Điều kiện gỡ |
|----|----------|---------|--------------|
| C-0017-1 | Thẻ chữ chỉ cho cảnh `hook` / `answer` thiếu hình có `ai_ok = false`; tối đa 2 thẻ `answer`/video, thẻ câu hỏi của hook tính riêng | `travel.py` | Q-1 hoặc DR mới |
| C-0017-2 | Chữ trên thẻ chỉ là `card_text` qua kiểm số với quote của `fact_ids` cảnh đó, hoặc `line` đã qua `check_script`; luôn kèm dòng nguồn + tháng năm | `travel.py` | — |
| C-0017-3 | Thẻ chữ chịu cùng cổng xác nhận C-0015-12; không đường CLI nào xác nhận thẻ (C-0015-15) | `travel.py`, `studio.py` | — |

## 6. Hoãn dissolve của GĐ 2

Dissolve 3 ranh giới nhịp (DR-0015 § 4.7, C-0010-7) **hoãn**. Video du lịch giữ cắt thẳng (`concat -c:v copy`). Chuyển cảnh cho du lịch làm ở DR-0016 GĐ 3 (bộ `xfade` dùng chung, C-0016-1/2). D-21 bỏ điều kiện "≤ 4 lệnh xfade", giữ phần còn lại.

## 7. Kế hoạch

| # | Việc | Vai trò | File |
|---|------|---------|------|
| 1 | Chọn cảnh thẻ, `card_text` + kiểm, vẽ `_the_*.png`, mục `media` `card`, `no_card`, prompt `write_script` | Dev A | `travel.py` |
| 2 | Ô "Chữ trên thẻ", chip, 2 nút, `reject` cho `card`, phục vụ `_the_*.png` | Dev B | `studio.py`, `studio_travel.py`, `studio.html` |
| 3 | Soát diff theo C-0017-x, C-0015-5/7/12/15 | Reviewer + Tech Lead (đường file phục vụ mới, `reject`) | — |
| 4 | Chạy bảng D, E trên bản sao, edge-tts | Tester | thư mục tạm |
| 5 | Thẻ đọc được trên điện thoại, không giống slideshow | MKTG | khung hình |
| 6 | Cập nhật SSoT, mục Kết quả | BA | § 8 |

Dev A và Dev B không sửa chung file, chạy song song.

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung | Xong |
|----------|----------|------|
| `docs/specs/architecture/capabilities/travel-content.md` | Thẻ chữ, C-0017-x, hoãn dissolve | ✅ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` § 4c | "Thẻ chữ": đọc kỹ con số so với quote, bấm gì | ✅ |
| `.claude/CLAUDE.md` § Du lịch | Một dòng thẻ chữ | ✅ |
| `TODO.md` | #47 GĐ 1c, dissolve chuyển sang DR-0016 | ✅ |

## 9. Tiêu chí hoàn thành

| # | Loại | Đầu vào | Mong đợi | Cách kiểm |
|---|------|---------|----------|-----------|
| D-1 | Bình thường | Cảnh 2 `answer`, `subject=["visa"]`, searcher trả `[]`, `card_text="E-visa: 25 USD"`, quote có "25" | `media` có mục `card` `_the_3.png`; không `media_flag`; không trong `prompts.txt`; Sheet giả `review`; khung có chữ + dòng nguồn | Bản sao, đọc `script.json`, khung hình |
| D-2 | Bình thường | D-1 rồi "Dùng thẻ chữ này" cho mọi cảnh | `visual_ok.sha256` = `shasum` `_the_3.png`; `--approve` qua cổng hình | TestClient + `shasum` |
| D-3 | Lỗi | `card_text="E-visa: 30 USD"` (30 không có trong quote) | Thẻ dùng `line`; log cảnh báo; không exit 5 | `grep` log, khung hình |
| D-4 | Lỗi (bảo mật) | Sửa tay `script.json` `card_text` có số lạ, hoặc thêm mục `card` cho cảnh `ai_ok=true` | Render dùng `line` / bỏ mục `card` sai, cảnh vẫn theo luật C-0017-1 | Bản sao |
| D-5 | Biên | 3 cảnh `answer` đủ điều kiện | Cảnh 1–2 thẻ, cảnh 3 "Thiếu hình" + dòng `prompts.txt`; `--approve` exit 4 | Bản sao |
| D-6 | Biên | Cảnh thiếu hình có `ai_ok=true`; hook thiếu hình | Không thẻ, vẫn "Thiếu hình" như DR-0015 | Bản sao |
| D-7 | Bình thường | "Không dùng thẻ chữ" ở cảnh 2 | `no_card: true`; `--render-only` chạy; cảnh 2 "Thiếu hình"; cảnh khác giữ `visual_ok` | TestClient |
| D-8 | Biên | Sửa "Chữ trên thẻ" sau khi đã xác nhận | Băm đổi → cảnh "Cần xem hình"; `--approve` exit 4 | TestClient |
| D-9 | Hồi quy | Thư mục GĐ 1 không có `card_text`, Dựng lại | Thẻ dùng `line`; 0 lượt Groq/Gemini | `grep` log |
| D-10 | Hồi quy | Video du lịch đủ stock/ảnh AI; video sản phẩm | Không thẻ, không đổi so với trước; file `_the_*.png` không lên Drive (Drive giả) | Bản sao, so `script.json` |

| E2E | Bước | Mong đợi |
|-----|------|----------|
| E-1 | Câu hỏi visa từ Sheet → Studio → xác nhận từng cảnh → Duyệt (Drive giả) | Có thẻ chữ, duyệt được, `post.txt` không có nhãn AI cho thẻ |
| E-2 | Cùng video, "Không dùng thẻ chữ" → Duyệt | Bị chặn "Còn cảnh chưa có hình" |

Cổng: mọi D/E chạy trên bản sao (`sandbox-render`), edge-tts, không Gemini/Drive/Sheet thật.

## 10. Những gì KHÔNG làm

Thẻ cho hook/bridge/teaser; thẻ thay ảnh AI ở cảnh `ai_ok`; Studio chọn mẫu thẻ; dissolve (§ 6); du lịch trong Soạn bố cục (GĐ 3 DR-0015).

## 11. Câu hỏi mở

| Q | Câu hỏi | Đề xuất BA | Trả lời |
|---|---------|------------|---------|
| Q-1 | Có cho thẻ chữ ở cảnh được dùng ảnh AI (để khỏi phải tạo ảnh Gemini, đăng nhanh hơn)? | Không, giữ ảnh AI để video không thành slideshow; xem lại sau 2 tuần đăng | |

## 12. Kết quả

Ghi 2026-11-30, issue #47, worktree `.worktrees/issue-47-story`, chưa commit. Phạm vi nhánh: DR-0015 GĐ 2 (kịch bản câu chuyện) + DR-0017 (thẻ chữ). DR-0015 đã merge nên kết quả GĐ 2 ghi ở đây, không sửa DR-0015.

**Đã làm**

| Việc | Trạng thái |
|------|-----------|
| DR-0015 GĐ 2: kịch bản câu chuyện `format: "story"` (`hook` → `bridge` → `answer` theo nhịp `a`/`b` → `teaser` của series → `outro`), `_shape_story` sắp nhịp, `bridge`/`teaser` không mang dữ kiện (cấm số, `banned_words` + `bridge_banned_words`), `answer_segments.max` = 6 (ít dữ kiện thì ít cảnh, không độn), `edge_roles` chỉnh tốc độ/cao độ theo vai | Xong |
| Series: thư mục `content/travel/series/<mã>.json` (`hook_text`, `next_teaser`, `teaser_text`, `subtitles_vi`, `outro`), cột `series` tuỳ chọn trên tab Travel / CSV (`TRAVEL_OPTIONAL_COLUMNS`, tab cũ không có cột vẫn chạy). Mẫu đầu: `pho-north-south.json`. `outro: false` vẫn giữ câu "Check the official site" khi có dữ kiện visa/y tế/an toàn/luật (C-0002-4) | Xong |
| Nguồn thêm cho phở, bánh mì, bún chả, đồ chay, ăn đường phố, chùa, chào/cảm ơn trong `seed-questions.csv` (Dev ghi trích nguyên văn, ngày kiểm 2026-11-30). Không thêm 2 trang Canada/CDC "Avoid food from street vendors" vì mâu thuẫn vietnam.travel, chờ người dùng chốt | Xong |
| DR-0017: thẻ chữ, thẻ câu hỏi cho hook (bổ sung § 4), ô "Chữ trên thẻ (tối đa 8 từ)", chip "Thẻ chữ", nút "Dùng thẻ chữ này" / "Không dùng thẻ chữ" (có hộp hỏi lại) | Xong |
| Dissolve | Hoãn sang DR-0016 GĐ 3 (§ 6) |

**Lệch DR (Dev báo, BA chấp nhận vì không đổi luật)**: thẻ dùng lời đọc dài phải thu chữ còn 56–76 px (88 px chỉ giữ cho `card_text` và câu ngắn); kiểm `card_text` chặt hơn DR (thêm số viết bằng chữ, từ so sánh/đánh giá không có trong quote, ký tự font không vẽ được); mục `card` trong `media[]` có thêm `type`, `id`, `license`, `author`, `page`; cảnh thẻ không vẽ lớp "Chữ trên màn hình".

**Thử thật của Dev** (nguyên văn báo cáo Dev, không phải báo cáo Tester): câu "How much does a Vietnam e-visa cost?", Groq thật, edge-tts: "5 cảnh, 3 thẻ (câu hỏi, $25, $50), status `review`; bấm xác nhận trên Studio tạm thì nút Duyệt bật. Không còn cảnh kẹt." "Sửa chữ thẻ thành "$30": cảnh 3 quay về chưa xác nhận, Duyệt bị khoá (D-8). "Không dùng thẻ chữ": cảnh 3 thành "Thiếu hình", cảnh 6 vẫn giữ xác nhận (D-7)." `selfcheck_travel_media: OK`, `selfcheck_layout: ALL OK`. Dev ghi chưa kiểm: Drive giả (D-10 phần Drive), Sheet giả, D-4 chưa có ca riêng.

**Kết quả Tester** (người điều phối tóm tắt từ báo cáo, không phải nguyên văn; chạy trước vòng sửa 1 và 2):

| Hạng mục | Kết quả |
|---|---|
| DR-0017 D-1, D-2, D-3, D-4, D-6, D-7, D-8, E-1, E-2; bảo mật phục vụ file; dựng lại không đổi; thư mục cũ; 2 selfcheck; DR-0015 D-23 | PASS |
| D-5, D-9 (chỉ qua selfcheck), D-22 (script giả), D-10/D-20 (không chạy Drive giả) | PASS một phần |
| D-21 độ dài series phở (29,2 s, mong 30–60 s), V-4 (0/8 cảnh có hình) | FAIL |
| Dựng thật 7 câu | Chưa video nào đăng được nguyên trạng: bánh mì sai hình, bún chả 1 cảnh kẹt, "cheers" không ra video, lời mất điều kiện |
| Giao diện trên trình duyệt, nghe người thật, ảnh AI thật, Drive/Sheet giả | Chưa kiểm |

Sau đó Dev sửa: bridge rỗng chủ đề, prompt giữ số đếm tiếng Việt và giữ điều kiện, trần output Groq theo từng lời gọi, cột `series`, "xin chào" đọc "seen chow" (người vận hành chọn). Bản sửa chỉ qua self-check và vài video Dev dựng lại; Reviewer **chưa kiểm lại**.

**Tester kiểm lại trước commit** (2026-11-30, người điều phối tóm tắt): 2 selfcheck, bridge kế thừa chủ đề, trần output Groq, cột `series` trên Sheet, phở không còn lời hẹn, phát âm chỉ đổi chữ gửi TTS, dựng thật 3 video, thư mục cũ: PASS. **Giữ điều kiện của nguồn: FAIL**. Còn câu không có trong quote ("It binds the flavors", "Cucumber adds crunch", "meatballs", "common pair") và câu mất điều kiện ("tends to", "Hanoi diners"). Code không bắt được; người duyệt phải đọc đối chiếu. Số đếm tiếng Việt và CSV thiếu cột chưa kiểm.

**Góp ý MKTG và người dùng còn mở** (ghi ở `TODO.md` M2d): 3 câu lời đọc không có trong quote (bánh mì "sot vang/beef", bún chả "meatballs", phở "mint"); cảnh bridge sau hook làm chậm; teaser phở hứa video chưa có; chữ outro lệch giọng đọc; hook thiếu "?"; câu "cheers" chưa ổn định; chọn giọng đọc "cảm ơn/xin chào" đang chờ. Người dùng đã đồng ý bỏ câu hàng rong.

**Rủi ro còn lại**: kịch bản có 3 chữ thẻ khác nhau ở cảnh trả lời vẫn kẹt 1 cảnh vì trần 2 (Q-1 / nâng trần là quyết định của người dùng); hai lần đo lời nhắc Groq 803 và 917 (người điều phối báo), sát trần 1000; edge-tts chập chờn.

Số DR kiểm lại 2026-11-30: fetch lỗi SSL, dùng ref đã có. DR-0016 chỉ ở `.worktrees/issue-50`, DR-0017 chỉ ở nhánh này: không trùng.

## Liên quan

DR-0015 (§ 4.3, § 4.7, § 4.9, C-0015-2/4/5/7/12/15), DR-0016 (GĐ 3), DR-0014 (C-0014-4); `travel.py` `build_media`, `_render_scene`, `numbers_missing`, `unconfirmed_scenes`; `backend/app/api/studio.py` `check_visual`.
