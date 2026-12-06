# DR-0024: Agent review kịch bản tự chạy sau bước viết kịch bản, giao tạo ảnh AI cho cảnh được phép

| Trạng thái | Ngày | Đề xuất | Duyệt |
|-----------|------|---------|-------|
| ✅ Đã duyệt (đang triển khai giai đoạn 1) | 2026-12-06 | BA (Issue #91) | Người dùng, 2026-12-06 (trả lời Q-1..Q-5 ở mục 12) |

Capability: `video-render` (Studio, Soạn bố cục), `travel-content` (ảnh AI) · GitHub issue: #91 · Nhánh: `feat/issue-91-script-review-agent` · Cấp: L

Số DR: đã fetch và quét mọi ref local/remote và mọi worktree ngày 2026-12-06. Số lớn nhất là DR-0023 (nháp ở worktree `issue-89-hook-travel-sport`, chưa merge), nên dùng DR-0024. Ràng buộc đặt tên `C-0024-n` theo số DR (khung `dr-draft`), không theo số issue.

## 1. Bối cảnh

- **Vấn đề gốc**: sau bước viết kịch bản trên Studio (`script.json → stage = script_review`, DR-0014; có hook theo DR-0022, DR-0023), người vận hành phải tự soát ba việc cho từng cảnh: (a) cảnh đã có hình chưa, (b) lời có đúng tính chất video không (sản phẩm: không bịa thông số; chủ đề: không hứa hiệu quả cơ thể; du lịch: không thêm dữ kiện ngoài nguồn), (c) lời đọc có chuẩn không (độ dài, chính tả, đúng ngôn ngữ). Cảnh thiếu ảnh thì người vận hành tự tạo trong Gemini app rồi tải lên.
- **Người được lợi**: người vận hành không rành kỹ thuật. Họ thấy cờ cảnh báo ngay trong "Soạn bố cục", trước khi tốn thời gian dựng.
- **Đã có** (đọc code ngày 2026-12-06):
  - `api/studio.py` chạy `demo.py` bằng subprocess, **một job một lúc** (`_job_lock`, `_no_job_or_409`), job treo bị giết sau `STUDIO_JOB_TIMEOUT_S = 1200` giây (C-0020-4). `PUT /layout`, `--rewrite`, `--continue` đều cần slot job trống.
  - `layout_rules.py` chỉ có luật bố cục (số cảnh 2–12, `sid`, loại cảnh, độ dài `MAX_LINE = 300`, `MAX_TEXT = 60`, `MAX_BRIEF = 200`). Luật "được dùng ảnh AI" **không** nằm ở đây mà ở `travel.py → ai_ok()` và `segments[i].ai_ok`, giới hạn `MAX_AI_IMAGES = 4` (`travel.py`, `studio_travel`).
  - Ở bước soạn bố cục, video sản phẩm và chủ đề lấy hình từ ảnh sản phẩm đã tải (`anh_sp_*`, `image_slot`). Chỉ cảnh `story` (style `story`) cần ảnh nhân vật `canh_{i+1}.*`. **Tải ảnh cảnh khi đang có `stage` bị chặn 409** vì `canh_N` còn theo thứ tự cũ (C-0014-9, `_upload_image`).
  - Video du lịch tạo từ Studio (`POST /create-travel`) **không** qua bước soạn bố cục: dựng thẳng tới Chờ duyệt hoặc `needs_images`. Ảnh AI chỉ nhận ở cảnh `ai_ok = true`, không phải cảnh cuối, tối đa 4 ảnh/video, cổng `visual_ok` do người bấm (DR-0015 § 4.9, DR-0019).
  - Du lịch đã có soát lời so với nguồn bằng Groq (`claim_check`, `caption_check`, DR-0018).
  - `prompts.txt` (cảnh `story` thiếu ảnh) và `paste_prompt` (travel) đã có sẵn prompt tạo ảnh.
  - Mod Claude Code nháp `~/.claude/dev-mods/.../script-review/hooks/register.tsx`: chỉ bắt lệnh `demo.py` chạy bằng Bash **trong phiên Claude**, không thấy job Studio. Nó cho agent toàn quyền đọc thư mục và tự ghi `canh_*.png`.
- **Chưa có**: bước review tự động gắn vào job Studio, chỗ lưu kết quả theo cảnh, chỗ hiện kết quả trong "Soạn bố cục", đường tạo ảnh AI không qua tay người.
- **Ràng buộc ngoài**: không đổi `app.html` và scope TikTok (app đang xét duyệt, C-0001-4). Shopee tạm dừng. Kênh chưa có quyền affiliate (`TODO.md`), nên tính năng này chỉ làm giảm công soát, chưa đo được bằng đơn.
- **Chi phí** (P02):

| Việc | Tốn gì | Nguồn |
|------|--------|-------|
| Kiểm máy (cảnh có hình chưa, độ dài, loại cảnh) | $0, không gọi AI | `layout_rules.py`, `studio.py` |
| Review bằng `agy` (Antigravity, model Gemini) | Quota Google riêng của `agy`. Số lượt/ngày: **chưa rõ** (không có trong `.env.example`, `CLAUDE.md`). 1 lượt mỗi lần review | ghi nhớ người dùng 2026-11-28 "agy chạy model Gemini, quota Google riêng" |
| Review bằng `claude -p` | Tính vào gói Claude của người dùng (Claude Pro $20/tháng theo `CLAUDE.md`, nếu `claude` đăng nhập bằng gói này). Giới hạn tuần: **chưa rõ**; ghi nhớ người dùng có ghi "gần chạm giới hạn tuần" | `CLAUDE.md` § AI Tools |
| Tạo ảnh AI bằng `agy` | **Chưa rõ** `agy` có tạo được file ảnh không và có tốn tiền không. `agy --help` không có cờ tạo ảnh. Phải kiểm (việc Dev-0) trước khi làm phần ảnh | `agy --help` ngày 2026-12-06 |
| Tạo ảnh bằng subagent Claude | Không dùng được: Claude không xuất ảnh chụp/ảnh vẽ | — |
| Tạo ảnh bằng Gemini API (`IMAGE_PROVIDER=gemini`) | Cần bật billing, free tier quota ảnh = 0 → **không dùng** (vi phạm mục tiêu $0) | `CLAUDE.md` § Ảnh nhân vật |
| Gemini TTS | **0 lượt**: review không đọc giọng | C-0024-3 |
| Groq | 0 lượt thêm | — |

## 2. Quyết định

**Thêm lệnh `demo.py --review <thư mục>`: kiểm máy ($0) rồi gọi một agent CLI chỉ-trả-lời (mặc định `agy`, đổi sang `claude` bằng `.env`), agent không có công cụ, không ghi file. `demo.py` tự kiểm JSON trả về rồi ghi `_script_review.json` theo `sid`, gắn băm bố cục. Studio tự chạy review dưới dạng tiến trình nền riêng, không giữ slot job (người vẫn sửa bố cục được), sau khi viết kịch bản và sau khi AI viết lại; kết quả hiện trên từng cảnh ở "Soạn bố cục". Chỉ gắn cờ: không sửa `script.json`, không chặn dựng, không chặn duyệt. Phần tạo ảnh AI là giai đoạn 2, chỉ làm khi việc Dev-0 chứng minh `agy` tạo được file ảnh với $0. Ảnh chỉ ghi vào thư mục không còn `stage` (sau khi dựng), qua `demo.py --fill-images`, theo đúng luật tải ảnh của Studio. Cổng `visual_ok` vẫn do người bấm.**

| # | Quyết định |
|---|-----------|
| Q-1 | **Agent chạy bằng gì**: biến `SCRIPT_REVIEW_AGENT = off | agy | claude`. Không đặt biến = `off` (máy đang chạy không đổi hành vi). `.env.example` khuyên `claude` (xem C-0024-2). `agy`: `agy --model "$SCRIPT_REVIEW_MODEL" --print-timeout <giây> --output-format json -p "<prompt>"`, **không** `--mode accept-edits`, **không** `--dangerously-skip-permissions`. `claude`: `claude -p --output-format json --tools ""` (không công cụ nào) với prompt qua stdin. Model `agy` lấy từ `SCRIPT_REVIEW_MODEL` (mặc định `Gemini 4 Neon (Medium)`) vì tên model `agy` đã đổi một lần (2026-12-01). |
| Q-2 | **Agent không đọc thư mục**. `demo.py` dựng prompt từ `script.json` + `product.json`/`topic.json` (tên, loại video, `notes`, `audience`, từng cảnh: `sid`, `kind`, `brief`, `line`, `text`, kết quả kiểm máy về hình). Agent trả JSON theo lược đồ cố định. Dữ liệu từ trang TikTok vào prompt nhưng agent không có công cụ, nên câu lệnh lạ trong dữ liệu không làm gì được (C-0024-2). |
| Q-3 | **Ba mục chấm mỗi cảnh**: `images` (`ok` / `missing` / `na`, do máy chấm, không hỏi agent), `nature` (`ok` / `flag`: đúng tính chất sản phẩm, chủ đề, du lịch), `voice` (`ok` / `flag`: lời đọc rõ, đúng ngôn ngữ, không quá dài, không ký hiệu khó đọc). Mỗi cảnh có `problems` (tối đa 3 câu tiếng Việt, mỗi câu ≤ 200 ký tự) và `suggestion` (≤ 300 ký tự, chỉ là gợi ý, Studio không tự chép vào lời đọc). Video du lịch **không** chấm lại dữ kiện so với nguồn (đã có DR-0018). |
| Q-4 | **Kết quả**: `<thư mục>/_script_review.json` (tên bắt đầu `_` nên Drive bỏ qua). Trường: `version`, `layout_hash`, `agent`, `model`, `at`, `status` (`running` / `ok` / `flag` / `error` / `skipped`), `reason`, `scenes[]` theo `sid` (travel không có `sid` thì theo `index`). Ghi `_tmp_` rồi `os.replace`. **Không** ghi gì vào `script.json`. |
| Q-5 | **Băm bố cục** `layout_rules.layout_hash(segments)` = sha256 của danh sách `(sid, kind, brief, line, text, image_slot)` sau `norm_line`. Một hàm dùng chung cho `demo.py` và `studio.py`. Băm khác bố cục hiện tại → Studio hiện "Kết quả review cho bố cục cũ" và nút "Review lại", không hiện cờ cũ lên cảnh. |
| Q-6 | **Đồng bộ hay nền**: Studio chạy `demo.py --review` bằng `Popen` **riêng**, biến `_review_proc`, khoá riêng, **không** dùng `_job_lock` / slot job. Lý do: `PUT /layout` cần slot job trống; nếu review chiếm slot thì người phải chờ mới sửa được bố cục. Mỗi lúc chỉ 1 review. Đang có review khác → lần mới ghi `status: skipped, reason: busy`. Review chỉ đọc `script.json`, ghi file riêng, nên chạy song song với `PUT /layout` an toàn. |
| Q-7 | **Khi nào tự chạy**: khi job `create` (sản phẩm, chủ đề) hoặc `rewrite` kết thúc mã 0 và thư mục có `stage = script_review`; khi job `create` du lịch kết thúc mã 0. Nút "Review lại" (`POST /videos/{f}/review`, header `X-Studio: 1`) chạy tay. CLI: `demo.py --review <thư mục>`. Claude Code: lệnh `/script-review <thư mục>` (file `agent/commands/script-review.md`) chạy đúng lệnh CLI này. Mod Claude Code nháp không dùng. |
| Q-8 | **Lỗi và quá giờ**: thiếu lệnh `agy`/`claude` → `skipped`, `reason` "Chưa cài agy". Mã thoát khác 0, JSON sai lược đồ, rỗng → `error`, giữ nguyên kết quả cũ nếu có (ghi `last_error`, không xoá cờ cũ). Quá `SCRIPT_REVIEW_TIMEOUT_S` (mặc định 300) → giết cả nhóm tiến trình, `error`, `reason` "Quá thời gian". Service khởi động lại khi đang `running` → Studio coi `running` quá `SCRIPT_REVIEW_TIMEOUT_S` + 60 giây là `error`. `demo.py --review` luôn thoát **0** khi đã ghi được file kết quả (kể cả `error`), chỉ thoát khác 0 khi thư mục không đọc được. Mọi lỗi review **không** đổi `stage`, `status` trên Sheet, nút "Dựng video theo bố cục này" hay "Duyệt". |
| Q-9 | **Hiển thị** (Soạn bố cục và trang video du lịch): dải trên cùng "Đang review kịch bản…" / "Review xong: N cảnh cần xem" / "Review lỗi: <lý do>. Bạn vẫn dựng được video" / "Kết quả review cho bố cục cũ". Mỗi cảnh một nhãn: "Ổn", "Cần xem" (kèm `problems`, `suggestion`), "Thiếu hình". Không có nút "Áp dụng gợi ý". |
| Q-10 | **Tạo ảnh AI (giai đoạn 2, cổng Dev-0)**: biến `AI_IMAGE_AGENT = off | agy`, không đặt = `off`. Chỉ chạy bằng nút "Nhờ AI tạo ảnh cho cảnh này" hoặc `demo.py --fill-images <thư mục> [--scenes 2,3]`, **không** tự chạy sau review. Chỉ nhận thư mục **không có `stage`** (C-0014-9), cảnh thiếu hình mà luật cho dùng AI: video sản phẩm style `story` → cảnh `kind = story`, prompt lấy từ `image_prompt`; du lịch → cảnh `ai_ok = true`, không thuộc `END_KINDS`, không có `own_photo`, tổng ảnh AI sau khi thêm ≤ `MAX_AI_IMAGES`, prompt lấy từ `paste_prompt`. Agent ghi ảnh vào thư mục tạm riêng (`--add-dir <tmp>`); `demo.py` kiểm (đúng định dạng ảnh như `_sniff_image`, ≤ 20 MB, cạnh ≥ 720 px), rồi `os.replace` thành `canh_{i+1}.png`, xoá `tu_chup_{i+1}.*` nếu có (C-0019-4), đặt `needs_render = true`, ghi `segments[i].ai_image = {by, model, sha256, at}`. **Không** đặt `visual_ok`, **không** tự dựng lại. Studio hiện "Đã có ảnh AI cho cảnh N, hãy bấm Dựng lại video rồi xem hình". |
| Q-11 | `--fill-images` dùng slot job thường của Studio (có ghi file trong thư mục video), action `fill_images`, tên hiển thị "AI tạo ảnh". |

## 3. Các phương án

### 3.1 Agent chạy bằng gì

| Phương án | Chọn | Lý do |
|-----------|------|-------|
| A. `agy` (Gemini) mặc định, `claude -p` thay được bằng `.env` | ⭐ | Quota tách khỏi gói Claude (người dùng đã gần chạm giới hạn tuần). `agy` có `--output-format json`, `--print-timeout`, `--json-schema`. Đổi được không sửa code |
| B. Chỉ `claude -p` | | Chất lượng tiếng Việt có thể tốt hơn (chưa đo) nhưng ăn vào quota Claude đang thiếu |
| C. Groq trong `demo.py` (như DR-0018) | | $0, có sẵn, nhưng cùng model viết kịch bản tự chấm lại chính nó. Issue yêu cầu agent. Giữ làm hướng dự phòng nếu `agy` không ổn (câu hỏi mở Q-3) |
| D. Mod Claude Code (hook `tool.call`) | | Không thấy job Studio (subprocess của service). Cho agent toàn quyền ghi file, vượt qua luật tải ảnh của Studio |

### 3.2 Đồng bộ hay nền

| Phương án | Chọn | Lý do |
|-----------|------|-------|
| A. Tiến trình nền riêng, không giữ slot job, ghi file riêng | ⭐ | Người sửa bố cục ngay, không phải chờ. Không đụng `script.json` nên không tranh ghi |
| B. Chạy nối trong `--create-json` (cùng job) | | Tạo video lâu thêm tối đa 5 phút, chặn mọi nút trong lúc đó. Review lỗi dễ làm hỏng bước tạo |
| C. Job thường xếp sau job tạo | | Chiếm slot job: `PUT /layout`, "AI viết lại" trả 409 trong lúc review |

### 3.3 Tạo ảnh

| Phương án | Chọn | Lý do |
|-----------|------|-------|
| A. `agy` ghi vào thư mục tạm, `demo.py` kiểm rồi đặt tên, chỉ khi không có `stage`, người bấm | ⭐ (có điều kiện Dev-0) | Giữ nguyên luật tải ảnh, giới hạn 4 ảnh AI, cổng `visual_ok` |
| B. Agent tự ghi `canh_{i+1}.*` vào thư mục video (như mod nháp) | | Bỏ qua C-0014-9 (đang soạn bố cục thì `canh_N` theo thứ tự cũ), bỏ qua kiểm định dạng và giới hạn |
| C. Gemini API ảnh | | Cần billing, free tier = 0 |
| D. Subagent Claude | | Không tạo được ảnh |

## 4. Thay đổi cấu trúc

| Dữ liệu / file | Trước | Sau | Lý do |
|----------------|-------|-----|-------|
| `<thư mục>/_script_review.json` | Không có | Kết quả review theo cảnh, băm bố cục | Q-4 |
| `script.json → segments[i].ai_image` | Không có | `{by, model, sha256, at}` khi ảnh do agent tạo | Q-10, truy vết |
| `layout_rules.layout_hash()` | Không có | Hàm dùng chung | Q-5 |
| `script_review.py` (root, stdlib) | Không có | Prompt, lược đồ JSON, kiểm máy, gọi CLI agent, kiểm kết quả | `demo.py` đã 3046 dòng |
| `.env` | — | `SCRIPT_REVIEW_AGENT`, `SCRIPT_REVIEW_MODEL`, `SCRIPT_REVIEW_TIMEOUT_S`, `AI_IMAGE_AGENT` | Q-1, Q-8, Q-10 |

Luồng:

```
Studio: create / rewrite xong (mã 0, stage=script_review)   hoặc   create-travel xong (mã 0)
  → _watch thấy mã 0 → _start_review(folder)  [Popen riêng, không giữ slot job]
      demo.py --review <thư mục>
        → ghi _script_review.json {status: running}
        → kiểm máy (hình, độ dài, loại cảnh)      $0
        → SCRIPT_REVIEW_AGENT=agy|claude: gọi CLI, không công cụ, timeout
        → kiểm JSON theo lược đồ → ghi {status ok|flag|error|skipped, layout_hash, scenes[]}
  → GET /videos/{f} trả kèm review (+ stale nếu băm khác)
  → Soạn bố cục: nhãn mỗi cảnh. "Dựng video theo bố cục này" không bị chặn.

Giai đoạn 2 (sau Dev-0, thư mục không còn stage):
  Người bấm "Nhờ AI tạo ảnh cho cảnh này" → job fill_images → demo.py --fill-images
    → agy ghi ảnh vào tmp → kiểm → canh_{i+1}.png, needs_render=true
  → người bấm Dựng lại video → xem hình → "Dùng hình này" (visual_ok, như cũ)
```

## 5. Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 0 | Kiểm `agy` tạo được file PNG từ một prompt không (lệnh, model, file ra, có tốn tiền/billing không, thời gian). Ghi kết quả vào mục 13 | Dev (spike, ≤ 1 giờ) | `agy --help`, prompt mẫu trong `prompts.txt` | Có / không + lệnh chính xác | Báo cáo Dev |
| 1 | `script_review.py`: kiểm máy, prompt, lược đồ, gọi CLI, kiểm kết quả, ghi file nguyên tử; `--selftest` với CLI giả | Dev nhóm A | DR này | Module + selftest | root |
| 2 | `layout_rules.layout_hash()` + assert trong `_selftest` | Dev nhóm A | Q-5 | Hàm | `layout_rules.py` |
| 3 | `demo.py --review`, `--fill-images` (chỉ khi Dev-0 = có) | Dev nhóm A | Q-7, Q-10 | Cờ CLI | `demo.py` |
| 4 | `studio.py`: `_start_review` (Popen riêng, timeout, khoá riêng), gọi từ `_watch` sau create/rewrite/create-travel mã 0; `POST /videos/{f}/review`; trả review + `stale` trong `video_detail`; job `fill_images` | Dev nhóm B (sau khi nhóm A chốt tên lệnh) | Q-6..Q-11 | API | `backend/app/api/studio.py` |
| 5 | `studio.html`: dải trạng thái, nhãn từng cảnh, "Review lại", "Nhờ AI tạo ảnh cho cảnh này" (giai đoạn 2) | Dev nhóm B | Q-9 | UI | `backend/app/web/studio.html` |
| 6 | `agent/commands/script-review.md` (lệnh Claude Code gọi CLI) | Dev nhóm A | Q-7 | Lệnh | `agent/commands/` |
| 7 | Review bảo mật subprocess (không công cụ, không `--dangerously-skip-permissions`, killpg, đường dẫn tmp), tranh ghi file, tiến trình mồ côi khi service tắt | Tech Lead | Diff | Bug / Tối ưu / Nợ | — |
| 8 | Soát diff theo bảng D, C-0024-n, hồi quy DR-0014/0015/0019 | Reviewer | Diff | Góp ý | — |
| 9 | Chạy bảng D và E trên bản sao (CLI agent giả + 1 lần `agy` thật nếu người dùng đồng ý) | Tester | DR, `sandbox-render` | Báo cáo | thư mục tạm |
| 10 | Đọc nhãn và thông báo trên Studio có dễ hiểu cho người vận hành không | MKTG | Ảnh chụp Studio | Góp ý chữ | — |
| 11 | Cập nhật SSoT (mục 8), điền Kết quả | BA | Báo cáo các vai | Tài liệu | docs |

Nhóm A và B không sửa chung file, chạy song song được sau khi chốt tên lệnh và lược đồ `_script_review.json` theo Q-4.

## 6. Ràng buộc mới

| Mã | Ràng buộc | Lý do | Phạm vi | Gỡ khi |
|----|-----------|-------|---------|--------|
| C-0024-1 | Review chỉ gắn cờ. Không ghi `script.json` (trừ `ai_image` ở Q-10), không đổi `stage`, status Sheet, không chặn "Dựng video theo bố cục này", "Dựng lại", "Duyệt" | Issue #91: không tự sửa, không chặn dựng | `demo.py --review`, `studio.py` | Người dùng quyết khác bằng DR mới |
| C-0024-2 | Agent review chạy **không công cụ** (không đọc/ghi file, không lệnh shell) và **cô lập**: môi trường chỉ có `PATH`, `HOME`, `LANG`, `TMPDIR`, `USER` (`USER` cần để `claude` đọc đăng nhập trong keychain; không có khoá `GROQ`/`GEMINI`/`ANTHROPIC`/Drive/Sheet), thư mục làm việc là thư mục tạm rỗng (không phải repo), `claude` thêm `--strict-mcp-config --setting-sources ""` (không nạp MCP, `CLAUDE.md`, cài đặt; đã chạy thật với `haiku`, ra JSON hợp lệ; `--bare` bị bỏ vì mất đăng nhập gói), `agy` thêm `--sandbox`. Mặc định chỉ dùng `claude`; `SCRIPT_REVIEW_AGENT=agy` vẫn chọn được nhưng **A-2 chưa kiểm**, chỉ bật khi đã kiểm. Cấm `--dangerously-skip-permissions`, `--mode accept-edits`, `--mode auto` khi gọi `agy` cho review | Dữ liệu trang TikTok vào prompt; agent không quyền thì không thể bị lợi dụng | `script_review.py` | — |
| C-0024-3 | Review và tạo ảnh không gọi Gemini TTS, Gemini API ảnh, Groq | Mục tiêu $0, quota TTS 10 lượt/ngày | `script_review.py`, `--fill-images` | — |
| C-0024-4 | Ảnh do agent tạo chỉ vào thư mục video qua `demo.py --fill-images`, chỉ khi không có `stage`, theo đúng luật tải ảnh của `_upload_image` (cảnh `story` / `ai_ok`, ≤ `MAX_AI_IMAGES`, xoá `tu_chup_` cùng cảnh). Không bao giờ đặt `visual_ok` | C-0014-9, DR-0015 § 4.9, DR-0019 | `demo.py`, `studio.py` | — |
| C-0024-5 | Review không giữ slot job của Studio, mỗi lúc tối đa 1 tiến trình review, quá `SCRIPT_REVIEW_TIMEOUT_S` bị giết cả nhóm tiến trình (agent chạy trong session riêng; nếu Studio bị tắt giữa chừng, tiến trình agent có thể chạy tối đa timeout (300s) rồi tự chết) | Người phải sửa bố cục được ngay; không để tiến trình treo | `studio.py` | — |
| C-0024-6 | Biến không đặt = tắt (`SCRIPT_REVIEW_AGENT`, `AI_IMAGE_AGENT`) | Máy đang chạy không đổi hành vi khi cập nhật code | `.env.example`, code | — |

supersedes: không có.

## 7. Tiêu chí hoàn thành (DoD)

### 7.1 Bảng quyết định cho code

CLI giả: script `fake_agent` trong thư mục tạm, trỏ bằng `PATH`, in JSON định sẵn / thoát mã lỗi / ngủ quá giờ. Mọi ca chạy trên bản sao (`scripts/sandbox_render.py` hoặc copy thư mục), không gọi Gemini.

| # | Loại | Điều kiện đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|-------------------|------------------|-----------|
| D-1 | Bình thường | Bản sao thư mục sản phẩm `stage=script_review`, `SCRIPT_REVIEW_AGENT=agy` (giả, trả JSON hợp lệ có 1 cảnh `flag`) | `demo.py --review` thoát 0; `_script_review.json` có `status=flag`, `scenes` đủ mọi `sid`, `layout_hash == layout_rules.layout_hash(segments)` | `python -c` so băm; `jq '.scenes|length'` |
| D-2 | Bình thường | Như D-1, agent giả trả mọi cảnh `ok` | `status=ok`; `sha256(script.json)` trước = sau | `shasum` trước/sau |
| D-3 | Bình thường | Video chủ đề (`kind=topic`) `stage=script_review` | Prompt có loại video "chủ đề" và luật "không hứa hiệu quả cơ thể"; `images=na` cho cảnh dùng ảnh chủ đề khi có `anh_sp_*` | Agent giả ghi prompt nhận được ra file; `grep` |
| D-4 | Bình thường | Studio: tạo video sản phẩm (Groq thật được, hoặc bản sao + gọi `_watch` giả mã 0) | Sau job create, `_script_review.json` xuất hiện mà `GET /job` vẫn `done`; `PUT /layout` trong lúc review chạy trả 200 | `curl` với `X-Studio: 1` |
| D-5 | Bình thường | `POST /videos/{f}/review` thiếu `X-Studio` | 403 (như mọi API ghi, C-0001-3) | `curl` |
| D-6 | Lỗi | `SCRIPT_REVIEW_AGENT=agy`, không có `agy` trong `PATH` | Thoát 0, `status=skipped`, `reason` chứa "Chưa cài" | `jq .status` |
| D-7 | Lỗi | Agent giả thoát mã 1 / in chữ không phải JSON / thiếu `sid` | `status=error`; nếu trước đó có kết quả `flag` thì `scenes` cũ giữ nguyên, thêm `last_error` | `jq` trước/sau |
| D-8 | Lỗi | Agent giả ngủ 600 s, `SCRIPT_REVIEW_TIMEOUT_S=5` | Sau ≤ 10 s: `status=error`, `reason` "Quá thời gian", không còn tiến trình con | `pgrep -f fake_agent` rỗng |
| D-9 | Lỗi | Review `error`, người bấm "Dựng video theo bố cục này" | `--continue` chạy bình thường, thoát 0 | log job |
| D-10 | Biên | Sau khi review xong, `PUT /layout` đổi lời cảnh 2 | `video_detail` trả `review.stale = true`; Studio hiện "Kết quả review cho bố cục cũ", không hiện cờ cũ trên cảnh | `curl` + nhìn UI |
| D-11 | Biên | Đang có review chạy, job create thứ hai xong | Review thứ hai ghi `status=skipped`, `reason=busy`; không có 2 tiến trình review | `pgrep` |
| D-12 | Biên | `SCRIPT_REVIEW_AGENT` không đặt | Không tiến trình review nào được tạo; không có `_script_review.json`; Studio không hiện dải review | `ls`, UI |
| D-13 | Biên | Agent giả trả `problems` 10 câu, câu 1000 ký tự, có HTML `<script>` | Lưu tối đa 3 câu, cắt 200 ký tự; Studio hiện dạng chữ thường (không chạy HTML) | `jq`; xem UI |
| D-14 | Biên | `_script_review.json` có `status=running`, `at` cũ hơn timeout + 60 s (service đã khởi động lại) | `video_detail` trả `error`, `reason` "Review bị ngắt" | `curl` |
| D-15 | Bình thường (GĐ 2) | Bản sao travel không `stage`, cảnh 3 `ai_ok=true` thiếu hình, 2 ảnh AI đã có; `AI_IMAGE_AGENT=agy` (giả: ghi PNG 1080×1920 vào tmp) | `canh_3.png` có; `segments[2].ai_image.sha256` khớp file; `needs_render=true`; **không** có `visual_ok` mới | `shasum`, `jq` |
| D-16 | Lỗi (GĐ 2) | `--fill-images` khi có `stage` | Thoát 9, không file nào đổi | mã thoát + `shasum` thư mục |
| D-17 | Lỗi (GĐ 2) | Travel cảnh `ai_ok=false` (visa) / cảnh `outro` / đã đủ 4 ảnh AI | Không tạo ảnh cảnh đó, log lý do tiếng Việt, thoát 4 | log |
| D-18 | Lỗi (GĐ 2) | Agent giả ghi file `.txt` đổi đuôi `.png` / ảnh 100×100 / ghi ra ngoài thư mục tmp | Bị loại, không có `canh_N.*` mới | `ls` |
| D-19 | Hồi quy | `demo.py --sheet` / `--csv` / `--travel --sheet` chạy CLI | Không gọi review (chỉ Studio và `--review` chạy tay) | `grep "review" log` |
| D-20 | Hồi quy | `scripts/selfcheck_layout.py`, `python layout_rules.py`, `python script_review.py --selftest` | Đều in OK | chạy lệnh |
| D-21 | Hồi quy | Duyệt video travel còn cảnh chưa `visual_ok` sau khi agent tạo ảnh | Vẫn 409 / exit 4 như DR-0015 | `curl` approve |
| D-22 | Hồi quy | Grep code mới | Không có `gemini` TTS/ảnh, `groq`, `--dangerously-skip-permissions`, `accept-edits` trong `script_review.py` | `grep -n` |

### 7.2 Bảng E2E (người vận hành, Studio thật, video bản sao hoặc video thử)

| # | Bước | Thấy gì | Đạt khi |
|---|------|---------|---------|
| E-1 | Bật `SCRIPT_REVIEW_AGENT=agy`, khởi động lại Studio (`scripts/mo-studio.command`), "+ Tạo video mới" từ link TikTok Shop | Màn "Soạn bố cục" mở; trên cùng "Đang review kịch bản…" | Sửa được lời cảnh ngay, không báo "Đang có một việc khác chạy" |
| E-2 | Chờ tối đa 5 phút, tải lại trang | Mỗi cảnh có nhãn "Ổn" / "Cần xem" / "Thiếu hình" | Nhãn "Cần xem" có câu lý do tiếng Việt |
| E-3 | Sửa lời cảnh có cờ, bấm Lưu | "Kết quả review cho bố cục cũ" + "Review lại" | Bấm "Review lại" → kết quả mới |
| E-4 | Bấm "Dựng video theo bố cục này" khi còn "Cần xem" | Video dựng bình thường | Không bị chặn |
| E-5 | Tắt mạng / gỡ `agy` khỏi PATH, tạo video | "Review lỗi: … Bạn vẫn dựng được video" | Mọi nút khác hoạt động |
| E-6 | Video chủ đề "Bài tập, mẹo, kiến thức" | Như E-1, E-2 | Cờ không đòi giá/giỏ hàng |
| E-7 | Video du lịch từ dòng tab Travel | Trang video có dải review, không chấm lại dữ kiện nguồn | Cờ soát lời DR-0018 vẫn hiện riêng như cũ |
| E-8 (GĐ 2) | Video travel `needs_images`, bấm "Nhờ AI tạo ảnh cho cảnh này" ở cảnh được dùng AI | "AI tạo ảnh" chạy, rồi "Đã có ảnh AI cho cảnh N, hãy bấm Dựng lại video rồi xem hình" | Sau Dựng lại, ảnh có nhãn "AI-generated image"; vẫn phải bấm "Dùng hình này" mới duyệt được |
| E-9 (GĐ 2) | Cảnh visa / hộ chiếu | Không có nút "Nhờ AI tạo ảnh" | Chỉ có "Ảnh tôi tự chụp" như DR-0019 |

### 7.3 Cổng chất lượng

- Reviewer, Tech Lead không còn Bug mở. Tester chạy đủ D-1..D-22 (D-15..D-18 chỉ khi Dev-0 = có), kết quả ghi nguyên văn vào mục 13.
- MKTG đồng ý chữ trên nhãn và dải trạng thái.
- Tài liệu mục 8 cập nhật xong, tên lệnh/biến/nhãn khớp code.

## 8. Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung cần sửa | Xong |
|----------|------------------|------|
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Review kịch bản, `_script_review.json`, tiến trình nền riêng | ☐ |
| `docs/specs/architecture/capabilities/travel-content.md` | Review trên video du lịch; ảnh AI do agent (GĐ 2), `ai_image` | ☐ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Đọc nhãn review, "Review lại", lỗi review không chặn; "Nhờ AI tạo ảnh" (GĐ 2) | ☐ |
| `.claude/CLAUDE.md` | Lệnh `--review`, `--fill-images`, `/script-review`, biến `.env`, dòng chi phí agent | ☐ |
| `.env.example` | 4 biến ở mục 4 | ☐ |
| `TODO.md` | Trạng thái DR-0024, kết quả Dev-0, quota `agy` khi đo được | ☐ |

## 9. File thay đổi

| File | Loại |
|------|------|
| `script_review.py` | Mới |
| `agent/commands/script-review.md` | Mới |
| `demo.py` | Sửa (cờ `--review`, `--fill-images`) |
| `layout_rules.py` | Sửa (`layout_hash`) |
| `backend/app/api/studio.py` | Sửa |
| `backend/app/web/studio.html` | Sửa |
| `.env.example` | Sửa |
| `travel.py`, `app.html`, `creator.py` | Không đổi |

## 10. Rủi ro và giả định

| Mã | Nội dung | Ảnh hưởng | Cách xử lý |
|----|----------|-----------|------------|
| R-1 | `agy` không tạo được file ảnh, hoặc cần trả phí | Không làm được GĐ 2 | Cổng Dev-0. Không đạt thì bỏ GĐ 2, giữ cách tạo ảnh tay trong Gemini app |
| R-2 | Tên model `agy` đổi (đã xảy ra 2026-12-01) | Review lỗi hàng loạt | `SCRIPT_REVIEW_MODEL` trong `.env`; lỗi chỉ thành `status=error`, không chặn gì |
| R-3 | Agent chấm sai hoặc quá khắt khe | Người vận hành bỏ qua mọi cờ | Chỉ gắn cờ; MKTG xem 5 video đầu, BA ghi tỉ lệ cờ đúng/sai vào `TODO.md` |
| R-4 | Quota `agy` / Claude hết giữa ngày | Review `error` | Không chặn dựng; số quota chưa rõ, đo sau 1 tuần |
| R-5 | Service tắt khi review đang chạy | Tiến trình mồ côi, `running` mãi | `start_new_session` + timeout trong chính `demo.py --review`; Studio coi `running` quá hạn là lỗi (D-14) |
| R-6 | Ảnh AI do agent tạo có chữ, logo, người thật | Rủi ro vi phạm | Cổng `visual_ok` do người bấm (C-0024-4); prompt giữ `NO_TEXT_RULE` |
| A-1 | `claude -p --tools ""` tắt mọi công cụ | C-0024-2 | Tech Lead kiểm bằng `claude --help` trên máy khi review |
| A-2 | `agy -p` không có công cụ ghi file khi không có `--mode accept-edits` (**chưa kiểm**, vì vậy `agy` không phải mặc định; đã thêm `--sandbox`) | C-0024-2 | Tech Lead/Tester kiểm: prompt yêu cầu ghi file → không file nào được tạo |

## 11. Những gì KHÔNG làm

- Không tự sửa lời, không có nút "Áp dụng gợi ý" (người tự chép nếu muốn).
- Không tự dựng lại, không tự duyệt, không tự đăng, không tự đặt `visual_ok`.
- Không chấm lại dữ kiện du lịch so với nguồn (đã có DR-0018).
- Không tạo clip AI (`canh_N.mp4`), chỉ ảnh.
- Không tạo ảnh khi đang soạn bố cục (C-0014-9).
- Không thêm bước soạn bố cục cho du lịch (đã ngoài phạm vi DR-0014, DR-0023).
- Không dùng mod Claude Code nháp; không chạy review cho lệnh CLI `--sheet` / `--csv` / `--travel`.
- Không gọi Gemini TTS, Gemini API ảnh, API trả phí.

## 12. Câu hỏi mở cho người dùng

| Mã | Câu hỏi | Đề xuất của BA | Trả lời |
|----|---------|----------------|---------|
| Q-1 | Agent mặc định là `agy` hay `claude -p`? | `agy` (không ăn quota Claude). Đổi bằng `.env` | **`claude`** mặc định khi bật mà không chỉ định (`SCRIPT_REVIEW_AGENT=on`). Biến không đặt vẫn là tắt (C-0024-6). Model mặc định `haiku` (nhanh) |
| Q-2 | Cho phép Dev-0 chạy thử `agy` tạo 1 ảnh thật (có thể tốn quota Google của tài khoản, số lượt chưa rõ)? Nếu `agy` không tạo được ảnh thì bỏ giai đoạn 2? | Cho chạy 1 lần; không được thì bỏ GĐ 2 | Cho thử 1 ảnh (không Gemini API/billing); không được thì bỏ GĐ 2. **Kết quả: không được, GĐ 2 bỏ** (mục 13) |
| Q-3 | Nếu `agy` review chậm hoặc hay lỗi, có chấp nhận đổi sang Groq (đã free, đã dùng) dù cùng model viết kịch bản? | Đo 1 tuần rồi quyết bằng DR mới | Chấp nhận fallback Groq. Chưa làm trong đợt này (C-0024-3 đang cấm Groq); làm bằng DR mới sau khi đo tỉ lệ lỗi, chỉ nới tối đa 1 lượt Groq mỗi lần review |
| Q-4 | Review du lịch chạy sau khi dựng xong (không có bước soạn bố cục). Có cần không, hay chỉ làm sản phẩm + chủ đề trước? | Làm cả du lịch (chỉ hình, tính chất, lời đọc tiếng Anh); bỏ nếu muốn PR nhỏ hơn | Làm cả du lịch ngay đợt này |
| Q-5 | Thời gian chờ tối đa 5 phút cho một lần review có ổn không? | 300 giây | 300 giây ổn, ưu tiên nhanh: prompt gọn, model nhanh |

## 13. Kết quả

_Điền sau khi Dev, Reviewer, Tech Lead, Tester, MKTG xong._

| Việc | Trạng thái | Ghi chú |
|------|-----------|---------|
| Dev-0 (agy tạo ảnh) | **Không đạt, bỏ giai đoạn 2 (Q-10, Q-11, C-0024-4, D-15..D-18, E-8, E-9)** | 2026-12-06. `agy --model "Gemini 4 Neon (Medium)" --add-dir <tmp> --mode accept-edits -p "tạo ảnh quả táo, lưu <tmp>/apple.png"`: 45 giây, in "Generating the image…" nhưng thư mục tạm rỗng, không file ảnh nào xuất hiện ở máy; hỏi lại trong cùng phiên agent xác nhận chưa tạo file. `agy -p` trả JSON `{status, response}` nên dùng được cho review văn bản. Không tốn Gemini API/billing |
| Giai đoạn 1 (review) | Đã code | `script_review.py`, `demo.py --review`, `layout_rules.layout_hash`, Studio (`POST /videos/{f}/review`, dải + nhãn), `.env.example`, `agent/commands/script-review.md` |

## 14. Liên quan

- DR-0001 (Studio, C-0001-2, C-0001-3), DR-0014 (Soạn bố cục, C-0014-9), DR-0015 (ảnh travel, `visual_ok`), DR-0018 (soát lời travel), DR-0019 (ảnh từng cảnh), DR-0020 (C-0020-4 timeout job), DR-0022, DR-0023 (nháp, issue #89).
- Code: `backend/app/api/studio.py` (`_start_job`, `_watch`, `_upload_image`), `layout_rules.py`, `demo.py` (`run_one`, `run_topic`, `write_image_prompts`), `travel.py` (`ai_ok`, `MAX_AI_IMAGES`, `END_KINDS`).
- Mod nháp tham chiếu: `~/.claude/dev-mods/018d613e-8e1a-4673-9edb-eafd98109d5a/script-review/hooks/register.tsx`.
