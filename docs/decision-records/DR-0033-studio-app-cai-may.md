# DR-0033: Studio thành app cài trên máy (PWA + giao diện kiểu app)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt | 2026-12-24 | BA | Người điều phối theo uỷ quyền của người dùng, 2026-12-24 |

Issue: #157, cấp **M** (thêm Tech Lead vì có tiến trình nền launchd + tự khởi động lại service). Nhánh `feat/issue-157-studio-desktop-app`. Số DR giữ theo `dr-draft`: fetch OK; số lớn nhất đang có là DR-0032 (worktree `issue-156`, chưa lên `main`), DR-0029 ở nhánh `feat/issue-144-own-product-footage`, DR-0030/0031 trên `main`. Không trùng. Quét lại 2026-12-24 (sau review Tech Lead): fetch OK, DR-0033 chỉ có ở worktree `issue-157`, không ref nào khác dùng số này. Không trùng.

**Phụ thuộc**: #144 (DR-0029) cùng sửa `backend/app/web/studio.html` (+216 dòng theo `git diff --stat origin/main...origin/feat/issue-144-own-product-footage`). **Nhóm A (service, không đụng `studio.html`) làm trước được**, ngay bây giờ. **Nhóm giao diện (B) chỉ bắt đầu sau khi #144 merge**, rebase nhánh này lên `main` trước.

**Review Tech Lead DR (2026-12-24)**: không có mục Chặn. Nhận cả 9 góp ý vào quyết định, ràng buộc, bảng D/E và § Rủi ro; mục 10 (thông báo trên Safari Dock app) giữ làm cổng Dev-0. Tech Lead đồng ý Q-2 (2a kèm sửa 1–4, `KeepAlive` true) và Q-3 (không service worker).

## Bối cảnh

**Vấn đề gốc**: người vận hành muốn Studio dùng như một app desktop: có cửa sổ, biểu tượng riêng trong Dock, mở là dùng, không phải nhớ bấm đúp `scripts/mo-studio.command` rồi giữ cửa sổ Terminal. Người dùng đã chọn phương án B (một giao diện web dùng chung Mac + iPhone).

**Người được lợi**: người vận hành (Mac là chính, iPhone qua Tailscale là phụ).

**Đã có sẵn** (đọc code):

| Thứ | Hiện tại | Nguồn |
|-----|----------|-------|
| Manifest | `name`/`short_name` "Studio", `start_url` `/studio`, `scope` `/`, `display` `standalone`, `theme_color`/`background_color` `#f5f6f9`, icon 180 + 512 (không `purpose`) | `backend/app/web/manifest.webmanifest` |
| Route tĩnh | `GET /manifest.webmanifest`, `GET /studio-icon-{180,512}.png` (size khác → 404); `/studio` trả `Cache-Control: no-store` | `creator_main.py` |
| `<head>` | `link rel=manifest`, `apple-touch-icon`, `apple-mobile-web-app-*`, `theme-color` `#f5f6f9`, `viewport-fit=cover` | `studio.html:4-12` |
| Đường từ xa | `HostGate`: Host `ts.net` chỉ vào `REMOTE_PATHS` (`/`, `/studio`, manifest, 2 icon) + tiền tố `/api/studio/`; `/health` → 404 từ xa | `creator_main.py` (DR-0031, C-0031-4, C-0031-8) |
| Bật service | `mo-studio.command`: `/health` sống và `commit` = `git rev-parse HEAD` → mở trình duyệt; khác commit → `kill` uvicorn `creator_main` cũ rồi `exec uvicorn` trong Terminal; đóng Terminal = tắt Studio | `scripts/mo-studio.command` |
| Bản đang chạy | `/health` trả `{"status","commit"}`, `STARTED_COMMIT` đọc một lần lúc bật | `creator_main.py` |
| launchd mẫu | `travel_daily.py --install/--uninstall`: `plistlib`, `WorkingDirectory` = repo, log vào `storage/studio-logs/`, nhãn `com.tiktok-affiliate.travel-daily` | `scripts/travel_daily.py:22-52` |
| Chế độ tối | CSS tối đã có nhưng **chỉ khi** `<html data-theme="dark">`; không chỗ nào đặt thuộc tính này. Commit `1ee8242` (2026-12-03, "brighter default theme") cố ý bỏ tự theo hệ thống | `studio.html:55-79` |
| Theo dõi job | `watchJob()` hỏi `GET /api/studio/job` mỗi 2 s, chỉ khi trang này bắt đầu job hoặc lúc tải trang thấy job đang chạy; xong → `jobFinished(job)` | `studio.html:2860-2891`, `:3716` |
| Banner job | `#banner` chèn đầu `#main`, có nút Dừng (DR-0027) | `paintBanner()` `:3702` |
| Phím tắt | Không có (DR-0030 "Những gì KHÔNG làm": không thêm phím tắt). Chỉ có Enter/Space trên clip xem trước | `studio.html:2556` |
| Service worker | Không có; C-0031-6 cấm | DR-0031 |

**Thiếu**:

1. Chưa ai thử cài Studio thành app trên Mac (Safari "Thêm vào Dock" / Chrome "Cài đặt"). Không biết manifest hiện tại đủ chưa.
2. Mở app khi service chưa chạy → trình duyệt báo không kết nối; không có cách bật service ngoài Terminal.
3. Sau mỗi lần merge + kéo `main`, uvicorn cũ vẫn chạy code cũ nên nút mới báo "Not Found" (ghi nhớ dự án "Restart Studio after merge"). `mo-studio.command` có kiểm commit, nhưng chỉ khi người bấm nó; người mở thẳng tab/app thì không.
4. Giao diện chưa có các thứ người dùng quen ở app: thông báo khi xong việc, tên cửa sổ/badge theo trạng thái, phím tắt, trạng thái job khi đang ở màn khác.

**Ràng buộc ngoài**: không đổi `app.html`, scope TikTok (đang xét duyệt). Shopee tạm dừng, kênh chưa có quyền affiliate: không liên quan.

**Hiểu biết về nền tảng** (BA chưa kiểm trên máy, Dev-0 phải xác nhận; không có nguồn thì ghi "chưa kiểm"):

