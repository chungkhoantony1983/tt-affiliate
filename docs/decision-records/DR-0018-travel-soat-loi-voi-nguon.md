# DR-0018: Soát lời video du lịch với nguồn trích dẫn

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt | 2026-11-30 | BA | Người dùng, 2026-11-30 ("nên thêm") |

Capability: `travel-content` · Issue #47 · Worktree `.worktrees/issue-47-check` · Cấp M
Bổ sung DR-0017 (đã merge, không sửa). Không thay ràng buộc nào: `supersedes:` không có.
Số DR: quét ref local/remote + mọi worktree ngày 2026-11-30, lớn nhất là DR-0017 (DR-0016 nháp ở `.worktrees/issue-50`).

## 1. Bối cảnh

- MKTG (#47, `TODO.md`) bắt 3 chi tiết không có trong câu trích: bánh mì "sot vang/beef", bún chả "meatballs", phở "mint". Máy chỉ kiểm **số** (`fact_check`, thẻ chữ C-0017-2), không kiểm tên món, nguyên liệu, từ rào đón ("often", "typically").
- Hiện chỉ dựa vào người vận hành đọc đối chiếu (checklist (c) § 4c), dễ sót.
- Chi phí: thêm **1 lượt Groq** sau khi viết kịch bản và 1 lượt mỗi lần dựng có chữ đổi (chữ không đổi thì 0 lượt). Groq free; trần lượt/ngày của free tier: chưa rõ. 0 Gemini, $0.

## 2. Quyết định

**Sau `write_script` và trong `--render-only`, `travel.check_claims` gửi một lượt Groq so mọi cảnh `answer` (lời đọc, chữ trên màn hình, thẻ chữ, phụ đề) và caption với quote của `fact_ids`. Kết quả lưu ở `segments[i].claim_check` / `script.caption_check` = `{hash, status, problems}`. Máy chỉ gắn cờ, không sửa chữ, không chặn tạo video. Còn `flag` khớp chữ hiện tại thì Duyệt / `--approve` từ chối (mã 4). Người gỡ bằng sửa lời rồi dựng lại, hoặc bấm "Đúng rồi, giữ nguyên".**

## 3. Các phương án

| Phương án | Chọn | Lý do |
|-----------|------|-------|
| A. Chỉ checklist người đọc (như cũ) | | Đã sót 3 chi tiết ở #47 |
| B. AI soát, chỉ gắn cờ, chặn Duyệt tới khi người xử lý | ⭐ | 1 lượt Groq; người quyết, AI báo nhầm không làm mất video |
| C. AI soát rồi tự sửa lời | | AI sửa có thể bịa tiếp, người không thấy đã đổi gì |
| D. Kiểm từ cứng (danh sách nguyên liệu) | | Không bắt được bỏ rào đón, đổi nghĩa; phải giữ danh sách mỗi nước |

## 4. Thay đổi cấu trúc

| Dữ liệu | Trạng thái | Ý nghĩa |
|---------|-----------|---------|
| `claim_check` / `caption_check` `.status` | `ok` | Groq không thấy vấn đề |
| | `flag` | Có vấn đề, `problems` ≤ 3 mục `{phrase, reason}` (lý do tiếng Việt) |
| | `unchecked` | Groq lỗi, thiếu kết quả hoặc trả sai khuôn: không chặn, lần dựng sau soát lại |
| | `kept` | Người bấm "Đúng rồi, giữ nguyên" (`POST /videos/{f}/claim`, gửi `hash` đang thấy; hash đổi → 409) |

- `hash` = sha256 của chữ + quote; chữ đổi thì bản ghi cũ không còn hiệu lực. Sửa trên Studio xoá bản ghi của cảnh đó; sửa caption bắt buộc dựng lại trước khi Duyệt.
- Studio: nhãn "Cần xem lời", lời cảnh báo cạnh "Câu trích", nút "Đúng rồi, giữ nguyên".

## 5. Kế hoạch

| # | Việc | Vai trò |
|---|------|---------|
| 1 | `check_claims`, `pending_claims`, cổng `--approve` (`travel.py`) | Dev |
| 2 | API `claim`, cổng Duyệt, xoá bản ghi khi sửa (`studio.py`, `studio_travel.py`), UI (`studio.html`) | Dev |
| 3 | Selfcheck Groq giả (`scripts/selfcheck_travel_media.py`) | Dev |
| 4 | Soát diff, test bản sao | Reviewer, Tester |
| 5 | Tài liệu | BA |

## 6. Ràng buộc mới

- **C-0018-1**: Soát lời chỉ là lời khuyên: không sửa chữ, không làm hỏng tạo/dựng; Groq lỗi → `unchecked`, không chặn. Gỡ khi: có kiểm tất định đáng tin hơn.
- **C-0018-2**: Không Duyệt khi còn `flag` khớp `hash` chữ hiện tại (Studio 409, `--approve` mã 4). Chỉ người gỡ được: sửa lời hoặc `kept`. Không có đường gỡ bằng CLI.

## 7. Tiêu chí hoàn thành

| D | Đầu vào | Mong đợi | Cách kiểm |
|---|---------|----------|-----------|
| D-1 bình thường | Lời đúng quote | `ok`, Duyệt được | selfcheck Groq giả |
| D-2 bình thường | Lời thêm nguyên liệu không có trong quote | `flag`, `--approve` mã 4 | selfcheck |
| D-3 lỗi | Groq lỗi / thiếu key | `unchecked`, video vẫn tạo, Duyệt được | selfcheck |
| D-4 lỗi | Groq trả `problems` sai khuôn | `unchecked`, không coi là đạt | selfcheck (lỗi tester đã sửa) |
| D-5 biên | Sửa caption sau khi có cờ | Bản ghi xoá, phải dựng lại mới Duyệt | selfcheck (lỗi tester đã sửa) |
| D-6 biên | "Giữ nguyên" với hash cũ | 409 "Cảnh báo đã đổi" | API |
| D-7 hồi quy | Dựng lại, chữ không đổi | 0 lượt Groq | log không có "Soát lời" |

## 8. Tài liệu SSoT

| Tài liệu | Xong |
|----------|------|
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` § 4c | ✅ |
| `docs/specs/architecture/capabilities/travel-content.md` | ✅ |
| `.claude/CLAUDE.md` § Du lịch | ✅ |
| `TODO.md` | ✅ |

## 9. Câu hỏi mở

Không có.

## 10. Kết quả

- Dev đo trên 3 kịch bản cũ: bắt **5/5** câu sai đã biết, **1** báo nhầm; còn **sót** khi lời bỏ "typically" / "often". Prompt được chỉnh trên chính 3 mẫu này nên con số là lạc quan; người vận hành vẫn phải đọc đối chiếu (checklist (c)).
- Tester: 2 lỗi, Dev đã sửa: (1) caption sửa xong lọt cổng Duyệt mà không soát lại; (2) `problems` sai khuôn bị coi là đạt. Bản sửa **chỉ mới qua selfcheck**, chưa test lại bằng Tester.
- Chưa có: đo trên kịch bản mới, chưa có MKTG review.

## 11. Liên quan

DR-0017 (thẻ chữ, C-0017-2 kiểm số), DR-0015, DR-0008 (`fact_check` mã 5). Code: `travel.py` (`check_claims`, `pending_claims`, `approve`), `backend/app/api/studio.py`, `studio_travel.py`, `studio.html`.
