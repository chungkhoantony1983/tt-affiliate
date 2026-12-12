# DR-0027: Khoá job Studio bền qua restart, nút Dừng, nhãn "Tạo lỗi"

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt (2026-12-12) | 2026-12-12 | BA (theo audit Tech Lead T-1, T-3) | Người dùng |

Issue: #58 (comment "Scope update after audit 2026-12-12"), cấp **M**. Nhánh `fix/issue-58-studio-job-lock-cancel`.

## Bối cảnh

- **T-1 (Bug, Cao)**: trạng thái job chỉ nằm trong RAM (`_job`, `_proc`, `studio.py:347-353`), còn `demo.py` chạy `start_new_session=True` (`:440-442`, `:465-471`) nên sống tiếp khi Studio tắt. Restart Studio giữa job → `_proc = None` → `_no_job_or_409()` cho qua → job thứ hai chạy chồng trên cùng thư mục (đổi tên file theo `_rename_plan.json` bị hai tiến trình cùng làm). Bộ đếm 20 phút (C-0020-4, `_watch`) cũng mất theo.
- **T-3 (Bug, TB)**: không có cách dừng job. Hiện chỉ có tự dừng sau 1200 s (`STUDIO_JOB_TIMEOUT_S`, C-0020-4); trong 20 phút đó mọi nút ghi trả 409.
- **Thư mục tạo hỏng bị ẩn**: `run_one` (`demo.py:2428`) tạo thư mục trước khi gọi Groq; Groq/TTS lỗi thì thư mục không có `video.mp4` và không có `script.json → stage`, nên `_folders()` (`studio.py:180`) bỏ qua. Người vận hành không thấy, không xoá được (nút Xoá của #55 đi qua `_folder_or_404`). Ví dụ trong issue: `audio_3.mp3` 0 byte, không `script.json`.
- Đã có sẵn: nhật ký đổi tên `_rename_plan.json` + `--continue` làm tiếp (C-0014-11), ghi JSON nguyên tử (C-0014-13), Xoá video vào `_trash` (#55), header `X-Studio: 1` (C-0001-3).
- Ràng buộc ngoài: không đụng `app.html`/scope TikTok (đang xét duyệt). #117 (hàng đợi), #120, #106 phụ thuộc vào khoá này.
- **Chi phí: $0.** Không gọi Groq, Gemini, Drive, Sheet. Dừng một job giữa chừng có thể làm mất lượt đã dùng của job đó (Groq/Gemini đã gọi trước khi dừng); không phát sinh lượt mới.

## Quyết định

**Studio ghi khoá `storage/studio-logs/job.pid` khi bắt đầu job, xoá khi job kết thúc; khi không có `_proc` trong RAM thì đọc khoá, pid còn sống và đúng là `demo.py` → coi là đang chạy (409, có thể Dừng, vẫn tự dừng sau 20 phút tính từ `started_at`). Thêm `POST /job/cancel` gửi SIGTERM cả nhóm, 10 s sau SIGKILL, job hiện "Đã dừng", thư mục giữ nguyên. Thư mục không có `video.mp4` và không có `stage` hiện trong danh sách với nhãn "Tạo lỗi", chỉ xem và xoá.**

## Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | File khoá `job.pid` (JSON) + kiểm pid sống + tên lệnh | ⭐ | Ít code, không thêm thư viện, đủ cho 1 service 1 máy; mở rộng thành danh sách cho #117 |
| B | `fcntl.flock` trên file khoá do chính `demo.py` giữ | | Phải sửa `demo.py`, `travel.py`, `poetry.py`; khoá theo tiến trình con khó đọc thông tin job (thư mục, log) khi Studio khởi động lại |
| C | Khi Studio tắt thì giết luôn job (`start_new_session=False` / atexit) | | Mất việc đang chạy mỗi lần restart (vd sau merge, xem memory "Restart Studio after merge"); `--reload` của uvicorn sẽ giết job |
| D | Hàng đợi bền (SQLite) ngay bây giờ | | Thuộc #117; lớn hơn cấp M |

## Thay đổi cấu trúc

| Dữ liệu | Trước | Sau |
|---------|-------|-----|
| `storage/studio-logs/job.pid` | Không có | JSON `{version:1, pid, pgid, action, folder, log, started_at}` (epoch giây). Ghi `.tmp` + `os.replace`. Xoá khi `_watch` thấy tiến trình kết thúc |
| `GET /job` | `idle/running/done/error` từ RAM | Thêm nguồn từ `job.pid` khi `_proc` rỗng; thêm `error_kind: "cancelled"` |
| `POST /job/cancel` | Không có | Mới, `require_studio` |
| `GET /videos` | Bỏ thư mục hỏng | Thêm mục `label: "create_failed"` |
| Log job | | Dòng `[JOB_CANCELLED]` khi bị dừng |

## Bảng quyết định (code)

Kiểm bằng FastAPI `TestClient` + `VIDEO_ROOT` tạm + tiến trình giả (`sleep`/script Python nhỏ thay `DEMO`, cùng `start_new_session=True`). Không Gemini/Groq/Drive/Sheet.

| # | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|---------|-------------------|-----------|
| D-1 | Bình thường | Bắt đầu job `render` | `job.pid` tồn tại, `pid` = `_proc.pid`, `pgid` = `pid`, `folder`, `action` đúng | Đọc JSON |
| D-2 | Bình thường | Job thoát (0 hoặc khác 0) | `job.pid` bị xoá; `GET /job` như cũ (`done`/`error`) | `Path.exists()` False |
| D-3 | Hồi quy T-1 | Job đang chạy; giả lập restart (đặt lại `_proc=None`, `_job={}`), gọi `POST /videos/{f}/render` và `POST /create` | 409 "Đang có một việc khác chạy (...)"; `GET /job` → `running`, `action`/`folder` từ khoá | Mã HTTP + JSON |
| D-4 | Biên | `job.pid` có pid đã chết | Khoá bị xoá, job mới được nhận (200) | Mã HTTP, file mất |
| D-5 | Biên | `job.pid` có pid sống nhưng không phải `demo.py` (pid bị tái dùng) hoặc JSON hỏng | Coi là chết: dọn khoá, nhận job mới | Ghi pid của `sleep` không chứa `demo.py`; JSON rác |
| D-6 | Biên | Job mồ côi sống, `now - started_at > 1200` | Studio gửi SIGKILL nhóm, ghi `[JOB_TIMEOUT]` vào log, dọn khoá (giữ C-0020-4) | Đặt `started_at` lùi 1300 s |
| D-7 | Bình thường | `POST /job/cancel` khi job chạy | 200; SIGTERM `killpg`; tiến trình con chết ≤ 10 s; nếu bỏ qua SIGTERM thì SIGKILL sau 10 s; log có `[JOB_CANCELLED]`; `GET /job` → `state: error, error_kind: cancelled`; khoá bị xoá | Tiến trình giả bẫy SIGTERM; đo thời gian; `os.killpg(pgid,0)` báo `ProcessLookupError` |
| D-8 | Bình thường | Cancel job mồ côi (sau restart) | Như D-7, dùng `pgid` trong khoá | Như D-3 rồi cancel |
| D-9 | Lỗi | `POST /job/cancel` khi không có job | 409 "Không có việc nào đang chạy" | Mã HTTP |
| D-10 | Bảo mật | `POST /job/cancel` thiếu `X-Studio: 1` | 403 như các API ghi khác | Mã HTTP |
| D-11 | Lỗi | Cancel khi `action = approve` | 409 "Đang duyệt và tải lên Drive, không dừng giữa chừng được" (xem Q-1) | Mã HTTP, tiến trình còn sống |
| D-12 | Hồi quy | Cancel `continue` sau khi `_rename_plan.json` đã ghi | Thư mục giữ nguyên; `--continue` lần sau in "Finishing the renames" và xong; `audio_{i}.mp3` khớp cảnh i | `scripts/selfcheck_layout.py` + cắt giữa chừng trên bản sao |
| D-13 | Bình thường | Thư mục có ảnh `anh_sp_*`, không `video.mp4`, không `script.json` (hoặc không `stage`), không phải thư mục của job đang chạy | `GET /videos` có mục `label: "create_failed"`, `has_video: false`; `GET /videos/{f}` 200 | JSON |
| D-14 | Biên | Thư mục hỏng có tên thời gian ≥ `started_at` của job `create` đang chạy | Không hiện (đang được tạo) | Tạo thư mục tên `<giờ hiện tại>_x` khi job giả chạy |
| D-15 | Lỗi | Thư mục "Tạo lỗi": gọi render/approve/continue/layout/tải ảnh | 404 như hiện nay (chỉ list, xem, xoá được nhận thư mục này) | Mã HTTP |
| D-16 | Bình thường | `DELETE /videos/{f}` với thư mục "Tạo lỗi" | Thư mục vào `VIDEO_ROOT/_trash` | Thư mục cũ mất, `_trash/<tên>` có |
| D-17 | Hồi quy | Job không bị restart/cancel (render, create, rewrite, capcut) | Hành vi, mã thoát, `error_kind`, review sau create/rewrite (DR-0024) không đổi | Chạy lại kiểm của DR-0014/DR-0020/DR-0024 có sẵn |
| D-18 | Hồi quy | Review agent (`_review_proc`) đang chạy | Không bị khoá/cancel đụng tới (C-0024-5) | Cancel job, review vẫn chạy |

## E2E

| # | Kịch bản | Mong đợi |
|---|----------|----------|
| E-1 | TestClient: bắt đầu `continue` giả → tạo app mới (import lại module, như restart) → `POST /videos/{f}/continue` | 409; `GET /job` running |
| E-2 | TestClient: create giả → `POST /job/cancel` → `GET /videos` | Job "Đã dừng"; thư mục hiện "Tạo lỗi"; `DELETE` chuyển vào `_trash` |
| E-3 | Trình duyệt (Tester, bản sao, edge-tts): dựng lại video thật → bấm "Dừng" → bấm "Dựng video theo bố cục này" | Banner "Đã dừng…", nút Dừng biến mất; lần dựng sau xong, `video.mp4` mở được |

## Ràng buộc mới

| Mã | Nội dung | Lý do | Gỡ khi |
|----|----------|-------|--------|
| C-0027-1 | Mọi job Studio chạy `demo.py` phải có khoá `storage/studio-logs/job.pid` từ lúc `Popen` tới lúc tiến trình kết thúc. Kiểm "đang có job" = `_proc` sống **hoặc** khoá trỏ tới pid sống có lệnh chứa `demo.py`. | Restart Studio không được cho job chồng | #117 đổi sang hàng đợi bền (DR mới, supersedes) |
| C-0027-2 | Dừng job = `killpg(pgid, SIGTERM)`, sau 10 s còn sống → `SIGKILL`. Không xoá, không sửa file trong thư mục video; phần dở do `--continue` (`_rename_plan.json`) hoặc nút Xoá xử lý. | Không mất dữ liệu người vận hành | — |
| C-0027-3 | Thư mục không có `video.mp4` và không có `stage` chỉ được list, xem, xoá; không lệnh nào khác nhận thư mục này. | Tránh chạy pipeline trên thư mục dở | — |

C-0020-4 (20 phút) giữ nguyên và áp cả cho job mồ côi. `supersedes:` không có.

## Kế hoạch công việc

| # | Việc | Vai trò | Output | Vị trí |
|---|------|---------|--------|--------|
| 1 | DR này | BA | DR-0027 | `docs/decision-records/` |
| 2 | Khoá pid, kiểm mồ côi, `POST /job/cancel`, `create_failed` trong list/xem/xoá | Dev | Code | `backend/app/api/studio.py` |
| 3 | Nút "Dừng" trong banner job (hỏi xác nhận "Dừng việc đang chạy? Phần đã làm được giữ lại"), thông báo "Đã dừng", nhãn "Tạo lỗi" + nút Xoá | Dev | Code | `backend/app/web/studio.html` |
| 4 | Tự kiểm D-1…D-18 bằng TestClient | Dev | Script tự kiểm | `scripts/selfcheck_studio_job.py` |
| 5 | Soát diff theo bảng + C-0027-* | Reviewer | Báo cáo | — |
| 6 | Soát `killpg`, tái dùng pid, đua khoá (`_job_lock`) | Tech Lead | Báo cáo | — |
| 7 | D-1…D-18, E-1…E-3 | Tester | Báo cáo | thư mục tạm |
| 8 | Cập nhật SSoT | BA | Tài liệu | bảng dưới |

Marketing: không cần (chỉ 1 nút và 1 nhãn; Tester kiểm chữ hiển thị).

## Rủi ro và giả định

- **R-1** pid bị tái dùng sau khi job chết → khoá tưởng còn sống. Xử lý: kiểm thêm lệnh của pid chứa `demo.py` (D-5).
- **R-2** Hai cửa sổ cùng bấm job khi khoá đang được dọn. Xử lý: đọc/ghi/dọn khoá đều trong `_job_lock`.
- **R-3** Dừng giữa lúc ffmpeg ghi `video.mp4` → file hỏng. Chấp nhận: lần dựng sau ghi đè; video cũ chưa duyệt.
- **A-1** Studio chạy 1 tiến trình uvicorn trên 1 máy (đúng hiện nay, `mo-studio.command`).
- **A-2** `travel_daily.py` (launchd) chạy `demo.py` ngoài Studio, không dùng khoá này. Nó chỉ tạo thư mục mới nên không chồng thư mục; ngoài phạm vi.

## Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Khoá job, `POST /job/cancel`, nhãn `create_failed`, C-0027-* | ☑ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Nút "Dừng", "Đã dừng", nhãn "Tạo lỗi" → bấm Xoá | ☐ (#113, PR #135) |
| `.claude/CLAUDE.md` § Studio | 1 dòng: khoá `job.pid`, Dừng, Tạo lỗi | ☑ |
| `TODO.md` | #58 xong, nợ T-1/T-3 đóng | ☑ |

## Tiêu chí hoàn thành (DoD)

- D-1…D-18 và E-1, E-2 đạt trong `scripts/selfcheck_studio_job.py` (chạy không cần mạng); E-3 Tester đạt trên bản sao.
- Reviewer + Tech Lead không còn lỗi mức Cao.
- 4 tài liệu SSoT cập nhật, tên API/nhãn khớp code.

## Những gì KHÔNG làm

- Hàng đợi job (#117), chạy hằng ngày mọi dòng (#120). Khoá có `version` để #117 mở rộng.
- Khoá cho `_review_proc` (DR-0024) và cho `travel_daily.py`/`poetry.py` chạy ngoài Studio.
- Tự xoá thư mục hỏng hay tự dọn file dở khi Dừng.
- Đổi thời gian chờ 20 phút (C-0020-4).
- Sửa nguyên nhân treo của edge-tts (issue riêng).

## Câu hỏi đã quyết

| # | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Có cho Dừng khi đang **Duyệt** (tải lên Drive) không? Dừng giữa chừng để lại thư mục Drive dở, lần duyệt sau tạo thư mục Drive thứ hai. | Không cho (D-11); việc treo vẫn tự dừng sau 20 phút | **Đã quyết: không cho Dừng khi Duyệt** (D-11) |
| Q-2 | Thời gian chờ giữa SIGTERM và SIGKILL: 10 giây có được không? | 10 giây | **Đã quyết: SIGTERM, chờ tối đa 10 giây rồi SIGKILL** |

## Kết quả

Ngày 2026-12-12, nhánh `fix/issue-58-studio-job-lock-cancel` (chưa merge).

**Đã làm**: D-1…D-18 trong `backend/app/api/studio.py`, `backend/app/web/studio.html`; tự kiểm `scripts/selfcheck_studio_job.py` (TestClient, không mạng).

**Tester**: E-3 trên trình duyệt (bản sao, edge-tts): PASS.

**Vòng sửa sau review** (Reviewer + Tech Lead):

| Góp ý | Cách xử lý | Lệch so với DR |
|-------|-----------|----------------|
| Nhận ra thư mục "đang được tạo" theo tên thời gian ≥ `started_at` (D-14) không bắt được thư mục do `travel_daily.py`, `poetry.py`, CLI đang ghi | `_failed_folders()` chỉ coi là "Tạo lỗi" khi thay đổi mới nhất trong thư mục (kể cả `_work/`) cũ hơn 1200 s (`STUDIO_JOB_TIMEOUT_S`). Không còn điều kiện phải có `anh_sp_*` | **E-2/D-14**: thư mục vừa bị Dừng phải chờ 20 phút mới hiện "Tạo lỗi"; trong lúc đó `DELETE` thư mục còn mới → 404 |
| Cancel đánh dấu `cancelled` cả khi job đã tự kết thúc | Chỉ đánh dấu và ghi `[JOB_CANCELLED]` sau khi `killpg(SIGTERM)` thành công; tiến trình đã mất → trả trạng thái thật, dọn khoá | — |
| Khoá giả có thể khiến Studio gửi tín hiệu cho nhóm tiến trình khác | Khoá chỉ hợp lệ khi `pgid == pid`, `pid > 1`, có `started_at`, `log`, lệnh chứa `demo.py`; sai → xoá khoá | — |

**Nợ chuyển sang #117** (hàng đợi job):

- So giờ bắt đầu tiến trình (`ps -o lstart`) với `started_at` để loại hẳn pid tái dùng (hiện chỉ kiểm lệnh chứa `demo.py`).
- Giữ trạng thái job mồ côi tới khi pid chết thật (hiện `GET /job` sau restart chỉ biết job qua `job.pid`).
- Bộ điều phối chạy định kỳ thay cho kiểm khi có request; khoá dạng danh sách cho hàng đợi.

**Tài liệu**: `video-render.md` § Studio, `.claude/CLAUDE.md`, `TODO.md` đã cập nhật. `docs/operations/huong-dan-van-hanh-hang-ngay.md` làm ở #113 (PR #135).

## Liên quan

- Issue #58, #55 (Xoá video), #117, #120, #106. DR-0014 (C-0014-11, C-0014-13), DR-0020 (C-0020-4), DR-0024 (C-0024-5), DR-0001 (C-0001-3).
- Code: `backend/app/api/studio.py` (`_job_running`, `_no_job_or_409`, `_watch`, `_start_job`, `_start_create_job`, `job_status`, `_folders`, `delete_video`), `demo.py` (`run_one`, `continue_layout`).
- Số DR: quét ref local/remote + mọi worktree ngày 2026-12-12, số lớn nhất DR-0026 → DR-0027.