| Điều | Nguồn / trạng thái |
|------|--------------------|
| Safari macOS 14+ có "Tệp → Thêm vào Dock" cho mọi trang, tạo app có cửa sổ riêng, dữ liệu (`localStorage`) tách khỏi tab Safari | Ghi chú phát hành Safari 17 / macOS Sonoma (Apple). Cách Safari đọc `manifest` + icon: **chưa kiểm** |
| Chrome cài app khi manifest có `name`, `start_url`, `display` standalone, icon **192 và 512**, trang chạy HTTPS hoặc `localhost`/`127.0.0.1`; menu "Cài đặt trang làm ứng dụng" cài được cả khi thiếu tiêu chí | Tài liệu web.dev "install criteria"; manifest hiện **thiếu icon 192**. Chrome còn đòi service worker không: **chưa kiểm** với bản Chrome trên máy |
| Icon `maskable` | Dùng cho Android; macOS/iOS: **chưa kiểm**, không thêm trừ khi Dev-0 thấy cần |
| `Notification` trên Mac (Safari, Chrome) chạy được ở `http://127.0.0.1` (trang "an toàn" theo chuẩn) và cần người bấm cho phép | **Chưa kiểm** |
| iPhone (iOS 16.4+): thông báo web chỉ cho app đã "Thêm vào Màn hình chính" và đi qua service worker + Push | Ghi chú WebKit 16.4. Bị C-0031-6 chặn → **ngoài phạm vi** |
| Badge số trên biểu tượng (`navigator.setAppBadge`) | Chrome app đã cài, Safari web app: **chưa kiểm**; dùng nếu có, không có thì bỏ qua |

**Chi phí**:

| Việc | Chi phí | Nguồn |
|------|---------|-------|
| Manifest, icon, CSS/JS Studio, thông báo hệ thống, badge | $0, 0 lượt Gemini, 0 lượt Groq, không Drive/Sheet/Hedra | Chỉ là tính năng trình duyệt/macOS |
| LaunchAgent (launchd) | $0. Một tiến trình uvicorn chạy thường trực; RAM/CPU khi rảnh: **chưa rõ**, Tester đo `ps -o rss` (E-9) | |
| Tự khởi động lại khi commit đổi | $0: một `git rev-parse HEAD` mỗi 60 s | |
| Phím tắt | $0. Không có phím cho Dựng lại vì Dựng lại có thể đọc lại câu bằng Gemini TTS (tốn lượt 10/ngày khi `tts_provider = gemini`) | `CLAUDE.md` § TTS |

## Quyết định

**Giữ một trang `studio.html`. (1) Cài thành app: hướng dẫn chính là Safari "Tệp → Thêm vào Dock" (có sẵn trên macOS 14+), phụ là Chrome; Dev-0 thử cả hai trên `main` trước khi sửa manifest, chỉ thêm icon 192 (và route + `REMOTE_PATHS`) nếu Chrome cần. (2) Service chạy nền bằng LaunchAgent (`scripts/studio_service.py --install`): bật khi đăng nhập, tự chạy lại khi chết; service tự thoát để launchd bật lại bằng code mới khi `git HEAD` khác `STARTED_COMMIT` **và** không có job, không có review kịch bản đang chạy, không có request HTTP nào trong ~2 phút, điều kiện đúng 2 lượt kiểm liên tiếp, chỉ khi được launchd chạy (`STUDIO_SUPERVISED=1`); lúc tự thoát, khe giữa kiểm và tín hiệu được khoá bằng cờ `_restarting` (job mới → 409). `mo-studio.command` nhận biết LaunchAgent và dùng `launchctl kickstart` thay cho `kill` + `exec`, nhưng không kickstart khi đang có job. Không service worker (C-0031-6 giữ nguyên). (3) Giao diện kiểu app, giới hạn: thông báo hệ thống khi job xong lúc cửa sổ không được xem (chỉ Mac, xin quyền bằng nút), tên cửa sổ + badge theo trạng thái, chấm job trên thanh đầu khi đang ở màn khác, phím tắt an toàn (↑/↓, J/K, `/`, ⌘S, `?`, Esc), chọn giao diện Sáng / Tối / Theo máy (mặc định Sáng). Không đổi route API, `app.html`. $0.**

## Các phương án

