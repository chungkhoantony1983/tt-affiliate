# DR-0031: Mở Studio trên iPhone qua Tailscale (cài như app)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt (2026-12-23): Dev-0 đạt (C-0031-9), Q-1 người dùng xác nhận | 2026-12-23 | BA | Người dùng (Q-1..Q-4), Tech Lead (review DR) |

Issue: #150, cấp **L** (bảo mật service local). Nhánh `feat/issue-150-studio-iphone`. Số DR giữ theo `dr-draft`: fetch OK, số lớn nhất đang có là DR-0030 (worktree `issue-148`, nhánh `feat/issue-148-studio-layout`), không trùng.

Phụ thuộc: **DR-0030** (#148) làm bố cục màn dọc ≤ 600 px trong `studio.html`. DR này chỉ lo kết nối, bảo vệ và "Thêm vào Màn hình chính". Cả hai đều sửa `<head>` của `studio.html` → merge #148 trước, nhánh này rebase sau (R-5).

## Bối cảnh

**Vấn đề gốc**: người vận hành muốn duyệt/sửa video trên iPhone khi không ngồi trước Mac. Studio chỉ nghe `127.0.0.1:8000` nên iPhone không vào được. Người dùng chọn Tailscale "nếu nó an toàn".

**Người được lợi**: người vận hành (duyệt, sửa lời, tải ảnh tự chụp từ iPhone vào cảnh).

**Đã có sẵn** (đọc code):

| Thứ | Hiện tại | Nguồn |
|-----|----------|-------|
| Bind | uvicorn `--host 127.0.0.1 --port 8000` | `scripts/mo-studio.command:45`, docstring `creator_main.py` |
| Chặn ghi | `require_studio`: `X-Studio == "1"` **và** `request.url.hostname in {"127.0.0.1","localhost"}` → 403 | `backend/app/api/studio.py:73`, `:369-372` |
| Route đọc (`GET /api/studio/videos`, `/files/{name}`, `/video`, `/presenters/...`, `/sheet-rows`…) | Không có guard nào, kể cả kiểm Host | `studio.py` (mọi `@router.get`) |
| `app.html` API | `/api/creator/*`; `POST /videos/{f}/send` dùng token TikTok trong bộ nhớ (`_session`), không cần `X-Studio` | `backend/app/api/creator.py:33`, `:139-144` |
| CORS | Chỉ `CREATOR_WEB_ORIGIN`, header `Content-Type` (không `X-Studio`) | `creator_main.py` |
| `<head>` Studio | Chỉ `charset`, `viewport`, `title`; không manifest, không icon | `studio.html:3-6` |
| Gọi API | `fetch(API + path)` tương đối, tự thêm `X-Studio: 1` khi không phải GET | `studio.html:986-989` |

**Hệ quả khi đặt `tailscale serve` phía trước** (cần Dev-0 xác nhận, A-1):

1. Mọi request tới uvicorn đến từ `127.0.0.1` (tiến trình Tailscale trên Mac). Không đoạn code nào dựa vào `request.client.host` (grep), nên không mở thêm lỗ, nhưng cũng không dùng được IP để phân biệt iPhone với Mac. uvicorn mặc định đọc `X-Forwarded-For` từ `127.0.0.1` nên `client.host` sẽ là IP `100.x` của iPhone; vẫn không dùng làm kiểm bảo mật.
2. Nếu serve giữ nguyên Host (`<máy>.<tailnet>.ts.net`), `require_studio` trả **403 cho mọi nút ghi** trên iPhone → bắt buộc sửa code, không chỉ cấu hình.
3. Route đọc và **toàn bộ `/api/creator`** (kể cả "gửi video vào inbox TikTok" bằng token đang đăng nhập) lộ cho mọi thiết bị trong tailnet. Tailnet gói Personal chỉ gồm thiết bị của người dùng, nhưng vẫn nên đóng `/api/creator` qua đường này vì iPhone không cần nó.
4. Hôm nay route đọc không kiểm Host: một trang web độc hại mở trên Mac có thể dùng DNS rebinding để đọc danh sách video/ảnh. Lỗ này có từ trước, sửa luôn được bằng cùng một lớp kiểm Host (D-6).

**Tailscale serve làm gì** (tài liệu chính thức tailscale.com/kb/1312/serve, cần Dev-0 đối chiếu khi cài): chia sẻ một cổng local thành `https://<máy>.<tailnet>.ts.net` có chứng chỉ HTTPS thật, **chỉ thiết bị trong tailnet** vào được; với request từ thiết bị của một người dùng (không phải thiết bị gắn tag), serve chèn header danh tính `Tailscale-User-Login`, `Tailscale-User-Name`. `tailscale funnel` mới là mở ra Internet; request qua funnel có header `Tailscale-Funnel-Request` và không có header danh tính.

**Ràng buộc ngoài**: không đổi `app.html`, scope TikTok (đang xét duyệt). Shopee tạm dừng (không liên quan). Kênh chưa có quyền affiliate (không liên quan).

**Chi phí**:

| Việc | Chi phí | Nguồn |
|------|---------|-------|
| Tailscale gói Personal | $0 (theo tailscale.com/pricing: miễn phí cho dùng cá nhân; giới hạn số người/thiết bị của gói: Dev-0 chép lại từ trang giá ngày cài, BA không ghi số chưa kiểm) | trang giá Tailscale |
| `tailscale serve` + chứng chỉ HTTPS `ts.net` | $0, có trong gói Personal | tailscale.com/kb/1312/serve |
| Manifest, icon, middleware | $0, 0 lượt Gemini, 0 lượt Groq, không Drive/Sheet/Hedra | |
| Mac thức để iPhone vào được | Điện năng: chưa rõ, không ước đoán. Chỉ giữ thức tối đa `STUDIO_AWAKE_IDLE_MIN` (90 phút) sau lần iPhone vào gần nhất, hoặc khi có job (C-0031-11) | |
| Hedra từ iPhone | **$0**: từ iPhone không tạo được người dẫn nói (C-0031-10, Q-1 tạm). Trên Mac không đổi (C-0025-7) | DR-0025 |

## Quyết định

**Giữ uvicorn ở `127.0.0.1`; iPhone vào qua `tailscale serve --bg 8000` (HTTPS, chỉ tailnet, không funnel). Thêm một middleware ở `creator_main.py` kiểm Host theo danh sách trắng: Host local như cũ; Host `ts.net` (biến `STUDIO_REMOTE_HOST`) chỉ được vào khi header `Tailscale-User-Login` nằm trong `STUDIO_REMOTE_USERS`, không có `Tailscale-Funnel-Request`, và đường dẫn thuộc Studio (`/studio`, `/api/studio/*`, manifest, icon); `/api/creator` qua đường này → 404; từ chối `Sec-Fetch-Site` khác gốc, lệnh ghi phải có `Origin` đúng host `ts.net`. Middleware chạy ngoài cùng và chỉ được code sau khi Dev-0 đo thật đạt. `X-Studio: 1` vẫn bắt buộc cho mọi lệnh ghi. Thêm `manifest.webmanifest` + icon + meta `apple-mobile-web-app-*` để "Thêm vào Màn hình chính" mở dạng standalone. Không service worker, không offline. Biến trống = tắt đường iPhone, hành vi giống hệt hôm nay (trừ Host lạ bị từ chối).**

## Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | `tailscale serve` + middleware Host/danh tính/đường dẫn + manifest | ⭐ | $0; HTTPS thật (Safari cho "Thêm vào Màn hình chính" chạy standalone); chỉ tailnet; danh tính do Tailscale cấp nên không phải làm đăng nhập; uvicorn không đổi bind |
| B | Như A nhưng thêm mã truy cập/cookie riêng của Studio | | Thêm màn đăng nhập, lưu bí mật, xử lý hết hạn; người không code dễ quên mã. Header danh tính + tailnet riêng đã đủ cho 1 người dùng. Để dành nếu sau này có thiết bị gắn tag hoặc nhiều người dùng (khi đó không có header danh tính) |
| C | Bind `0.0.0.0` (hoặc IP Tailscale `100.x`) và vào thẳng `http://<ip>:8000` | | `0.0.0.0` mở cho cả wifi chung (quán cà phê, công ty); HTTP thường nên iOS không cho standalone/clipboard đầy đủ; mất lớp kiểm Host. Bind `100.x` thì IP có thể đổi, phải sửa `mo-studio.command` |
| D | `tailscale funnel` hoặc tunnel công khai (ngrok, Cloudflare Tunnel) | | Mở Studio ra Internet: ai có link là thấy, có nút tốn tiền Hedra, có token TikTok trong bộ nhớ. Không chấp nhận |

## Thay đổi cấu trúc

| Thứ | Trước | Sau | Lý do |
|-----|-------|-----|-------|
| `creator_main.py` | Không kiểm Host | Middleware `HostGate` (ASGI thuần), gọi `add_middleware` **cuối cùng** nên chạy ngoài cùng, trước CORS và `PrivateNetworkAccess`. Chỉ đọc header `host` trong `scope["headers"]`, không tin `X-Forwarded-Host` / `Forwarded`. Xem bảng luật dưới | Một chỗ cho mọi route, kể cả route đọc và preflight `OPTIONS` |
| `studio.py: require_studio` | Host ∈ `LOCAL_HOSTS` | Host ∈ `LOCAL_HOSTS` ∪ {`STUDIO_REMOTE_HOST`} (nếu biến có giá trị); `X-Studio` giữ nguyên | Nút ghi chạy được trên iPhone; middleware đã kiểm danh tính |
| Route mới (không cần `X-Studio`, chỉ GET) | — | `GET /manifest.webmanifest`, `GET /studio-icon-180.png`, `GET /studio-icon-512.png` | Safari cần cho "Thêm vào Màn hình chính" |
| File mới | — | `backend/app/web/manifest.webmanifest`, `studio-icon-180.png`, `studio-icon-512.png` (Dev vẽ bằng Pillow, chữ/hình đơn giản, không dùng ảnh có bản quyền) | |
| `studio.html <head>` | 3 thẻ | + `<link rel="manifest">`, `<link rel="apple-touch-icon" href="/studio-icon-180.png">`, `<meta name="apple-mobile-web-app-capable" content="yes">`, `apple-mobile-web-app-title` = "Studio", `apple-mobile-web-app-status-bar-style` = `default`, `theme-color`. `viewport` thuộc DR-0030 | |
| `.env.example` | — | `STUDIO_REMOTE_HOST=` (vd `mac-mini.tail1234.ts.net`, trống = tắt), `STUDIO_REMOTE_USERS=` (email đăng nhập Tailscale, phân cách dấu phẩy) | |
| `mo-studio.command` | `exec uvicorn …` | **Không đổi** | Giữ thức làm trong service, tắt Studio là hết |
| Giữ Mac thức (Q-2) | Không có | Trong `creator_main.py`: `HostGate` ghi mốc `last_remote = time.monotonic()` (biến trong bộ nhớ, không file) mỗi khi một request Host từ xa qua được cổng danh tính. Một luồng nền (daemon, bật ở startup) mỗi 60 s: nếu `now - last_remote < STUDIO_AWAKE_IDLE_MIN*60` **hoặc** `storage/studio-logs/job.pid` tồn tại (DR-0027) → bảo đảm có một tiến trình `caffeinate -i -w <pid uvicorn>`; ngược lại → `terminate()` nó. `-w` làm caffeinate tự thoát khi Studio dừng. Chưa từng có truy cập từ xa và không job → không caffeinate | Ít code nhất: 1 biến, 1 luồng, 1 subprocess; không file mốc, không sửa script |
| Studio: nút "Tạo người dẫn nói" (Q-1 tạm) | Hiện ở mọi thiết bị | `studio.html`: khi `location.hostname` không phải `127.0.0.1`/`localhost` → không vẽ nút `#b-pres-lipsync`, thay bằng dòng "Tạo người dẫn nói chỉ làm trên Mac". Server: `POST /videos/{f}/presenter/lipsync` với Host từ xa → 403 (`HostGate`, đường dẫn kết thúc `/presenter/lipsync`). `POST …/presenter/estimate` ($0, `--estimate`) vẫn cho | Chặn ở server là chính, ẩn nút chỉ để đỡ nhầm |
| `.env.example` (thêm) | — | `STUDIO_AWAKE_IDLE_MIN=90` (phút; `0` = không bao giờ giữ thức) | |
| launchd | Chỉ `travel-daily` | Không thêm (Q-3: DR riêng sau) | |

**Luật `HostGate`** (Host so sánh chữ thường, bỏ phần `:cổng`):

| Host | Điều kiện thêm | Kết quả |
|------|----------------|---------|
| `127.0.0.1`, `localhost` | — | Như hôm nay (mọi route, kể cả `/api/creator`, app.html) |
| = `STUDIO_REMOTE_HOST` (biến khác rỗng) | Có `Tailscale-Funnel-Request` | 403 |
| như trên | `Tailscale-User-Login` thiếu hoặc không thuộc `STUDIO_REMOTE_USERS` (so chữ thường) | 403, chữ tiếng Việt "Thiết bị này chưa được phép mở Studio" |
| như trên | Header `Sec-Fetch-Site` có giá trị `cross-site` hoặc `same-site` | 403 (thiếu header hoặc `same-origin` / `none` thì xét tiếp) |
| như trên | Method khác `GET`/`HEAD` (gồm `OPTIONS`) và `Origin` khác đúng `https://<STUDIO_REMOTE_HOST>` (thiếu cũng tính là khác) | 403 |
| như trên | Đường dẫn không khớp: tập chính xác {`/`, `/studio`, `/manifest.webmanifest`, `/studio-icon-180.png`, `/studio-icon-512.png`} hoặc tiền tố `/api/studio/` (không dùng `*`, `/api/studiox` không khớp). `raw_path` chứa `%2f`/`%2F`/`%5c` hoặc đoạn `..` → cũng tính là không khớp | 404 (gồm `/api/creator/*`, `/health`, `/docs`) |
| như trên | Còn lại | Cho qua; `/` vẫn chuyển hướng `/studio` |

`Sec-Fetch-Site` chặn cả GET có tác dụng phụ (`/sheet-rows`, `/travel-rows` gọi Google Sheet) khi bị trang khác gọi tới; trang Studio gọi `fetch` cùng gốc nên luôn là `same-origin`. Kiểm `Origin` chỉ cho method ghi vì trình duyệt không gửi `Origin` với GET cùng gốc.
| Bất kỳ Host khác (kể cả `STUDIO_REMOTE_HOST` khi biến rỗng) | — | 403 (chống DNS rebinding, cả route đọc) |

Luồng: iPhone (Safari/biểu tượng màn hình chính) → `https://<máy>.<tailnet>.ts.net/studio` → Tailscale trên iPhone → mạng Tailscale (mã hoá đầu-cuối WireGuard) → Tailscale trên Mac (serve, chèn header danh tính) → `http://127.0.0.1:8000` → `HostGate` → router.

## Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 0 | Người dùng cài Tailscale trên Mac + iPhone, đăng nhập cùng tài khoản, bật MagicDNS + HTTPS Certificates, chạy `tailscale serve --bg 8000` (agent không đăng nhập hộ) | Người dùng (BA hướng dẫn) | Mục "Hướng dẫn vận hành" | Tên máy `ts.net`, email đăng nhập | Mac, iPhone |
| Dev-0 | **Cổng bắt buộc, chưa qua thì không viết dòng code nào.** Trên Mac đã có serve, ghi **nguyên văn** (lệnh + output) vào "Kết quả": (a) Host uvicorn nhận được (log tạm in `scope["headers"]`); (b) mọi header `Tailscale-*` nhận được; (c) gửi `-H 'Tailscale-User-Login: evil@x'` từ **một thiết bị tailnet khác** và từ **chính Mac** (qua link `ts.net`): serve xoá/ghi đè hay để lọt. Lọt ở bất kỳ ca nào → dừng, chuyển phương án B (mã truy cập), báo Tech Lead; (d) tải clip 15 MB qua serve; (e) gói Personal có Device approval không; `tailscale serve status` không có dòng Funnel; `lsof -iTCP:8000 -sTCP:LISTEN` chỉ ra `127.0.0.1` | Dev (người dùng bật Tailscale) | A-1..A-4 | Ghi chép nguyên văn | DR mục Kết quả |
| 1 | `HostGate` (gồm chặn `presenter/lipsync` từ xa) + luồng giữ thức `caffeinate` + đọc 3 biến env + sửa `require_studio` + self-check `scripts/selfcheck_remote_host.py` (TestClient, giả header, đồng hồ giả) | Dev | Bảng luật, D-1..D-25, chỉ sau khi Dev-0 đạt (C-0031-9) | Code + selfcheck | `creator_main.py`, `studio.py`, `app/core/config.py` nếu cần, `scripts/` |
| 2 | Manifest + 2 icon + route + thẻ `<head>` | Dev | Bảng cấu trúc | File | `backend/app/web/`, `creator_main.py`, `studio.html` (`<head>` chỉ) |
| 3 | `.env.example` 2 biến + chú thích | Dev | | | `.env.example` |
| 4 | Review bảo mật: luật Host, đọc header, khớp chuỗi, funnel, rebinding, `/api/creator` | Tech Lead | DR + diff | Báo cáo | |
| 5 | Soát diff theo C-0031-1..6, C-0001-3, C-0030-1 | Reviewer | diff | Báo cáo | |
| 6 | Bảng quyết định D-1..D-25 bằng selfcheck; E-1..E-11 trên iPhone thật nếu có | Tester | DR | Báo cáo nguyên văn | thư mục tạm |
| 7 | Review hướng dẫn cài cho người không code (chữ, thứ tự bước, ảnh chụp nếu có) | MKTG | Hướng dẫn vận hành | Góp ý | |
| 8 | Cập nhật tài liệu SSoT | BA | Kết quả | Docs | Bảng SSoT |

Việc 1 và 2 cùng sửa `creator_main.py` nên một Dev làm tuần tự, không chia song song.

## Rủi ro và giả định

- **A-1** `tailscale serve` giữ Host gốc (`<máy>.<tailnet>.ts.net`) khi chuyển tới `127.0.0.1:8000`. Nếu Dev-0 thấy Host là `127.0.0.1:8000` thì kiểm Host không phân biệt được iPhone: **dừng**, BA viết phương án dự phòng, Tech Lead duyệt lại trước khi code. Không tự dùng "có header danh tính = từ xa".
- **A-2** serve chèn `Tailscale-User-Login` cho thiết bị của người dùng và xoá header cùng tên do client gửi, cả từ thiết bị khác lẫn từ chính Mac. Dev-0 (c) kiểm; lọt → dừng, báo Tech Lead, chuyển sang phương án B.
- **A-4** Gói Personal có Device approval (thiết bị mới phải được duyệt trong trang quản trị mới vào tailnet). Dev-0 (e) kiểm; không có thì ghi lại, rủi ro dồn vào A-3 + danh sách email.
- **A-3** Tailnet chỉ có thiết bị của người dùng (gói Personal, không mời người khác). Mời thêm người → họ vào được tới `HostGate` nhưng bị chặn nếu email không có trong `STUDIO_REMOTE_USERS`.
- **R-1** Mac ngủ / Studio tắt / cửa sổ Terminal bị đóng → iPhone báo không kết nối. Xử lý: hướng dẫn vận hành (cài đặt năng lượng, Q-2); Studio không bật lại được từ iPhone (Q-3).
- **R-2** Người dùng lỡ bật `tailscale funnel`. Xử lý: `HostGate` 403 khi có `Tailscale-Funnel-Request` hoặc không có danh tính (D-5); hướng dẫn ghi rõ "không bao giờ bấm Funnel".
- **R-3** Mất iPhone đang đăng nhập Tailscale → người nhặt được mở được Studio nếu mở khoá được máy. Xử lý: hướng dẫn gỡ thiết bị trong trang quản trị Tailscale (Machines → Remove), hoặc xoá dòng `STUDIO_REMOTE_HOST` rồi bật lại Studio.
- **R-4** Nút tốn tiền Hedra bấm nhầm trên màn hình nhỏ. Xử lý: từ iPhone không tạo được (C-0031-10); trên Mac giữ hộp xác nhận + `--max-usd` + trần `PRESENTER_BUDGET_USD`.
- **R-7** Mac ngủ giữa lúc iPhone đang dùng, nếu iPhone để yên > 90 phút. Chấp nhận: người dùng muốn máy được nghỉ. Muốn vào lại thì bật Mac bằng tay. macOS "Wake for network access" cần Bonjour Sleep Proxy (Apple TV / HomePod trong nhà) và không đánh thức tin cậy qua Tailscale → không dựa vào (ngoài phạm vi).
- **R-8** Luồng giữ thức lỗi (không có lệnh `caffeinate`, subprocess chết) → chỉ ghi log `[AWAKE_FAILED]`, Studio chạy tiếp, Mac ngủ như bình thường.
- **R-5** Xung đột `<head>` / CSS với #148. Merge #148 trước; nhánh này chỉ thêm thẻ, không sửa `viewport`.
- **R-6** Trang standalone iOS: link `target="_blank"` (vd mở link Drive, trang nguồn) mở sang Safari; `confirm()`/`prompt()` vẫn chạy. Tester ghi lại hành vi thật (E-8), không sửa trong DR này.

## Ràng buộc mới

- **C-0031-1** Uvicorn chỉ bind `127.0.0.1`. Không thêm `--host 0.0.0.0`, IP LAN hay IP Tailscale ở bất kỳ script nào. Kiểm: `grep -rn -- "--host" scripts/ backend/` chỉ ra `127.0.0.1`. Gỡ: DR mới.
- **C-0031-2** Chỉ dùng `tailscale serve`, không `tailscale funnel`, không tunnel công khai. Code từ chối request có `Tailscale-Funnel-Request`. Gỡ: DR mới có đăng nhập riêng.
- **C-0031-3** Mọi request (cả GET) có Host không thuộc `{127.0.0.1, localhost, STUDIO_REMOTE_HOST khác rỗng}` → 403. Phạm vi: toàn service `creator_main`. Gỡ: DR mới.
- **C-0031-4** Qua Host từ xa chỉ phục vụ Studio (`/`, `/studio`, `/api/studio/*`, manifest, icon); `/api/creator/*` và mọi route khác → 404; header `Tailscale-User-Login` phải thuộc `STUDIO_REMOTE_USERS`. `X-Studio: 1` vẫn bắt buộc cho lệnh ghi (C-0001-3 giữ nguyên). `app.html` không đổi.
- **C-0031-5** Không bỏ hay nới bước xác nhận của "Tạo người dẫn nói" trên Mac; mọi lệnh tốn tiền vẫn theo C-0025-7.
- **C-0031-6** Không service worker, không cache offline. `STUDIO_REMOTE_HOST` trống = đường iPhone tắt hoàn toàn.
- **C-0031-7** Với Host từ xa: `Sec-Fetch-Site` = `cross-site`/`same-site` → 403; method khác `GET`/`HEAD` phải có `Origin` đúng bằng `https://<STUDIO_REMOTE_HOST>`, không thì 403. Bổ sung (không thay) `X-Studio`. Gỡ: DR mới.
- **C-0031-8** `HostGate` là middleware ngoài cùng (`add_middleware` gọi cuối), chỉ đọc header `host` gốc, không tin `X-Forwarded-Host`/`Forwarded`; khớp đường dẫn bằng tập chính xác + đúng một tiền tố `/api/studio/`, không wildcard; `raw_path` có `%2f`/`%5c`/`..` → 404. Gỡ: DR mới.
- **C-0031-9** Không viết code của DR này khi Dev-0 (a)–(e) chưa ghi nguyên văn vào "Kết quả" và chưa đạt (Host gốc giữ nguyên, header giả bị xoá, không Funnel, chỉ nghe `127.0.0.1`).
- **C-0031-10** (Q-1, người dùng xác nhận 2026-12-23; TTS miễn phí VieNeu là issue riêng) Với Host từ xa, `POST /api/studio/videos/{f}/presenter/lipsync` → 403, `HostGate` chặn trước router, không `_start_job`. Studio ẩn nút "Tạo người dẫn nói" khi không mở trên Mac và hiện "Tạo người dẫn nói chỉ làm trên Mac". `…/presenter/estimate` ($0) không bị chặn. Gỡ: DR mới.
- **C-0031-11** Giữ Mac thức chỉ bằng `caffeinate -i -w <pid uvicorn>` do service bật/tắt: chỉ chạy khi lần truy cập từ xa gần nhất < `STUDIO_AWAKE_IDLE_MIN` phút (mặc định 90, `0` = tắt) hoặc có `job.pid`. Không đổi cài đặt năng lượng hệ thống (`pmset`), không cần quyền admin. Gỡ: DR mới.

supersedes: không (bổ sung C-0001-3, không thay).

## Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung cần cập nhật | Xong |
|----------|------------------------|------|
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Mục mới "Mở Studio trên iPhone" (nội dung ở dưới) + mục 3 "bật máy chủ": giữ Mac thức | ☐ |
| `.claude/CLAUDE.md` § Studio | Một gạch: serve, 2 biến env, `HostGate`, C-0031-1..4 | ☐ |
| `.env.example` | `STUDIO_REMOTE_HOST`, `STUDIO_REMOTE_USERS`, `STUDIO_AWAKE_IDLE_MIN` | ☐ |
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Truy cập từ xa, luật Host, manifest | ☐ |
| `TODO.md` | Mục #150, câu hỏi mở còn lại | ☐ |

## File thay đổi

| File | Loại |
|------|------|
| `backend/app/creator_main.py` | Sửa (middleware, 3 route GET) |
| `backend/app/api/studio.py` | Sửa (`require_studio`, `LOCAL_HOSTS`) |
| `backend/app/web/manifest.webmanifest`, `studio-icon-180.png`, `studio-icon-512.png` | Mới |
| `backend/app/web/studio.html` | Sửa: `<head>` + ẩn nút `#b-pres-lipsync` khi không mở trên Mac (một điều kiện quanh dòng vẽ nút, gần `:2793`) |
| `scripts/selfcheck_remote_host.py` | Mới |
| `.env.example` | Sửa |
| `scripts/mo-studio.command` | **Không đổi** |
| `app.html`, `backend/app/api/creator.py` | **Không đổi** |

## Tiêu chí hoàn thành (DoD)

### Bảng quyết định cho code

Cách kiểm mặc định: `scripts/selfcheck_remote_host.py` dùng `TestClient(app, base_url=…)` + header giả, env đặt trong tiến trình; `R=mac.tail1234.ts.net`, `U=nguoi@vd.com` (`STUDIO_REMOTE_HOST=R`, `STUDIO_REMOTE_USERS=U`) trừ khi ghi khác.

| # | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|---------|------------------|-----------|
| D-1 | Bình thường | Host `R`, `Tailscale-User-Login: U`, `GET /studio` | 200, `text/html` | selfcheck |
| D-2 | Bình thường | Như D-1, `POST /api/studio/job/cancel` có `X-Studio: 1` (không có job) | Không phải 403 (mã giống khi gọi bằng Host `127.0.0.1`) | selfcheck so 2 mã |
| D-3 | Lỗi | Như D-2 nhưng **không** `X-Studio` | 403 | selfcheck |
| D-4 | Lỗi | Host `R`, không có `Tailscale-User-Login`; và lần 2 với `Tailscale-User-Login: khac@vd.com` | 403 cả hai, kể cả `GET /api/studio/videos` | selfcheck |
| D-5 | Lỗi | Host `R`, `U` hợp lệ, thêm `Tailscale-Funnel-Request: ?1` | 403 | selfcheck |
| D-6 | Lỗi | Host `evil.example`, `GET /api/studio/videos` và `GET /studio` | 403 (trước DR: 200) | selfcheck |
| D-7 | Lỗi | Host `R`, `U` hợp lệ, `GET /api/creator/me`, `GET /api/creator/videos`, `POST /api/creator/videos/x/send`, `GET /health` | 404 cả bốn | selfcheck |
| D-8 | Biên | `STUDIO_REMOTE_HOST` rỗng, Host `R`, `U` hợp lệ | 403 | selfcheck |
| D-9 | Biên | Host `MAC.TAIL1234.TS.NET:443`, login `Nguoi@VD.com` | Như D-1 (so chữ thường, bỏ cổng) | selfcheck |
| D-10 | Biên | `STUDIO_REMOTE_USERS=" a@x.com , U "` | `U` được qua (bỏ khoảng trắng) | selfcheck |
| D-11 | Bình thường | Host `R`, `U`: `GET /manifest.webmanifest`, `/studio-icon-180.png` | 200; manifest JSON có `"display":"standalone"`, `"start_url":"/studio"`; icon PNG đúng 180×180 | selfcheck + Pillow đọc kích thước |
| D-12 | Hồi quy | Host `127.0.0.1:8000` / `localhost:8000`: `GET /api/creator/me`, `GET /api/studio/videos`, `POST` ghi có `X-Studio` | Mã giống trước DR (app.html không đổi) | selfcheck + chạy lại `selfcheck_delete.py`, `selfcheck_studio_job.py`, `selfcheck_concepts.py`, `selfcheck_studio_clip.py`, `selfcheck_studio_travel_create.py` đều pass |
| D-13 | Hồi quy | `git diff origin/main -- app.html backend/app/api/creator.py` | Rỗng | lệnh git |
| D-14 | Hồi quy | `grep -rn -- "--host" scripts/ backend/ \| grep -v 127.0.0.1` | Không có dòng nào (C-0031-1) | grep |
| D-15 | Lỗi | Host `R`, `U` hợp lệ, `OPTIONS /api/studio/create` kèm `Origin: https://evil.example`, `Access-Control-Request-Method: POST`; và `OPTIONS /api/creator/me` | 403 hoặc 404, không có `access-control-allow-origin` trong phản hồi (HostGate chạy trước CORS) | selfcheck |
| D-16 | Lỗi | Host `R`, `U` hợp lệ, `GET /api/studio/sheet-rows` kèm `Sec-Fetch-Site: cross-site` (và lần 2 `same-site`) | 403; `get_sheet`/hàm đọc Sheet **không** được gọi (selfcheck thay hàm bằng hàm giả đếm lượt = 0) | selfcheck |
| D-17 | Lỗi | Host `R`, `U` hợp lệ, `X-Studio: 1`, `POST /api/studio/job/cancel`: (1) không `Origin`; (2) `Origin: https://evil.example`; (3) `Origin: https://R` | (1) 403, (2) 403, (3) như D-2 | selfcheck |
| D-18 | Biên | Host `R`, `U` hợp lệ: `GET /api/studiox`, `/api/studio/../creator/me`, `/api/studio%2F..%2Fcreator/me`, `/studio-icon-999.png` | 404 cả bốn | selfcheck (gửi `raw_path` thô) |
| D-19 | Hồi quy | Host `R`, `U` hợp lệ, thêm `X-Forwarded-Host: 127.0.0.1` và lần 2 Host `127.0.0.1` + `X-Forwarded-Host: R` | Lần 1: xét theo `R` (không thành local, `/api/creator/me` vẫn 404). Lần 2: xét theo local như hôm nay | selfcheck |
| D-20 | Lỗi | Host `R`, `U` hợp lệ, `Origin: https://R`, `X-Studio: 1`, `POST /api/studio/videos/<bản sao>/presenter/lipsync` `{confirm:true, usd:0.1}`, `PRESENTER_LIPSYNC=fake` | 403; không có `job.pid`, không dòng nào trong sổ chi `_spend.json` (so hash trước/sau) | selfcheck |
| D-21 | Hồi quy | Như D-20 nhưng `…/presenter/estimate`; và D-20 với Host `127.0.0.1` | estimate: mã như gọi từ Mac. Lipsync từ `127.0.0.1`: như trước DR (`selfcheck_studio_presenter.py` pass) | selfcheck |
| D-22 | Bình thường | `studio.html` mở bằng Host `R` (DevTools đổi `location` không được → Tester mở qua link `ts.net` thật, hoặc kiểm hàm bằng `grep`) | Không có nút `#b-pres-lipsync`; có dòng "Tạo người dẫn nói chỉ làm trên Mac". Mở bằng `127.0.0.1`: nút như cũ | Thao tác / grep |
| D-23 | Bình thường | Luồng giữ thức với đồng hồ giả: (1) chưa có request từ xa, không job; (2) có request từ xa lúc t; (3) t + 89 phút; (4) t + 91 phút, không job; (5) t + 91 phút, có `job.pid`; (6) `STUDIO_AWAKE_IDLE_MIN=0` | (1) không caffeinate; (2)(3) có đúng **một** tiến trình; (4) đã terminate; (5) có; (6) không bao giờ có | selfcheck tách hàm quyết định `should_stay_awake(now, last_remote, job_running, idle_min)` + `pgrep -f "caffeinate -i -w"` một lần thật |
| D-24 | Biên | Dừng uvicorn (Ctrl+C / SIGTERM) khi caffeinate đang chạy | Trong ≤ 5 s `pgrep -f "caffeinate -i -w <pid>"` rỗng; `pmset -g assertions` không còn `PreventUserIdleSystemSleep` của caffeinate | Lệnh tay |
| D-25 | Lỗi | `PATH` không có `caffeinate` (giả lập) | Log `[AWAKE_FAILED]` một lần, Studio vẫn trả 200 cho `/studio` | selfcheck |

### Bảng E2E

Cần Mac đã cài Tailscale + serve, iPhone thật. Không có iPhone thật / chưa cài Tailscale → ghi "chưa kiểm", không ghi PASS.

| # | Thao tác | Kết quả mong đợi |
|---|----------|------------------|
| E-1 | iPhone bật Tailscale (cùng tài khoản), Safari mở `https://<máy>.<tailnet>.ts.net/studio` | Studio hiện danh sách video, có ổ khoá HTTPS, không cảnh báo chứng chỉ |
| E-2 | Trên iPhone: sửa lời 1 cảnh của bản sao video thử → Lưu → Dựng lại | Lưu được (không 403), job chạy, banner job hiện như trên Mac |
| E-3 | iPhone **tắt** Tailscale, dùng 4G hoặc cùng wifi với Mac, mở cùng link | Không vào được (không phân giải tên hoặc hết giờ chờ) |
| E-4 | Thiết bị khác cùng wifi, không có Tailscale, mở `http://<IP LAN của Mac>:8000/studio` | Không kết nối được (uvicorn chỉ nghe 127.0.0.1) |
| E-5 | Từ iPhone trong tailnet mở `https://<máy>.<tailnet>.ts.net/api/creator/me` | 404 |
| E-6 | Trên Mac: `curl -s -o /dev/null -w '%{http_code}' -H 'Host: evil.example' http://127.0.0.1:8000/api/studio/videos` | `403` |
| E-7 | Safari iPhone → Chia sẻ → "Thêm vào Màn hình chính" → mở từ biểu tượng | Biểu tượng Studio (không phải ảnh chụp trang), tên "Studio"; mở ra không có thanh địa chỉ Safari (standalone) |
| E-8 | Trong app standalone: mở một link ngoài (link nguồn travel hoặc Drive) | Ghi lại hành vi thật (mở Safari / mở trong app); chỉ ghi, không sửa |
| E-9 | Trên Mac sau khi cài: mở `http://127.0.0.1:8000/studio` và `app.html` | Mọi thứ như trước DR |
| E-10 | iPhone mở một video có người dẫn AI | Không thấy nút "Tạo người dẫn nói", thấy "Tạo người dẫn nói chỉ làm trên Mac" |
| E-11 | iPhone vào Studio, rồi để yên; trên Mac chạy `pmset -g assertions` lúc 5 phút và lúc > 91 phút (`STUDIO_AWAKE_IDLE_MIN=90`, hoặc đặt `2` để thử nhanh) | 5 phút: có assertion của `caffeinate`; sau hạn: không còn |

### Tài liệu

Bảng SSoT ở trên tick đủ; tên lệnh, nhãn nút trong hướng dẫn khớp app Tailscale thật (BA đối chiếu khi người dùng cài xong).

### Cổng chất lượng

Dev-0 (a)–(e) đã ghi nguyên văn và đạt trước khi code (C-0031-9); D-1..D-25 pass (selfcheck), E-1..E-11 có kết quả thật hoặc "chưa kiểm"; Tech Lead không còn lỗi mức Bug; Reviewer không còn lỗi chặn.

## Hướng dẫn vận hành (bản nháp, BA đưa vào `huong-dan-van-hanh-hang-ngay.md` sau khi Dev-0 xác nhận tên nút)

**Làm một lần trên Mac**

1. Vào `tailscale.com/download`, tải bản cho macOS, cài như app thường. Mở Tailscale (biểu tượng trên thanh menu, góc trên bên phải).
2. Bấm biểu tượng → "Log in", đăng nhập bằng tài khoản Google (hoặc Apple) của bạn. Chọn gói **Personal** (miễn phí). Không mời ai khác vào.
3. Trên trang quản trị Tailscale (`login.tailscale.com/admin`) → **Machines** → máy Mac → "Edit machine name": đổi sang tên **trung tính** (vd `may-1`, không tên người, không tên shop). Làm trước bước 4, vì khi bật chứng chỉ HTTPS tên máy được ghi vào sổ chứng chỉ công khai (ai cũng tra được).
4. Mục **Settings**: bật **Device approval** (thiết bị mới phải được bạn duyệt mới vào được) và **giữ nguyên Key expiry** (không bấm "Disable key expiry"; hết hạn thì đăng nhập lại).
5. Mục **DNS** → bật **MagicDNS** và **HTTPS Certificates**.
6. Ghi lại tên máy Mac ở mục **Machines**, dạng `ten-may.tailxxxx.ts.net`, và email bạn vừa đăng nhập.
7. Mở `.env` trong thư mục dự án, thêm 2 dòng (thay bằng của bạn):
   `STUDIO_REMOTE_HOST=ten-may.tailxxxx.ts.net`
   `STUDIO_REMOTE_USERS=email-cua-ban@gmail.com`
8. Mở Terminal, dán lệnh (bản tải từ trang Tailscale; nếu báo "command not found", dùng đường dẫn đầy đủ `/Applications/Tailscale.app/Contents/MacOS/Tailscale`):
   `tailscale serve --bg 8000`
   Lệnh in ra link `https://ten-may.tailxxxx.ts.net`. Lệnh này nhớ cả sau khi khởi động lại Mac, chỉ chạy một lần.
9. **Không bao giờ** chạy `tailscale funnel` hay bật "Funnel" trong trang quản trị: Funnel mở Studio ra cả Internet.
10. Bấm đúp `scripts/mo-studio.command` để bật lại Studio (Studio đọc `.env` khi bật).

**Làm một lần trên iPhone**

1. App Store → cài **Tailscale** → đăng nhập **cùng tài khoản** như trên Mac → cho phép thêm cấu hình VPN.
2. Bật Tailscale (nút gạt trong app). Mở Safari, gõ link ở bước 8.
3. Thấy Studio → bấm nút Chia sẻ (ô vuông có mũi tên) → **Thêm vào Màn hình chính** → Thêm. Từ giờ bấm biểu tượng "Studio" là mở.

**Mỗi lần dùng**

- Mac phải bật và cửa sổ Terminal của Studio phải còn mở. Studio tự giữ Mac không ngủ trong 90 phút kể từ lần cuối bạn mở Studio trên iPhone (và trong lúc máy đang làm video); quá 90 phút không dùng thì Mac ngủ bình thường cho đỡ hại máy. Mac đã ngủ thì iPhone không đánh thức được: phải bật Mac bằng tay. Đổi số phút: dòng `STUDIO_AWAKE_IDLE_MIN` trong `.env` (`0` = không giữ). MacBook gập nắp vẫn ngủ.
- (Thử, không chắc chạy) Cài đặt hệ thống → Năng lượng → "Wake for network access": chỉ có tác dụng khi trong nhà có Apple TV hoặc HomePod, và thường không đánh thức được qua Tailscale. Đừng dựa vào.
- iPhone báo không kết nối được: kiểm (1) Tailscale trên iPhone đang bật, (2) Mac còn thức, (3) cửa sổ Studio còn mở.
- Hiện "Thiết bị này chưa được phép mở Studio": email trên iPhone khác email trong `STUDIO_REMOTE_USERS`.
- Mất iPhone: vào trang quản trị Tailscale → Machines → chọn iPhone → Remove.
- Nút "Tạo người dẫn nói" (tốn tiền) không có trên iPhone; Studio ghi "Tạo người dẫn nói chỉ làm trên Mac". Trên Mac vẫn hỏi xác nhận số tiền như cũ.

**Tắt đường iPhone**: xoá dòng `STUDIO_REMOTE_HOST` trong `.env`, bật lại Studio; và chạy `tailscale serve reset`.

## Những gì KHÔNG làm

- Không `tailscale funnel`, không mở cổng ra LAN/Internet, không tunnel công khai.
- Không service worker, không offline, không thông báo đẩy.
- Không bố cục màn dọc (DR-0030), không đổi luật nhận ảnh HEIC (DR-0030 E-17 ghi nhận).
- Không mã truy cập/cookie riêng (phương án B), không đa người dùng.
- Không đổi `app.html`, `/api/creator`, scope TikTok.
- Không tự cài/đăng nhập Tailscale hộ người dùng.
- Không launchd giữ Studio chạy nền (Q-3: DR riêng sau).
- Không đánh thức Mac từ xa (Wake on LAN / "Wake for network access" / Bonjour Sleep Proxy): không tin cậy qua Tailscale, chỉ ghi hướng dẫn thử.
- Không thay Hedra bằng VieNeu-TTS: VieNeu chỉ tạo tiếng, không tạo clip mặt mấp máy môi. Đánh giá TTS và lip-sync miễn phí là issue riêng.

## Câu hỏi mở cho người dùng

| # | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Nút tốn tiền "Tạo người dẫn nói" (Hedra) có cho bấm từ iPhone không? | Cho bấm, giữ hộp xác nhận + trần tháng như trên Mac (C-0031-5). Nếu muốn chặt hơn: ẩn nút khi mở từ iPhone. Tech Lead đồng ý cho bấm; thiệt hại tối đa = `PRESENTER_BUDGET_USD` | Người dùng muốn tránh tốn tiền, hỏi dùng VieNeu-TTS miễn phí thay Hedra. VieNeu chỉ là TTS, không tạo clip mặt nên không thay được Hedra; việc đánh giá là issue riêng. **Quyết định tạm (chờ người dùng xác nhận một câu)**: từ iPhone không tạo người dẫn nói được (403 + ẩn nút, C-0031-10), xem giá vẫn được |
| Q-2 | Khi Studio đang bật, có cho máy tự giữ Mac không ngủ (chạy uvicorn dưới `caffeinate -i`, tắt cửa sổ Studio là hết giữ) không? | Có: một dòng trong `mo-studio.command`, $0, chỉ giữ thức khi Studio bật. MacBook gập nắp vẫn ngủ | Có giữ, nhưng tự nhả nếu 1–2 giờ iPhone không vào. Thiết kế: C-0031-11 (90 phút hoặc có job). Hỏi thêm "đánh thức qua wifi": ngoài phạm vi (R-7) |
| Q-3 | Có cần Studio tự bật khi khởi động Mac (launchd) để không phải mở Terminal không? | Chưa làm trong DR này: thêm một tiến trình chạy nền thường trực, đổi cách khởi động lại sau merge (xem ghi nhớ "Restart Studio after merge"). Làm DR riêng nếu cần | OK (DR riêng sau) |
| Q-4 | Tailnet chỉ có thiết bị của bạn, không mời người khác? | Đúng, chỉ bạn; `STUDIO_REMOTE_USERS` một email | Đúng, chỉ người dùng |

## Kết quả

**Review DR (Tech Lead, 2026-12-23)**: "An toàn nếu Dev-0 xác nhận serve giữ Host gốc và xoá header danh tính client gửi, HostGate chạy ngoài cùng, Funnel không bao giờ bật." Đã xử lý trong DR: Dev-0 thành cổng bắt buộc (C-0031-9, thêm (e), thêm ca header giả gửi từ chính Mac, phương án dự phòng khi Host bị đổi phải qua Tech Lead duyệt); `Sec-Fetch-Site` + `Origin` (C-0031-7, D-16, D-17); HostGate ngoài cùng, chỉ đọc `host` (C-0031-8, D-15, D-19); khớp đường dẫn chính xác (D-18); hướng dẫn thêm Device approval, giữ key expiry, đặt tên máy trung tính; Q-1: Tech Lead đồng ý.

Dev-0 (2026-12-23, người điều phối đo trên Mac; Tailscale macOS app, máy `mkmacbook-pro`, tailnet `tail52e3a5`). Đo bằng server echo tạm `127.0.0.1:8099` + `tailscale serve --bg 8099` (không phơi Studio trước khi có HostGate); tắt serve sau khi đo. Email/tên/ảnh thật được che (repo công khai).

- `tailscale serve status`: `https://mkmacbook-pro.tail52e3a5.ts.net (tailnet only)` → `|-- / proxy http://127.0.0.1:8099`. `tailscale funnel status`: cùng dòng "(tailnet only)", **không Funnel**.
- **(a) Host** nhận được: `Host: mkmacbook-pro.tail52e3a5.ts.net` → **Host gốc giữ nguyên, A-1 đạt**.
- **(b) Header serve chèn**: `Tailscale-User-Login: <email người dùng>`, `Tailscale-User-Name: <tên, mã hoá RFC 2047 =?utf-8?q?…?=>`, `Tailscale-User-Profile-Pic: <url>`, `Tailscale-Headers-Info: https://tailscale.com/s/serve-headers`, `X-Forwarded-For: 100.111.189.19`, `X-Forwarded-Host: mkmacbook-pro.tail52e3a5.ts.net`, `X-Forwarded-Proto: https`. Lưu ý Dev: `Tailscale-User-Name` có thể mã hoá RFC 2047, chỉ dùng `Tailscale-User-Login` để so.
- **(c) Header giả từ chính Mac**: gửi `Tailscale-User-Login: attacker@example.com`, `Tailscale-User-Name: Evil`, `Tailscale-Funnel-Request: ?1`, `X-Forwarded-Host: evil.example` → nhận được `Tailscale-User-Login` = email thật của người dùng (bị ghi đè), `Tailscale-User-Name` thật, **không có** `Tailscale-Funnel-Request` (bị xoá), `X-Forwarded-Host` = host thật (bị ghi đè) → **A-2 đạt cho ca từ Mac**. Ca từ thiết bị khác: tailnet chỉ có Mac + iPhone; Safari iOS không gửi được header tuỳ ý nên không tạo được ca giả từ iPhone. Việc xoá/ghi đè làm ở phía serve trên Mac, áp cho mọi request tới serve; ghi "đạt theo ca Mac, ca iPhone không tạo được", Tech Lead xác nhận khi review diff.
- **(d)** POST 15 728 640 byte qua serve → server nhận `body_bytes 15728640` → đạt.
- **(e)** `lsof -nP -iTCP:8000 -sTCP:LISTEN` → `TCP 127.0.0.1:8000 (LISTEN)` (Studio thật) → chỉ localhost, đạt. Device approval: người dùng báo đã cài đặt xong theo hướng dẫn (bật trong trang quản trị); chưa kiểm bằng máy. Tailnet hiện có 2 thiết bị của cùng một người dùng: Mac (100.111.189.19), iPhone (100.102.126.7).
- iPhone mở link `https://mkmacbook-pro.tail52e3a5.ts.net/iphone` trong Safari: mở được, hiện trang JSON của server echo (người dùng xác nhận 2026-12-23).
- Sau khi đo: `tailscale serve --https=443 off` → `No serve config`; server echo đã dừng.
- **Kết luận Dev-0: đạt (C-0031-9).** Được code bước 1 trở đi.

**Dev (2026-12-23)**: xong bước 1 trở đi. Code: `HostGate` (ASGI ngoài cùng) + vòng giữ thức `caffeinate` trong `backend/app/creator_main.py`; `require_studio` nhận `STUDIO_REMOTE_HOST` (`backend/app/api/studio.py`); 3 biến trong `backend/app/core/config.py` + `.env.example`; 6 thẻ `<head>` và ẩn nút lipsync khi host không local (`studio.html`); mới `manifest.webmanifest`, `studio-icon-180.png`, `studio-icon-512.png`, `scripts/selfcheck_remote_host.py`. `app.html`, `api/creator.py` không đổi (D-13 rỗng); D-14 chỉ còn `backend/Dockerfile` có từ trước. Báo cáo gốc: `storage/dev-report-150.md`. Lệch DR đã ghi: đường dẫn (404) kiểm trước Origin/lipsync; `last_remote` ghi sau cổng danh tính; env đọc qua `settings` lúc bật; chưa chạy uvicorn thật qua `tailscale serve`.

**Review diff (Tech Lead)**: không Chặn, đạt "An toàn nếu…". 2 Nên sửa + 2 gợi ý, Dev đã sửa ở vòng 1 và selfcheck có thêm ca: (1) Host local mà kèm header `Tailscale-User-Login`/`Tailscale-Funnel-Request` → 403; (2) vòng giữ thức dùng `bool(_read_lock())` (job.pid chết bị dọn); (3) `terminate()` rồi `wait(timeout=5)`; (4) `last_remote` chỉ ghi khi request qua hết các bước kiểm. Người điều phối đã đọc lại `creator_main.py` và chạy lại selfcheck: OK.

**Reviewer**: không chạy riêng. Tech Lead soát cùng diff, bỏ để tiết kiệm hạn mức (quyết định của người điều phối).

**Tester (nguyên văn `storage/test-150.md`)**: 0 FAIL. PASS: D-1, D-4..D-9, D-11..D-21, D-23/24, hồi quy biến trống, 8 selfcheck exit 0 (delete, studio_job, concepts, studio_clip, studio_travel_create, studio_presenter, studio_labels, remote_host). Ghi chú: D-14 chỉ `backend/Dockerfile:21` có từ trước; D-21 mới kiểm tới mức mã trả về; D-11 chưa đo lại kích thước PNG; Host lạ nay trả 403 thay vì 200 kể cả khi biến trống (đúng thiết kế). **Cần người kiểm**: D-22 (ẩn nút lipsync khi mở từ iPhone; mới đọc code `studio.html:3091`, chưa chạy trình duyệt) và E-1..E-11 trên iPhone thật (đặc biệt E-7 Thêm vào Màn hình chính + icon, E-10 ẩn nút, E-11 caffeinate sau 90 phút). Chưa chạy: D-24 `pmset -g assertions` ngoài lần thử của Tester.

**MKTG**: không chạy (không đổi nội dung video).

**Tài liệu SSoT (BA, 2026-12-23)**: đã cập nhật `docs/operations/huong-dan-van-hanh-hang-ngay.md` (mục 3b), `.claude/CLAUDE.md` (mục Studio), `docs/specs/architecture/capabilities/video-render.md` (§ Studio), `TODO.md` (M2q), `.env.example` (Dev đã làm). Quét số DR: DR-0031 là số lớn nhất, không trùng.

## Liên quan

- DR-0001 (Studio, C-0001-3), DR-0025 (Hedra, C-0025-7), DR-0027 (khoá job), DR-0030 (#148, bố cục màn dọc).
- Code: `backend/app/creator_main.py`, `backend/app/api/studio.py:73,369-372`, `backend/app/api/creator.py:33,139`, `backend/app/web/studio.html:3-6,986-989`, `scripts/mo-studio.command`.
- Tài liệu Tailscale: tailscale.com/kb/1312/serve, tailscale.com/pricing (Dev-0 đối chiếu ngày cài).