### Cài app trên Mac (Q-1)

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| 1a | Safari "Thêm vào Dock" là chính, Chrome là phụ; sửa manifest tối thiểu theo Dev-0 | ⭐ | Có sẵn trên macOS 14+, không cần cài trình duyệt; Chrome vẫn được hướng dẫn cho người đang quen Chrome. Chỉ sửa manifest khi đo thấy thiếu |
| 1b | Chỉ Chrome, thêm đủ tiêu chí cài (icon 192, maskable, screenshots) | | Bắt cài Chrome; thêm file và route không chắc cần |
| 1c | Đóng gói app riêng (Electron/Tauri, artifact desktop) | | Người dùng đã loại (issue #157 "Ngoài phạm vi") |

### Service chưa chạy khi mở app (Q-2, Q-3)

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| 2a | LaunchAgent `RunAtLoad` + `KeepAlive`, service tự thoát khi commit đổi và rảnh → launchd bật lại code mới | ⭐ | Mở app là có Studio, không còn cửa sổ Terminal; giải quyết luôn lỗi "uvicorn cũ sau merge" mà không cần người nhớ bấm; theo mẫu `travel_daily.py` đã chạy |
| 2b | `uvicorn --reload` dưới launchd | | Tải lại ngay khi file đổi, kể cả lúc đang có job: mất bộ theo dõi job trong bộ nhớ (`_watch`), job con mồ côi. Cần thêm gói theo dõi file. Không chờ được "hết job" |
| 2c | Không launchd, chỉ trang báo "Studio chưa chạy, bấm mo-studio.command" | | Trang báo lỗi cần service worker để hiện khi server chết (trái C-0031-6). Không hết lỗi uvicorn cũ |
| 2d | 2a + service worker tối thiểu chỉ để hiện trang "Studio chưa chạy" | | Rủi ro SW giữ bản `studio.html` cũ (đúng lỗi đang muốn tránh), phải gỡ C-0031-6, thêm route `/sw.js` vào `REMOTE_PATHS`. Với 2a, server chỉ tắt khi Mac tắt/khởi động, lúc đó trang lỗi của trình duyệt + một dòng hướng dẫn là đủ |

### Giao diện kiểu app (Q-4, Q-5, Q-6)

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| 3a | Thêm lớp "app" nhỏ trên bố cục DR-0030: thông báo, tên cửa sổ/badge, chấm job, phím tắt an toàn, chọn giao diện | ⭐ | Vừa cấp M; không đụng 3 cột/tab vừa làm (DR-0030); không đổi API |
| 3b | Làm lại toàn bộ: thanh bên điều hướng nhiều mục (Tạo / Duyệt / Đã đăng / Cài đặt), trang cài đặt, phím tắt cho mọi nút | | Đụng bố cục DR-0030 vừa duyệt, phải sửa hướng dẫn vận hành nhiều chỗ, cấp L. Để GĐ 2 nếu người dùng thấy cần sau khi dùng 3a |

## Thay đổi cấu trúc

### Nhóm A: service (không đụng `studio.html`)

| Thứ | Trước | Sau | Lý do |
|-----|-------|-----|-------|
| `scripts/studio_service.py` (mới) | — | `--install` ghi `~/Library/LaunchAgents/com.tiktok-affiliate.studio.plist` (`plistlib`, theo mẫu `travel_daily.py`): `ProgramArguments` = `.venv/bin/uvicorn --app-dir backend app.creator_main:app --host 127.0.0.1 --port <STUDIO_PORT\|8000>`, `WorkingDirectory` = repo gốc, `RunAtLoad` true, `KeepAlive` true, `ProgramArguments` thêm `--no-access-log` (TL-4), `ThrottleInterval` 30 (TL-4), `EnvironmentVariables` **đúng 3 khoá** `{PATH, STUDIO_SUPERVISED=1, LANG=en_US.UTF-8}`, `PATH` lấy từ shell lúc cài (để `git`, `caffeinate`, `claude` tìm thấy); **không** chép `os.environ` (TL-6). Log `storage/studio-logs/studio-service.log`; lúc `--install` hoặc lúc service bật, log > 5 MB → đổi tên thành `.log.1` (ghi đè bản `.1` cũ) (TL-4). `--install` từ chối (exit ≠ 0, in lý do) khi `git rev-parse --git-dir` ≠ `--git-common-dir`, tức đang chạy từ worktree (TL-5). Trước khi nạp: dừng uvicorn `creator_main` đang chạy tay trên cổng (như `mo-studio.command`), rồi **chỉ** `launchctl bootout gui/<uid>/<nhãn>` (bỏ qua lỗi) + `launchctl bootstrap gui/<uid> <plist>`; không dùng `load`/`unload` (TL-7). `--uninstall` = `bootout` + xoá plist. `--status` in 1 dòng: đã cài?, pid, last exit code (đọc từ `launchctl print`), commit đang chạy, `HEAD`, `git`/`claude` có tìm thấy không (TL-4). `--dry-run` in plist, không ghi | Mở app là có Studio |
| `creator_main.py` | Không tự khởi động lại | Khi `os.environ.get("STUDIO_SUPERVISED") == "1"` (đọc thẳng `os.environ`, không qua settings/`.env`, TL-6): luồng nền mỗi 60 s xét `should_restart`: `_git_commit()` khác rỗng và khác `STARTED_COMMIT`, **và** `_read_lock()` rỗng (không job, DR-0027), **và** không có `_review_proc` đang sống (đọc trong `_review_lock`, DR-0024, TL-2), **và** không có request HTTP nào trong ~2 phút (`last_any` ghi ở `HostGate` cạnh `last_remote`, TL-9). Phải đúng **2 lượt liên tiếp** (~2 phút, che cả lúc `git pull` dở) mới thoát (TL-2). Khi thoát: trong `with _job_lock:` kiểm lại `_live_job()`, đặt `_restarting = True`, nhả khoá, in `[STUDIO_RESTART] <cũ> -> <mới>`, gửi `SIGTERM` cho chính mình (uvicorn tắt êm, launchd bật lại). `_no_job_or_409` thấy `_restarting` → 409 "Studio đang cập nhật, thử lại sau vài giây" (TL-1, khoá khe Popen → `_write_lock` ở `studio.py:540-557`, ~10 dòng). Không có biến → không chạy luồng (chạy tay như cũ) | Hết lỗi "uvicorn cũ sau merge" mà không cắt job hay review |
| `backend/app/api/studio.py` | `_no_job_or_409` chỉ xét khoá job | Thêm kiểm cờ `_restarting` → 409 (thông báo trên). Không đổi route, method, thân request, mã lỗi sẵn có (409 đã là mã "đang bận") | TL-1 |
| `mo-studio.command` | `kill` uvicorn cũ + `exec uvicorn` trong Terminal | Nếu `launchctl print gui/$(id -u)/com.tiktok-affiliate.studio` thành công: `/health` sống + đúng commit → `open`; `/health` sống nhưng khác commit → **trước** gọi `GET /api/studio/job`: đang chạy → chỉ `open` + in "Studio sẽ tự cập nhật khi xong việc", không kickstart (TL-3); không job hoặc `/health` chết → `launchctl kickstart -k gui/$(id -u)/com.tiktok-affiliate.studio`, chờ `/health` ≤ 30 s (quá 30 s → in đuôi `studio-service.log`, TL-4), `open`, thoát (không giữ Terminal). Chưa cài LaunchAgent → hành vi cũ giữ nguyên | Không tranh cổng với launchd, không giết service giữa job |
| Manifest + icon (chỉ khi Dev-0 thấy Chrome cần) | Icon 180, 512 | + `studio-icon-192.png`; route `studio_icon` nhận 192; `REMOTE_PATHS` thêm `/studio-icon-192.png` | Tiêu chí cài của Chrome |
| `.env.example` | — | Ghi chú `STUDIO_SUPERVISED` (chỉ launchd đặt, **không** ghi vào `.env`), `STUDIO_PORT` (đã dùng trong `mo-studio.command`) | |

### Nhóm B: giao diện (`studio.html`, sau khi #144 merge)

| Thứ | Trước | Sau |
|-----|-------|-----|
| Chọn giao diện | Luôn sáng | Một nút nhỏ trên thanh đầu, vòng 3 giá trị **Sáng** (mặc định) / **Tối** / **Theo máy**; lưu `localStorage studio.theme`; "Theo máy" đọc `matchMedia('(prefers-color-scheme: dark)')` và nghe thay đổi; chỉ đặt/bỏ `data-theme="dark"` trên `<html>` (dùng CSS tối có sẵn); `meta theme-color` đổi theo. Đặt trước lần vẽ đầu (script nhỏ trong `<head>`) để không nháy |
| Tên cửa sổ | `Studio duyệt video` cố định | `Studio`; có job: `● <việc ngắn> · Studio` (vd "● Đang dựng · Studio"); không job mà có video Chờ duyệt: `(N) Studio`. N đếm từ danh sách đã tải (`label` chờ duyệt), không gọi API mới |
| Badge biểu tượng | Không | Nếu có `navigator.setAppBadge`: `setAppBadge(N)` khi N > 0, `clearAppBadge()` khi 0. Không có hàm → bỏ qua, không lỗi |
| Chấm job trên thanh đầu | Banner chỉ ở đầu `#main` | Thêm một "viên" nhỏ trên `<header>` khi `watchJob` thấy `running`: chữ ngắn + spinner, bấm → mở video của job (`#<folder>`, dùng điều hướng có sẵn). Banner + nút Dừng giữ nguyên chỗ cũ |
| Thông báo khi xong | Không | Nút "Bật thông báo khi xong việc" (chỉ hiện khi có `Notification`, quyền `default`, và mở trên Mac: `location.hostname` là `127.0.0.1`/`localhost`). Bấm → `Notification.requestPermission()`. Trong `watchJob`, ngay trước `jobFinished(job)`: nếu quyền `granted` **và** (`document.hidden` hoặc `!document.hasFocus()`) → `new Notification("Studio", {body})`, body = "Xong: <tên video>" / "Lỗi: <tên video>, mở Studio để xem" / "Đã dừng: <tên>"; bấm thông báo → `window.focus()` + mở video đó. Quyền `denied` → ẩn nút, không hỏi lại |
| Phím tắt | Không | Một listener `keydown` trên `document`. Bỏ qua khi phím có Alt/Ctrl (trừ ⌘S) hoặc khi `event.target` là `input`, `textarea`, `select`, `[contenteditable]`, hoặc đang mở `<dialog>`/hộp xác nhận. ↑/↓ và J/K: chọn video trước/sau trong danh sách đang lọc (như bấm thẻ, vẫn qua hộp `ask()` khi `dirty` sẵn có). `/`: đưa con trỏ vào ô tìm. ⌘S (cả trong ô nhập): `preventDefault`, nếu `dirty` và nút Lưu đang bật thì gọi đúng handler `#b-save`. `?`: hộp nhỏ liệt kê phím tắt. Esc: đóng hộp phím tắt |
| CSS | — | Theo SL-028/029: không `box-shadow`, không `font-size` px (dùng `--fs-*`), không `gap: 0;` |

**Không có phím tắt** cho: Duyệt & lưu (gửi Drive rồi xoá thư mục ở máy, không lùi được), Dựng lại (có thể tốn lượt Gemini), Xoá video, Dừng job, Tạo người dẫn nói (tốn tiền Hedra).

Luồng sau khi merge: người điều phối kéo `main` ở máy → ≤ 60 s sau, nếu không có job, service in `[STUDIO_RESTART]` và tắt → launchd bật lại (vài giây) → trang đang mở: lần hỏi `/api/studio/job` kế tiếp lỗi rồi sống lại. Trang **không** tự tải lại (có thể đang gõ dở); trên Mac, trang so `commit` của `/health` lúc tải với lúc hỏi lại (khi `watchJob`/`loadList` chạy lại, không thêm vòng hỏi mới) và hiện dòng "Studio vừa cập nhật. Bấm Tải lại để dùng bản mới" có nút gọi `location.reload()` (vẫn qua `beforeunload` khi `dirty`). Từ iPhone `/health` là 404 (C-0031-4) → không hiện dòng này, không đổi `REMOTE_PATHS` cho nó.

## Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | Chốt Q-1..Q-6 theo đề xuất | Người điều phối (được uỷ quyền) | DR | DR ✅ | DR |
| Dev-0 | Trên `main` hiện tại, chưa sửa gì: Safari → Tệp → Thêm vào Dock với `http://127.0.0.1:8000/studio`; Chrome → menu cài app. Ghi **nguyên văn** vào "Kết quả": tên menu thật, tên/biểu tượng app hiện ra, có thanh địa chỉ không, Chrome có báo thiếu tiêu chí không (DevTools → Application → Manifest, mục "Installability"), `Notification.permission` và `requestPermission()` chạy được ở `127.0.0.1` không, `navigator.setAppBadge` có không, link `target=_blank` mở ở đâu | Dev (người dùng bấm nếu cần) | Bảng "Hiểu biết về nền tảng" | Ghi chép | DR "Kết quả" |
| A1 | `scripts/studio_service.py` + luồng tự khởi động lại trong `creator_main.py` + cờ `_restarting` trong `studio.py` + `mo-studio.command` + self-check `scripts/selfcheck_studio_service.py` (đồng hồ/commit/khoá job/review giả; `--dry-run` plist) | Dev | Nhóm A, D-1..D-10 (gồm D-2b, D-5b, D-5c, D-6b, D-6c, D-8b) | Code | `scripts/`, `creator_main.py`, `studio.py` |
| A2 | Icon 192 + route + `REMOTE_PATHS` (chỉ khi Dev-0 thấy Chrome cần) | Dev | Dev-0 | File | `backend/app/web/`, `creator_main.py` |
| B1 | Giao diện Nhóm B | Dev | Nhóm B, D-11..D-24. **Chỉ sau khi #144 merge** + rebase | HTML/CSS/JS | `studio.html` |
| 2 | Review launchd, tự thoát, PATH, `kickstart`, `HostGate` nếu A2 | Tech Lead | DR + diff A | Báo cáo | |
| 3 | Soát diff theo C-0033-*, C-0030-1..6, C-0031-1/4/6/8 | Reviewer | diff | Báo cáo | |
| 4 | D-1..D-24 (selfcheck + Chrome headless), E-1..E-13 trên Mac thật | Tester | DR | Báo cáo nguyên văn | thư mục tạm |
| 5 | Review dễ dùng (chế độ 2): thanh đầu, nút thông báo, hộp phím tắt, giao diện tối; hướng dẫn cài app | MKTG | Studio sau Dev, hướng dẫn | Góp ý | |
| 6 | Cập nhật SSoT, mục Kết quả | BA | Báo cáo 2–5 | Docs | Bảng SSoT |

**Thứ tự**: Nhóm A (service, không đụng `studio.html`) làm trước được, ngay sau khi DR được duyệt. Nhóm giao diện B chỉ bắt đầu sau khi #144 merge + rebase. A và B sửa file khác nhau. A1 và A2 cùng sửa `creator_main.py` → một Dev làm tuần tự.

## Rủi ro và giả định

- **A-1** Safari "Thêm vào Dock" và Chrome cài được app từ `http://127.0.0.1:8000` không cần service worker. Dev-0 kiểm; Chrome đòi SW → chỉ hướng dẫn Safari, **không** thêm SW (C-0033-2), báo người điều phối.
- **A-2** `Notification` dùng được ở `127.0.0.1` trên Safari/Chrome macOS. Tech Lead: Chrome được (secure context), Safari Dock app chưa chắc. Dev-0 kiểm, là cổng trước B1; không được → bỏ thông báo, giữ tên cửa sổ/badge.
- **R-1** LaunchAgent chạy với `PATH` tối thiểu: `git` (kiểm commit), `caffeinate` (DR-0031), `claude` (review kịch bản DR-0024) không tìm thấy. Xử lý: plist ghi `PATH` lấy từ shell lúc cài; `--status` in thêm `git`/`claude` có tìm thấy không; E-6 kiểm review chạy được dưới launchd.
- **R-2** Tự thoát đúng lúc người vừa bấm Dựng lại: luồng tự thoát đọc `_read_lock()` (khoá `_lockfile_lock`) nên lọt vào khe giữa `Popen` và `_write_lock` (`studio.py:540-557`, Tech Lead mục 1). Xử lý: quyết định thoát lấy `_job_lock`, kiểm `_live_job()`, đặt `_restarting = True` rồi mới nhả khoá và `SIGTERM`; route bắt đầu job thấy cờ → 409 "Studio đang cập nhật, thử lại sau vài giây". Tester thử D-5.
- **R-2b** Tự thoát lúc review kịch bản (DR-0024) đang chạy ngoài slot job (`studio.py:472-502`) → review mồ côi, "Review lại" chạy chồng; khe trong `_watch`: `_drop_lock` chạy trước `_review_after` (Tech Lead mục 2). Xử lý: điều kiện thoát thêm "không `_review_proc` đang sống" và phải đúng 2 lượt liên tiếp (~2 phút). Tester thử D-5b, D-5c.
- **R-2c** `mo-studio.command` `kickstart -k` khi thấy khác commit mà không xét job → giết service giữa job (Tech Lead mục 3). Xử lý: hỏi `GET /api/studio/job` trước, đang chạy thì chỉ `open`. Tester thử D-8b.
- **R-2d** Log launchd tăng mãi (access log mỗi 2 s do `watchJob`; traceback ~10 s/lần khi code lỗi import) (Tech Lead mục 4). Xử lý: `--no-access-log`, đổi log > 5 MB thành `.1`, `ThrottleInterval` 30. Tester thử D-6, E-11.
- **R-9** Service thường trực → khi đã bật `tailscale serve` (DR-0031), Studio **luôn mở được từ iPhone** mỗi khi Mac thức, không còn phụ thuộc có cửa sổ Terminal mở (Tech Lead mục 8). Cổng bảo vệ vẫn là `HostGate` + `STUDIO_REMOTE_USERS` (C-0031-*), không đổi. Hướng dẫn vận hành ghi 1 dòng: "Không muốn mở từ iPhone thì tắt `tailscale serve` (mục 3b)".
- **R-3** `HEAD` đổi khi đang ở nhánh khác hoặc commit trên repo gốc dở dang: repo gốc luôn ở `main` (hook chặn `checkout`); worktree không ảnh hưởng vì service chạy từ repo gốc.
- **R-4** Code mới lỗi khi bật (vd lỗi cú pháp sau merge) → launchd bật lại liên tục. Xử lý: `ThrottleInterval` 30 trong plist; `--status` in last exit code và báo "không chạy được, xem `storage/studio-logs/studio-service.log`"; hướng dẫn: `--uninstall` rồi dùng `mo-studio.command` như cũ.
- **R-5** Hai bản service: người đã cài LaunchAgent vẫn chạy `uvicorn` tay → "address already in use". Xử lý: `mo-studio.command` mới không bao giờ `exec uvicorn` khi đã có LaunchAgent; hướng dẫn chỉ dùng một cách.
- **R-6** Phím ↑/↓ cướp phím của video đang phát hoặc cuộn trang. Xử lý: bỏ qua khi focus nằm trong `<video>`/ô nhập; chỉ đổi video khi focus ở `body` hoặc danh sách (D-17).
- **R-7** Đổi mặc định giao diện làm trái quyết định 2026-12-03 (nền sáng). Xử lý: mặc định vẫn Sáng (C-0033-6).
- **R-8** Xung đột `studio.html` với #144: B1 chỉ làm sau merge + rebase.

## Ràng buộc mới

- **C-0033-1** Không đổi route, method, thân request, header `X-Studio`, mã lỗi của `/api/studio/*` và `/api/creator/*`; không đổi `app.html`, `backend/app/api/creator.py`. Ngoại lệ: (a) route icon nhận thêm cỡ 192 + một mục trong `REMOTE_PATHS` (chỉ khi Dev-0 cần); (b) `backend/app/api/studio.py` chỉ thêm cờ `_restarting` + nhánh 409 trong `_no_job_or_409` (409 đã là mã "đang bận" sẵn có) và hàm chỉ đọc cho luồng tự thoát (job/review đang sống). C-0030-1 giữ nguyên. Kiểm: `git diff origin/main -- app.html backend/app/api/creator.py` rỗng; `git diff origin/main -- backend/app/api/studio.py` không có `@router.` mới/đổi; so danh sách `api(`/`fetch(` trong `studio.html`.
- **C-0033-2** Không service worker, không cache offline, không Web Push (giữ C-0031-6). Gỡ: DR mới.
- **C-0033-3** LaunchAgent chỉ chạy lệnh uvicorn với `--host 127.0.0.1` (C-0031-1). Service chỉ tự thoát khi **đồng thời**, 2 lượt kiểm liên tiếp: `STUDIO_SUPERVISED=1`, `git rev-parse HEAD` thành công và khác `STARTED_COMMIT`, không có job (`_read_lock()` rỗng), không `_review_proc` đang sống, không request HTTP nào trong ~2 phút. Quyết định thoát giữ `_job_lock` và đặt `_restarting` trước khi nhả khoá; từ đó mọi route bắt đầu job trả 409. `STUDIO_SUPERVISED` chỉ đặt trong plist, đọc bằng `os.environ`, không qua settings/`.env`. Gỡ: DR mới.
- **C-0033-7** Plist chỉ có `EnvironmentVariables` = `{PATH, STUDIO_SUPERVISED, LANG}`, không chép `os.environ` (secret nằm ở `.env`, không ở plist). Uvicorn chạy `--no-access-log`; `ThrottleInterval` 30. Chỉ dùng `bootout`/`bootstrap`, không `load`/`unload`. `--install` từ chối khi chạy từ worktree. Gỡ: DR mới.
- **C-0033-8** `mo-studio.command` không bao giờ `kickstart`/`kill` service khi `GET /api/studio/job` báo đang chạy.
- **C-0033-4** Phím tắt không chạy khi đang gõ (`input`, `textarea`, `select`, `[contenteditable]`) hay khi có hộp thoại mở, trừ ⌘S. Không có phím tắt cho Duyệt & lưu, Dựng lại, Xoá, Dừng job, Tạo người dẫn nói, Gửi TikTok. Mọi phím tắt gọi đúng handler/điều hướng đã có (C-0030-2).
- **C-0033-5** Chỉ xin quyền thông báo khi người bấm nút; `denied` thì không hỏi lại. Nội dung thông báo chỉ có tên video + kết quả; không gửi thông báo khi cửa sổ đang được xem.
- **C-0033-6** Giao diện mặc định Sáng; Tối / Theo máy chỉ khi người chọn.

supersedes: không. Bổ sung DR-0031 Q-3 ("launchd: DR riêng sau").

## Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung cần cập nhật | Xong |
|----------|------------------------|------|
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Mục 3 "bật máy chủ": cài service một lần (`scripts/studio_service.py --install`), mở bằng biểu tượng Dock; mục mới "3c. Cài Studio thành app trên Mac" (Safari: Tệp → Thêm vào Dock; Chrome: cách theo Dev-0), bật thông báo, chọn giao diện, bảng phím tắt; "App báo không kết nối được: bấm đúp `mo-studio.command`"; ý nghĩa thông báo "Studio đang cập nhật, thử lại sau vài giây"; cài service chạy từ thư mục repo gốc; mục 3b thêm 1 dòng: đã cài service và bật `tailscale serve` thì Studio luôn mở được từ iPhone lúc Mac thức, không muốn thì tắt `tailscale serve` (R-9); gỡ service | ☐ |
| `.claude/CLAUDE.md` | Lệnh thường dùng (`studio_service.py --install/--uninstall/--status`); § Studio một gạch DR-0033 (LaunchAgent, tự khởi động lại, C-0033-2/3/4) | ☐ |
| `.env.example` | Ghi chú `STUDIO_PORT`, `STUDIO_SUPERVISED` (không đặt trong `.env`) | ☐ |
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Cài app, service launchd, tự khởi động lại, thông báo, phím tắt | ☐ |
| `TODO.md` | Mục #157; ghi nhớ "Restart Studio after merge" được thay bằng tự khởi động lại khi đã cài service | ☐ |

## File thay đổi

| File | Loại |
|------|------|
| `scripts/studio_service.py`, `scripts/selfcheck_studio_service.py` | Mới |
| `backend/app/creator_main.py` | Sửa (luồng tự khởi động lại, `last_any` ở `HostGate`; route icon + `REMOTE_PATHS` nếu A2) |
| `backend/app/api/studio.py` | Sửa nhỏ (cờ `_restarting` + 409 trong `_no_job_or_409`, ~10 dòng; không route mới, C-0033-1 b) |
| `scripts/mo-studio.command` | Sửa (nhánh LaunchAgent) |
| `backend/app/web/studio.html` | Sửa (Nhóm B, sau #144) |
| `backend/app/web/manifest.webmanifest`, `studio-icon-192.png` | Sửa / mới, chỉ khi Dev-0 cần |
| `.env.example` | Sửa (ghi chú) |
| `app.html`, `backend/app/api/creator.py` | **Không đổi** |

## Tiêu chí hoàn thành (DoD)

### Bảng quyết định cho code

Mặc định: Nhóm A kiểm bằng `scripts/selfcheck_studio_service.py` (hàm quyết định tách riêng `should_restart(head, started, lock, supervised)`, `git`/khoá/tín hiệu giả, không nạp launchd thật). Nhóm B kiểm bằng Chrome headless (`--headless=new`) trên Studio chạy với `VIDEO_ROOT` tạm chứa bản sao video; `Notification`, `setAppBadge`, `matchMedia` thay bằng hàm giả ghi lượt gọi. Không Gemini/Groq/Drive/Sheet/TikTok.

| # | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|---------|------------------|-----------|
| D-1 | Bình thường | `supervised=1`, `HEAD=b`, `STARTED=a`, không khoá, không review, request cuối > 2 phút, **2 lượt liên tiếp** | `should_restart` = true cả 2 lượt; vòng nền in `[STUDIO_RESTART] a -> b` và gửi `SIGTERM` cho pid mình đúng 1 lần, sau lượt thứ 2 (lượt 1 không gửi) | selfcheck (đồng hồ, tín hiệu giả) |
| D-2 | Biên | Như D-1 nhưng có `job.pid` sống | false; không tín hiệu; khi khoá hết thì cần thêm 2 lượt liên tiếp mới gửi | selfcheck |
| D-2b | Biên | Như D-1 nhưng có request HTTP (bất kỳ, kể cả `/api/studio/job`) cách < 2 phút | false; không tín hiệu | selfcheck (`last_any` giả) |
| D-3 | Biên | `HEAD == STARTED`; và `git` lỗi (trả rỗng); và lượt 1 true, lượt 2 false (vd `HEAD` đổi lại giữa `git pull`) | false / không tín hiệu; bộ đếm lượt liên tiếp về 0 | selfcheck |
| D-4 | Hồi quy | Không có `STUDIO_SUPERVISED` trong `os.environ` (chạy tay / `mo-studio.command` cũ), kể cả khi `.env` có dòng `STUDIO_SUPERVISED=1` | Không có luồng tự khởi động lại (`threading.enumerate()` không có tên luồng đó); hành vi giống hệt trước DR | selfcheck (`.env` tạm) |
| D-5 | Lỗi | Một route bắt đầu job (vd render) chạy đồng thời với quyết định thoát: luồng thoát lấy `_job_lock`, `_live_job()` rỗng, đặt `_restarting = True`, nhả khoá; ngay sau đó route gọi `_no_job_or_409` | Route trả **409** "Studio đang cập nhật, thử lại sau vài giây", không `Popen`, không ghi `job.pid`; `SIGTERM` gửi đúng 1 lần. Ngược lại, route lấy `_job_lock` trước → luồng thoát thấy `_live_job()` có job → không đặt cờ, không tín hiệu | selfcheck (`TestClient`, tín hiệu giả, ép thứ tự bằng `threading.Event`) |
| D-5b | Lỗi | Không job nhưng `_review_proc` đang sống (`poll() is None`) | false; không tín hiệu; review xong → cần thêm 2 lượt liên tiếp | selfcheck (Popen giả `sleep`) |
| D-5c | Biên | Khe trong `_watch`: job create vừa xong, `_drop_lock` đã chạy, `_review_after` chưa kịp `Popen` review | Không thoát trong khe: lượt kiểm rơi đúng khe chỉ là lượt 1, lượt 2 (~60 s sau) đã thấy `_review_proc` sống → false | selfcheck (ép lượt kiểm vào giữa 2 bước) |
| D-6 | Bình thường | `studio_service.py --dry-run` | In plist có `RunAtLoad` true, `KeepAlive` true, `ThrottleInterval` 30, `WorkingDirectory` = repo, `EnvironmentVariables` có **đúng** 3 khoá `PATH` (khác rỗng), `STUDIO_SUPERVISED` = `1`, `LANG` = `en_US.UTF-8` (không khoá nào khác, kể cả khi shell đang có `GROQ_API_KEY`), `ProgramArguments` chứa `--host` `127.0.0.1` và `--no-access-log`; không ghi file vào `~/Library/LaunchAgents` | selfcheck đọc stdout bằng `plistlib.loads` (chạy với env có `GROQ_API_KEY=x`); `ls` trước/sau |
| D-6b | Lỗi | `--install` chạy từ worktree (`git rev-parse --git-dir` ≠ `--git-common-dir`); và log `studio-service.log` 6 MB lúc cài | Worktree: exit ≠ 0, in lý do, không ghi plist, không gọi `launchctl`. Log 6 MB: thành `studio-service.log.1`, log mới rỗng | selfcheck (`launchctl` giả trong `PATH` tạm, repo tạm có worktree) |
| D-6c | Hồi quy | Mã `studio_service.py` | Không có `launchctl load`/`unload`; chỉ `bootout` (bỏ qua lỗi) + `bootstrap gui/<uid>`; `--status` có last exit code | `grep` + nhật ký `launchctl` giả |
| D-7 | Hồi quy | `grep -rn -- "--host" scripts/ backend/ \| grep -v 127.0.0.1` | Chỉ `backend/Dockerfile` có từ trước (C-0031-1) | grep |
| D-8 | Bình thường | `mo-studio.command` khi LaunchAgent đã nạp, `/health` cũ commit, `GET /api/studio/job` báo không job | Gọi `launchctl kickstart -k …studio`, không `exec uvicorn`, không `kill`; `/health` giả chết > 30 s → in đuôi `studio-service.log` | Thay `launchctl`/`curl`/`open` bằng script giả trong `PATH` tạm, đọc nhật ký gọi |
| D-8b | Lỗi | Như D-8 nhưng `GET /api/studio/job` báo `running` | **Không** gọi `kickstart`, không `kill`; chỉ `open` + in "Studio sẽ tự cập nhật khi xong việc" (C-0033-8) | Như D-8 |
| D-9 | Hồi quy | `mo-studio.command` khi chưa có LaunchAgent (`launchctl print` lỗi) | Đúng nhánh cũ (kill bản cũ nếu cần, `exec uvicorn`) | Như D-8 |
| D-10 | Hồi quy | Chạy lại `selfcheck_remote_host.py`, `selfcheck_studio_job.py`, `selfcheck_delete.py`, `selfcheck_concepts.py`, `selfcheck_studio_clip.py`, `selfcheck_studio_travel_create.py`, `selfcheck_studio_presenter.py`, `selfcheck_studio_labels.py` (+ selfcheck của #144 nếu đã merge) | Tất cả exit 0 | Lệnh |
| D-11 | Bình thường | `localStorage` trống, máy ở chế độ tối | Trang sáng (`<html>` không có `data-theme`) | headless + `matchMedia` giả |
| D-12 | Bình thường | Chọn "Theo máy", rồi `matchMedia` giả đổi sáng → tối | `data-theme="dark"` xuất hiện không cần tải lại; tải lại vẫn "Theo máy" | headless |
| D-13 | Bình thường | Danh sách có 3 video Chờ duyệt, không job | `document.title` = `(3) Studio`; `setAppBadge(3)` được gọi; không có hàm → không lỗi console | headless |
| D-14 | Bình thường | `GET /api/studio/job` giả `running` action `render` | Tiêu đề bắt đầu bằng `● `; viên job trên `<header>` hiện; bấm viên → hash = `#<folder của job>` | headless (route giả bằng bản sao) |
| D-15 | Bình thường | Quyền `granted`, `document.hidden` = true, job chuyển `running` → `done` | `Notification` giả được gọi đúng 1 lần, body bắt đầu "Xong:" + tên video; job `error` → "Lỗi:" | headless |
| D-16 | Biên | Như D-15 nhưng cửa sổ đang được xem (`hidden` false, `hasFocus` true); và quyền `denied` | 0 lượt gọi `Notification`; `denied` → nút "Bật thông báo" không có trong DOM | headless |
| D-17 | Bình thường | Focus ở `body`, bấm ↓ hai lần rồi ↑ | Video đang mở là video thứ 2 trong danh sách đang lọc (như bấm thẻ) | headless |
| D-18 | Lỗi | Focus trong `textarea` lời cảnh, bấm ↓, J, `/`, `?` | Ô nhập nhận ký tự như thường; không đổi video, không mở hộp phím tắt | headless so `value` + hash |
| D-19 | Biên | `dirty` = true, bấm ↓ | Hiện đúng hộp `ask()` "Bỏ thay đổi chưa lưu?" sẵn có (`studio.html:1401-1405`); bấm "Ở lại" → vẫn ở video cũ, chữ đang gõ còn; khi hộp đang mở, ↓ không làm gì | headless |
| D-20 | Bình thường | `dirty` = true, focus trong `textarea`, bấm ⌘S | `preventDefault`; handler `#b-save` chạy đúng 1 lần (đếm `PUT`); không mở hộp "Lưu trang" của trình duyệt | headless đếm request |
| D-21 | Hồi quy | Tìm trong mã: phím tắt gọi `approve`/`startRender`/xoá/`cancel-job`/`presenter/lipsync` | Không có (C-0033-4) | `grep` listener `keydown` |
| D-22 | Hồi quy | So danh sách `api(`/`fetch(` trong `studio.html` trước/sau; `git diff origin/main -- app.html backend/app/api/` | Chỉ thêm `fetch("/health")` (chỉ khi host local); diff API rỗng (C-0033-1) | grep + git |
| D-23 | Hồi quy | `studio.html` sau sửa | Không `box-shadow`, không `font-size: …px`, không `gap: 0;` (SL-028/029); hook không báo | grep + hook |
| D-24 | Bình thường | Mở bằng Host từ xa (selfcheck `TestClient` Host `R`, hoặc grep điều kiện) | Không có nút "Bật thông báo", không `fetch("/health")` (vì 404 từ xa) | grep điều kiện `location.hostname` + headless nếu được |

### Bảng E2E (Mac thật; không có thì ghi "chưa kiểm", không ghi PASS)

| # | Thao tác | Kết quả mong đợi |
|---|----------|------------------|
| E-1 | `scripts/studio_service.py --install`, đăng xuất / đăng nhập lại macOS | `curl -s 127.0.0.1:8000/health` trả `ok` mà không mở Terminal; `--status` báo đã cài, có pid |
| E-2 | Safari → `http://127.0.0.1:8000/studio` → Tệp → Thêm vào Dock → mở từ Dock | Cửa sổ riêng tên "Studio", biểu tượng Studio (không ảnh chụp trang), không thanh địa chỉ |
| E-3 | Như E-2 bằng Chrome | Như E-2, hoặc ghi lại Chrome báo thiếu gì |
| E-4 | Trong app: bật thông báo, dựng lại bản sao video, chuyển sang app khác | Thông báo macOS "Xong: <tên>"; bấm → app hiện lên, đúng video |
| E-5 | Kéo `main` có commit mới (hoặc tạo commit thử trên nhánh tạm rồi bỏ) khi không có job; đợi ≤ 90 s | Log `[STUDIO_RESTART]`; `/health` trả commit mới; app hiện dòng "Studio vừa cập nhật"; bấm Tải lại → nút mới có mặt |
| E-6 | Như E-5 nhưng đang dựng video | Không khởi động lại tới khi job xong; job hoàn tất bình thường; review kịch bản (nếu bật `SCRIPT_REVIEW_AGENT`) vẫn chạy dưới launchd |
| E-7 | `kill -9` pid uvicorn | ≤ 15 s sau `/health` sống lại (launchd) |
| E-8 | Bấm đúp `mo-studio.command` khi service launchd đang chạy | Mở trình duyệt/app, không lỗi "address already in use", Terminal tự đóng được |
| E-9 | Service chạy rảnh 10 phút | Ghi `ps -o rss,%cpu -p <pid>` (chỉ ghi số đo, không có ngưỡng) |
| E-10 | `--uninstall`, đăng nhập lại | Không còn uvicorn tự chạy; `mo-studio.command` chạy như trước DR |
| E-11 | Service chạy 10 phút với trang Studio mở (hỏi `/job` mỗi 2 s) | `studio-service.log` không có dòng access log (`GET /api/studio/job`); kích thước tăng ≈ 0 (ghi số byte trước/sau) |
| E-12 | Bật `SCRIPT_REVIEW_AGENT`, tạo video mới (create → review chạy nền), trong lúc review đang chạy kéo `main` có commit mới | Không `[STUDIO_RESTART]` khi review còn sống; review ghi xong `_script_review.json`; sau đó ≥ 2 lượt (~2 phút, không request) mới khởi động lại |
| E-13 | Có `tailscale serve` bật (DR-0031), đóng hết Terminal, Mac thức | Mở được Studio từ iPhone (ghi nhận hành vi mới theo R-9); tắt `tailscale serve` → iPhone không vào được |

### Tài liệu

Bảng SSoT tick đủ; tên menu Safari/Chrome trong hướng dẫn lấy từ ghi chép Dev-0, không tự đặt.

### Cổng chất lượng

Dev-0 ghi nguyên văn; D-1..D-24 pass (kể cả D-2b, D-5b, D-5c, D-6b, D-6c, D-8b); E-1..E-13 có kết quả thật hoặc "chưa kiểm"; Tech Lead không còn Bug với nhóm A; Reviewer không còn lỗi chặn; MKTG không còn góp ý mức chặn về dễ dùng.

## Những gì KHÔNG làm

- Không Electron/Tauri, không artifact desktop, không app native.
- Không service worker, không offline, không Web Push, không thông báo trên iPhone (C-0033-2).
- Không đổi bố cục 3 cột/tab (DR-0030), không thanh bên điều hướng nhiều mục, không trang cài đặt (GĐ 2 nếu cần).
- Không phím tắt cho thao tác không lùi được hoặc tốn quota/tiền.
- Không thông báo cho job được bấm từ thiết bị khác khi trang Mac không theo dõi job đó (GĐ 2: hỏi `/job` nhẹ khi rảnh).
- Không đổi route API, `app.html`, scope TikTok.
- Không tự cài LaunchAgent hộ người dùng; người dùng chạy `--install` (một lệnh, có trong hướng dẫn).

## Câu hỏi mở cho người dùng

Người dùng đã uỷ quyền người điều phối chốt theo đề xuất. Tech Lead đồng ý Q-2 (kèm sửa mục 1–4) và Q-3.

| # | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Cài app bằng trình duyệt nào? | Safari "Thêm vào Dock" là chính (có sẵn), Chrome là phụ; chỉ sửa manifest (icon 192) nếu Dev-0 thấy Chrome cần. Không thêm icon maskable | Chốt theo đề xuất (người điều phối, được người dùng uỷ quyền 2026-12-24) |
| Q-2 | Cho Studio chạy nền thường trực (LaunchAgent) và tự khởi động lại bằng code mới sau khi kéo `main`, chờ hết job? | Có (phương án 2a). Gỡ được bằng `--uninstall`; `mo-studio.command` vẫn dùng được | Chốt theo đề xuất (người điều phối, được người dùng uỷ quyền 2026-12-24) |
| Q-3 | Thêm service worker chỉ để hiện trang "Studio chưa chạy"? | Không: rủi ro giữ bản cũ, trái C-0031-6; với 2a server hầu như luôn chạy. Hướng dẫn ghi "báo không kết nối → bấm đúp `mo-studio.command`" | Chốt theo đề xuất (người điều phối, được người dùng uỷ quyền 2026-12-24) |
| Q-4 | Giao diện tối? (2026-12-03 đã chọn nền sáng) | Thêm nút Sáng / Tối / Theo máy, mặc định Sáng | Chốt theo đề xuất (người điều phối, được người dùng uỷ quyền 2026-12-24) |
| Q-5 | Phím tắt nào? | ↑/↓, J/K, `/`, ⌘S, `?`, Esc. Không có phím cho Duyệt (không lùi được) và Dựng lại (có thể tốn lượt Gemini) | Chốt theo đề xuất (người điều phối, được người dùng uỷ quyền 2026-12-24) |
| Q-6 | Thông báo khi xong việc | Chỉ trên Mac, chỉ khi cửa sổ không được xem, xin quyền bằng nút. iPhone để sau (cần service worker + Push) | Chốt theo đề xuất (người điều phối, được người dùng uỷ quyền 2026-12-24) |

## Kết quả

- **Tech Lead review DR (2026-12-24)**: không Chặn. 4 mục Nên sửa (1 khe `Popen` → `_write_lock`; 2 review DR-0024 mồ côi; 3 `mo-studio.command` kickstart giữa job; 4 log tăng mãi) và 5 Gợi ý (5 từ chối cài từ worktree; 6 env plist tối thiểu + `os.environ`; 7 chỉ `bootout`/`bootstrap`; 8 Studio luôn mở cho iPhone; 9 chờ ~2 phút không request): đã nhận hết vào Thay đổi cấu trúc, C-0033-1/3/7/8, D-1..D-8b, E-11..E-13, R-2..R-2d, R-9. Mục 10 (thông báo trên Safari Dock app chưa chắc): giữ làm cổng Dev-0 (A-2).

(Phần còn lại điền sau Dev-0, Dev, Reviewer, Tester, MKTG.)

## Liên quan

- DR-0001 (Studio, C-0001-3), DR-0027 (khoá job `job.pid`, C-0027-1), DR-0029 (#144, cùng sửa `studio.html`), DR-0030 (bố cục, C-0030-1..6, "không thêm phím tắt" lần đó), DR-0031 (manifest, `HostGate`, C-0031-1/4/6/8, Q-3 launchd để DR riêng).
- Code: `backend/app/creator_main.py` (`STARTED_COMMIT`, `/health`, `REMOTE_PATHS`, `studio_icon`), `backend/app/web/studio.html:4-12,55-79,2860-2891,3702,3716`, `backend/app/web/manifest.webmanifest`, `scripts/mo-studio.command`, `scripts/travel_daily.py:22-52`.
- Ghi nhớ dự án: "Restart Studio after merge" (uvicorn cũ trên :8000 → nút mới Not Found).
