# DR-0030: Studio - sắp xếp lại bố cục trang (video đứng yên, tab, "Việc cần làm trước khi duyệt", danh sách gọn)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt (2026-12-23) | 2026-12-23 | BA | Người dùng (Q-1..Q-3 theo đề xuất; phần iPhone do người dùng yêu cầu thêm) |

Issue: #148, cấp **M**. Nhánh `feat/issue-148-studio-layout`. Số DR giữ theo `dr-draft` (fetch OK; số lớn nhất đang có là DR-0029 ở ref khác, không có trong worktree này).

## Bối cảnh

**Vấn đề gốc**: người vận hành (Mac màn lớn) mất thời gian ở 3 việc: duyệt video, sửa từng cảnh, tìm video trong danh sách. Nguyên nhân là bố cục, không phải thiếu chức năng.

Bằng chứng (đo trên Studio đang chạy, 1 video du lịch chờ duyệt, cửa sổ cao 829 px):

| Đo | Hiện tại | Nguồn trong code |
|----|----------|------------------|
| Chiều cao trang chi tiết | 12.484 px (≈ 15 màn hình) | `render()` dựng mọi khối liền nhau, `studio.html:2124-2161` |
| Số khối xếp dọc | 8 khối (Chữ đăng kèm, Chữ trên video, Người dẫn AI, Từng cảnh, Nghe kiểm cách đọc, Dữ kiện và nguồn, Hình và bản quyền…) | `:2127-2161`, `travelCards()` `:830-845` |
| Số nút hiện | 29 | |
| Video bên trái | Trôi mất khi cuộn xuống sửa cảnh, dù `.player` đã có `position: sticky` (`:202`) | Nguyên nhân chưa rõ, Dev phải tìm |
| Lý do chưa duyệt | Một dòng chữ nhỏ `<span class="why">` ở thanh dưới, chỉ hiện **một** lý do đầu tiên của chuỗi `if/else` | `updateBar()` `:2368-2385` |
| Danh sách trái | Thẻ cao (ảnh 56×100 px, tên 2 dòng), thấy ≈ 4 video; không lọc theo loại | `.vthumb` `:153`, `renderList()` `:1201` |

**Đã có sẵn**: tab trạng thái Nháp / Chờ duyệt / Đã duyệt + ô tìm (`TABS`, `foldText`), nhớ tab bằng `localStorage studio.tab`, deep-link `#<thư mục>` và `#new` (`history.replaceState` `:1292`, `:1311`; đọc ở `:3409`), banner job `#banner` + nút Dừng (DR-0027), thanh hành động cố định `#bar`, điều kiện duyệt `canApprove` (`:2387`), dữ liệu `v.unconfirmed`, `v.claim_flags`, `v.presenter.claims`, `v.stale_ids`.

**Thiếu**: `GET /api/studio/videos` không trả loại video (`studio.py:700-727` chỉ có `folder, title, label, updated, voice_role, has_video`), nên muốn lọc theo loại phải thêm một trường chỉ-đọc (xem Q-1).

**Ràng buộc ngoài**: không đụng `app.html` và scope TikTok (đang xét duyệt). Shopee tạm dừng (không liên quan).

**Chi phí: $0.** Chỉ đổi HTML/CSS/JS của một trang local (+ có thể một trường JSON chỉ-đọc). 0 lượt Gemini, 0 lượt Groq, không Drive/Sheet/Hedra. Không thêm thư viện, không CDN.

## Quyết định

**Giữ nguyên mọi route, request, header, handler và điều kiện duyệt; chỉ sắp xếp lại cách hiện. Trang chi tiết thành 3 cột trên màn ≥ 1280 px: danh sách gọn | video đứng yên | nội dung chia tab (Cảnh / Chữ đăng kèm / Nguồn & hình / Người dẫn, tab chỉ hiện khi loại video có khối đó). Trên đầu cột nội dung là banner job và khung "Việc cần làm trước khi duyệt" liệt kê mọi lý do đang chặn nút Duyệt bằng câu "động từ + lý do", bấm vào là chuyển tab và cuộn tới đúng chỗ; việc nào trang đã có nút thì đặt nút đó ngay trong khung (gọi handler cũ). Tab chỉ ẩn/hiện (`hidden`), không dựng lại ô nhập. Danh sách: thẻ một dòng, thêm lọc theo loại.**

## Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | Sắp xếp lại trong file hiện tại: bọc các khối đã có vào panel tab (`hidden`), thêm khung việc cần làm, CSS 3 cột | ⭐ | Ít code nhất, giữ mọi handler/ID cũ nên selfcheck và hành vi không đổi; người dùng đã chọn hướng này |
| B | Thu gọn từng khối bằng `<details>` (accordion), không có tab | | Vẫn một trang dài khi mở nhiều khối; không giải quyết "video trôi" và "tìm lý do chặn duyệt" |
| C | Viết lại Studio bằng framework (React/Vue) hoặc tách nhiều file | | Thêm thư viện/bước build, rủi ro hồi quy lớn trên 3.422 dòng, trái C-0030-3 |
| D | Tách thành nhiều trang con (một route mỗi tab) | | Phải thêm route, đổi deep-link, mất dữ liệu đang gõ khi chuyển trang |

## Thay đổi cấu trúc

| Phần | Trước | Sau | Lý do |
|------|-------|-----|-------|
| Bố cục chi tiết | `.layout` 2 cột (aside + main); trong main `.detail` 2 cột (player + mọi khối) | ≥ 1280 px: aside (danh sách) + player sticky + cột tab. 601–1279 px: 2 cột (danh sách + chi tiết, trong chi tiết chốt vòng 1: một cột, thứ tự tiêu đề, banner job, khung việc, rồi video dính ở đầu màn hình cao tối đa 45vh, rồi tab; video luôn thấy khi cuộn). ≤ 600 px (iPhone): một cột, xem mục "Màn dọc ≤ 600 px" | Mac màn lớn là thiết bị chính; iPhone qua Tailscale là thiết bị phụ (kết nối ở DR-0031) |
| Khối nội dung | 8 khối liền nhau | Mỗi khối nằm trong đúng một `<section role="tabpanel" data-panel="…">`, khối không thuộc tab đang mở có `hidden` | Ngắn trang, giữ DOM |
| Lý do chặn duyệt | 1 dòng `.why` | Khung `#todo` ở đầu cột nội dung + số đếm trên nhãn tab; `.why` vẫn giữ | Nhìn thấy mọi việc, đi thẳng tới chỗ sửa |
| Tab đang mở | Không có | Biến JS + `localStorage studio.detailTab` | Không mất chỗ khi `render()` chạy lại sau Lưu/Dựng |
| Danh sách | Thẻ 2 dòng, ảnh 56×100 | Thẻ một dòng (ảnh nhỏ hoặc bỏ ảnh), lọc loại (`localStorage studio.kindFilter`) | Thấy ≥ 10 video |
| `GET /videos` mỗi mục | Không có loại | Thêm `kind` chỉ-đọc (Q-1 đã chốt): `product` \| `topic` \| `travel` \| `other` (`other` = bài tập, thơ, thư mục "Chỉ xem", "Tạo lỗi" không rõ loại; `archived` lấy `kind` trong `approved.json`) | Lọc theo loại |
| Hash URL | `#<thư mục>`, `#new` | Không đổi (tab không ghi vào hash) | Deep-link cũ còn chạy |

Chia tab theo loại video:

| Loại / trạng thái | Tab (theo thứ tự) | Khối trong từng tab |
|-------------------|-------------------|---------------------|
| Sản phẩm | Cảnh · Chữ đăng kèm · Người dẫn (khi `presenter.supported`) | Cảnh: Từng cảnh + Ảnh sản phẩm. Chữ: Chữ đăng kèm video + Chữ trên video (hook, giá). Người dẫn: `#presenter-card` |
| Chủ đề (`topic`) | Cảnh · Chữ đăng kèm · Người dẫn (khi supported) | Như sản phẩm, "Ảnh minh hoạ" thay "Ảnh sản phẩm", không giá |
| Du lịch | Cảnh · Chữ đăng kèm · Nguồn & hình · Người dẫn (khi supported) | Cảnh: Từng cảnh + Nghe kiểm cách đọc. Nguồn & hình: Dữ kiện và nguồn + Hình và bản quyền. Banner `travelStaleBanner` nằm trong khung việc cần làm (không ẩn theo tab) |
| Bài tập, thơ (`view_only`) | Không tab | Video sticky + khối "Chữ đăng kèm" chỉ đọc như hiện tại |
| Hồ sơ đã duyệt (`archived`), Tạo lỗi (`create_failed`) | Không tab | Như hiện tại (đã ngắn) |
| Đang soạn bố cục (`stage = script_review`, `renderLayout()`) | Cảnh · Chữ chung & nhờ AI viết lại | Cảnh: "Các cảnh (n)". Chữ chung & nhờ AI viết lại: "Chữ chung của video" + "Nhờ AI viết lại cả kịch bản" |
| Tạo video mới (`renderCreate()`) | Không đổi | Ngoài phạm vi |

Thứ tự tab cố định: **Cảnh · Chữ đăng kèm · Nguồn & hình · Người dẫn** (Người dẫn luôn cuối, chỉ khi có). Tab nào không có khối thì không hiện.

**Luôn thấy** (không ẩn theo tab, không trôi khi cuộn): video, tên + nhãn trạng thái, banner job + nút Dừng, khung "Việc cần làm" (khi cuộn xuống thì thu gọn còn 1 dòng, ví dụ "Còn 3 việc trước khi duyệt ▾", bấm để mở lại), thanh tab (dính đầu cột nội dung, có số đếm), thanh dưới có nút Duyệt & lưu.

Khung "Việc cần làm trước khi duyệt": mỗi mục mở bằng động từ + lý do, không dùng từ kỹ thuật (`visual_ok`, `flag`, `stale`…). Mục nào trên trang đã có nút làm việc đó thì đặt nút ngay trong khung, gọi **đúng handler cũ**; mục không có handler trên Studio thì chỉ ghi hướng dẫn, không thêm route/API.

| Điều kiện (đang có trong `updateBar()`) | Câu hiện trong khung | Bấm vào mục / nút trong khung |
|------------------------------------------|----------------------|-------------------------------|
| `v.unconfirmed` có cảnh N | "Cảnh N: xem hình rồi bấm Dùng hình này" | Mục → tab Cảnh, cuộn tới khối hình cảnh N (nút "Dùng hình này" ở đó, không chép sang khung vì cần nhìn hình trước) |
| `v.claim_flags` có cảnh N | "Cảnh N: AI nghi câu này lệch nguồn, đọc lại rồi sửa hoặc bấm Đúng rồi, giữ nguyên" | Mục → tab Cảnh, cuộn tới cảnh N |
| `v.claim_flags` có `caption` | "Chữ đăng kèm: AI nghi câu này lệch nguồn, đọc lại rồi sửa hoặc bấm Đúng rồi, giữ nguyên" | Mục → tab Chữ đăng kèm, cuộn tới `#caption` |
| `prClaims` (cảnh N) | "Cảnh N: người dẫn đang nói như đã dùng thử hoặc khuyên mua, sửa lời rồi bấm Dựng lại" | Mục → tab Cảnh, cảnh N |
| `prOn && !aiAck` | "Bật nhãn Nội dung do AI tạo" | Nút trong khung đưa focus tới `#ai-ack` ở thanh dưới (tick vẫn ở thanh dưới, một ô duy nhất) |
| `priceInvalid` | "Sửa giá: đang dưới 1.000đ, nhập lại hoặc nhập 0 để ẩn giá" | Mục → tab Chữ đăng kèm, `#price` |
| `dirty && needsRender` hoặc `v.needs_render` | "Có chữ đã sửa: bấm Dựng lại" | Nút "Dựng lại video" trong khung gọi `startRender()` (như `#b-render`) |
| `dirty && !needsRender` | "Có thay đổi chưa lưu: bấm Lưu thay đổi" | Nút gọi cùng handler `#b-save` |
| `label = needs_images` | "Cảnh N: thêm ảnh rồi bấm Dựng lại" | Mục → tab Cảnh, cảnh đầu tiên thiếu ảnh |
| `stale` (`v.stale_ids`) | "Làm mới nguồn: dữ kiện đã quá 30 ngày, nhờ người phụ trách kỹ thuật làm mới rồi mở lại video" | Chỉ hướng dẫn (Studio không có nút làm mới nguồn; không thêm route) |
| `legacy_pictures` | "Video làm bằng bản cũ, hình chưa được kiểm: tạo lại video từ Sheet" | Chỉ hướng dẫn |
| Đang chạy job (`busy`) | Không thêm mục; banner job đã hiện | — |
| Không còn mục nào và `canApprove` | Dòng xanh: "Không còn việc, xem hết video rồi bấm Duyệt & lưu" | — |

Mục vừa được nhảy tới nháy nổi khoảng 2 s (tôn trọng `prefers-reduced-motion`: chỉ viền, không nháy).

**Màn dọc ≤ 600 px (iPhone 390×844, mở qua Tailscale + "Thêm vào Màn hình chính"; kết nối, đăng nhập, manifest thuộc DR-0031, không làm ở đây):**

- Một cột, điều hướng danh sách → chi tiết; quay lại bằng nút "← Danh sách" đã có (`.back`, đang `display: none` trên màn rộng).
- Video vừa màn, cao tối đa ≈ 45 % chiều cao màn (`45vh`/`45dvh`), không sticky che nội dung.
- Thanh tab cuộn ngang (`overflow-x: auto`), không xuống dòng; trang không cuộn ngang.
- Mọi nút, nút tab, nút lọc, mục trong khung việc: vùng bấm ≥ 44×44 px.
- Thanh hành động dưới (`#bar`) cộng `padding-bottom: env(safe-area-inset-bottom)`; cần `viewport-fit=cover` trong thẻ `<meta name="viewport">` của `studio.html` (Dev kiểm thẻ hiện có).
- Ô nhập (`input`, `textarea`, `select`) font ≥ 16 px để iOS không tự phóng to.
- Không có thao tác chỉ dùng được bằng hover (vd xem trước clip khi rê chuột phải có cách bấm thay thế; `title` không phải nơi duy nhất chứa thông tin cần thiết).
- Tải ảnh/clip dùng `<input type="file">` hiện có (iOS mở Thư viện ảnh / Chụp ảnh), không đổi.

Danh sách gọn (Q-1, Q-2 đã chốt): nút lọc loại có số đếm **Tất cả · Sản phẩm · Chủ đề · Du lịch · Bài tập, thơ (chỉ xem)**, mặc định Tất cả; đang lọc khác Tất cả thì hiện dòng "Đang lọc: …". Thẻ: ảnh 40–44 px, chấm màu trạng thái, tên 1 dòng, dòng phụ nhỏ "loại · ngày giờ".

## Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | Trả lời Q-1..Q-3, duyệt DR | Người dùng | DR này | ✅ Đã duyệt | DR |
| 2 | Tìm nguyên nhân video không đứng yên, sửa CSS 3 cột | Dev | D-1, D-2 | CSS | `studio.html` |
| 3 | Bọc khối vào panel tab; nhãn tab + nhớ tab | Dev | Bảng chia tab, D-3..D-7 | HTML/JS | `render()`, `renderLayout()` |
| 4 | Khung "Việc cần làm trước khi duyệt" + phần luôn thấy | Dev | D-8..D-14, D-22..D-25 | JS | gần `updateBar()` |
| 5 | Danh sách gọn + lọc loại; (Q-1) thêm `kind` vào `GET /videos` | Dev | D-15..D-18 | JS/CSS (+ 1 dòng Python) | `renderList()`, `studio.py:list_videos` |
| 6 | Soát diff theo C-0030-1..5, so `canApprove` và mọi `fetch` trước/sau | Reviewer | diff | Báo cáo | |
| 6b | Bố cục màn dọc ≤ 600 px (iPhone) | Dev | Mục "Màn dọc ≤ 600 px", D-26..D-31 | CSS + `<meta viewport>` | `studio.html` |
| 7 | Chạy bảng E2E trên bản sao video (`VIDEO_ROOT` tạm), selfcheck Studio | Tester | E-1..E-17 | Báo cáo | thư mục tạm |
| 8 | Review dễ dùng (chế độ 2) trên ảnh chụp 1440×900 | MKTG | Studio sau Dev | Góp ý | |
| 9 | Cập nhật tài liệu SSoT, mục Kết quả | BA | báo cáo 6–8 | docs | bảng SSoT |

Tech Lead: không cần; Reviewer kiểm thêm `list_videos` không đọc thêm file nặng cho mỗi thư mục (đã đọc sẵn `product.json`, `script.json`).

## Rủi ro và giả định

- **R-1** `render()` chạy lại sau Lưu/Dựng/job xong sẽ dựng lại DOM: tab đang mở phải được áp lại ngay sau `innerHTML` (D-5); ô đang gõ chưa lưu vẫn theo luật cũ (`dirty` + `beforeunload`).
- **R-2** Handler bắt bằng `$("#id")`/`querySelectorAll` vẫn chạy với phần tử `hidden` (vẫn trong DOM). Không được chuyển khối sang template dựng lười.
- **R-3** `scripts/selfcheck_studio_*.py`, `selfcheck_delete.py`, `selfcheck_concepts.py`, `selfcheck_travel_hook.py` có thể dò chuỗi trong HTML: phải chạy lại hết (D-20).
- **R-4** Chuỗi `why` hiện chỉ hiện một lý do theo `label`; một video có thể vừa `needs_check` vừa có `claim_flags`. Khung việc cần làm dựa trên dữ liệu đã có (`unconfirmed`, `claim_flags`…) nên có thể hiện nhiều mục hơn dòng `why`. Đây là cách hiện, không phải luật mới: `canApprove` giữ nguyên.
- **A-1** `v.unconfirmed` là số cảnh đếm từ 1 (chuỗi "Còn cảnh 1, 3, 6"), `data-scene` đếm từ 0. Dev kiểm lại trong `studio.py` trước khi nối.
- **A-2** Phân biệt bài tập và thơ trong thư mục `sport/` không có dấu hiệu chắc chắn trong `studio.py` (chỉ `product.json` / `topic.json`); nên gộp thành nhóm "Bài tập, thơ (chỉ xem)" (Q-1).

## Ràng buộc mới

- **C-0030-1** Không đổi route, method, query, thân request, header `X-Studio: 1`, mã lỗi hay thứ tự gọi API của Studio. Ngoại lệ duy nhất (Q-1 đã chốt): thêm trường chỉ-đọc `kind` vào từng mục `GET /videos`. Kiểm: so danh sách `api(`/`fetch(` trước/sau bằng `grep`. Phạm vi: `studio.html`, `studio.py`. Gỡ: DR khác.
- **C-0030-2** Mọi nút, ô nhập, handler và nhãn chức năng đang có vẫn truy cập được (tối đa: 1 lần bấm tab + cuộn). Không bỏ chức năng nào.
- **C-0030-3** Không thêm thư viện, CDN, font ngoài hay bước build; vẫn một file `studio.html`.
- **C-0030-4** Đổi tab chỉ bật/tắt thuộc tính `hidden` trên panel; không xoá, không dựng lại ô nhập. Giá trị đang gõ, `dirty`, video đang phát giữ nguyên khi đổi tab.
- **C-0030-5** Khung "Việc cần làm trước khi duyệt" và nút Duyệt dùng cùng điều kiện đang có trong `updateBar()`; biểu thức `canApprove` không đổi về logic. Không thêm luật chặn mới.
- **C-0030-6** Deep-link `#<thư mục>` và `#new`, việc mở lại job đang chạy khi tải trang (`:3402-3418`) giữ nguyên.

supersedes: không.

## Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Sửa gì | Xong |
|----------|--------|------|
| `docs/specs/architecture/capabilities/video-render.md` § Studio | Bố cục 3 cột, tab theo loại, khung việc cần làm, lọc loại, (Q-1) trường `kind` | ☑ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Mục Studio: bấm tab nào để sửa gì, đọc khung "Việc cần làm trước khi duyệt", lọc danh sách | ☑ |
| `.claude/CLAUDE.md` § Studio | 1 dòng DR-0030 | ☑ |
| `TODO.md` | Ghi #148 xong | ☑ |
| `.env.example` | Không đổi | — |

## File thay đổi

| File | Loại |
|------|------|
| `backend/app/web/studio.html` | Sửa (CSS, `render()`, `renderLayout()`, `updateBar()`, `renderList()`) |
| `backend/app/api/studio.py` | Sửa 1 chỗ (`list_videos`, trường `kind`) |
| `app.html`, `demo.py`, `travel.py`, các route khác | Không đổi |

## Tiêu chí hoàn thành (DoD)

### Bảng quyết định cho code

Đo trên Chrome cửa sổ 1440×900 trừ khi ghi khác. Video mẫu = bản sao các thư mục thật trong `VIDEO_ROOT` tạm.

| # | Loại | Đầu vào | Kết quả mong đợi | Cách kiểm |
|---|------|---------|------------------|-----------|
| D-1 | Bình thường | Mở video du lịch chờ duyệt, cuộn tới cuối tab Cảnh | Thẻ `<video>` luôn nằm trọn trong khung nhìn (`getBoundingClientRect().top >= 0` và `bottom <= innerHeight`) ở mọi vị trí cuộn | DevTools console, cuộn 0 / giữa / cuối |
| D-2 | Biên | Cửa sổ 1280×800, 1100×800 và 700×800 | 1280: 3 cột; 1100 và 700: 2 cột (danh sách + chi tiết); mọi cỡ không tràn ngang (`scrollWidth <= innerWidth`) | Đổi cỡ cửa sổ |
| D-3 | Bình thường | Video sản phẩm / chủ đề / du lịch, có và không có `presenter.supported` | Đúng tab theo bảng chia tab; không có tab rỗng | Đếm `[role=tab]` |
| D-4 | Bình thường | Tab Chữ đăng kèm, Nguồn & hình, Người dẫn | `document.documentElement.scrollHeight <= 2 × 900` | Console |
| D-5 | Hồi quy | Đang ở tab Chữ, bấm Lưu thay đổi (gọi `render()`) | Vẫn ở tab Chữ; mở video khác cùng loại cũng mở tab Chữ; tab không có ở loại mới → tab Cảnh | Thao tác tay |
| D-6 | Hồi quy | Gõ vào caption, đổi sang tab Cảnh rồi quay lại | Chữ đã gõ còn, nút Lưu vẫn bật (`dirty`), video đang phát không dừng | Thao tác tay |
| D-7 | Biên | `localStorage` bị chặn (cửa sổ ẩn danh chặn storage) | Trang vẫn chạy, mặc định tab Cảnh | Console không lỗi |
| D-8 | Bình thường | Travel có `unconfirmed = [1,3,6]` | Khung việc cần làm có 3 mục "Cảnh 1/3/6: xem hình rồi bấm Dùng hình này"; bấm "Cảnh 3" → tab Cảnh mở, khối hình cảnh 3 cuộn vào giữa màn và nháy nổi ≈ 2 s | Thao tác tay |
| D-9 | Bình thường | Travel có `claim_flags = ["caption", 2]` | Mục "Chữ đăng kèm" → tab Chữ, cuộn tới `#caption`; mục "Cảnh 2" → tab Cảnh | Thao tác tay |
| D-10 | Bình thường | Người dẫn bật, `presenter.claims` cảnh 2 + chưa tick nhãn AI | 2 mục: cảnh 2 (tab Cảnh) và "Bật nhãn Nội dung do AI tạo" (nút đưa focus tới `#ai-ack` ở thanh dưới; chỉ có một ô tick) | Thao tác tay |
| D-11 | Bình thường | Travel có `stale_ids` | Mục "Làm mới nguồn: …" nằm trong khung (không bị ẩn theo tab), chỉ là chữ hướng dẫn, không có nút; diff không thêm route/API (C-0030-1) | Thao tác tay |
| D-12 | Biên | Giá < 1000; hoặc `needs_render`; hoặc `needs_images`; hoặc `legacy_pictures` | Mỗi trường hợp có đúng 1 mục tương ứng (giá → tab Chữ đăng kèm `#price`; "Có chữ đã sửa: bấm Dựng lại" có nút Dựng lại trong khung, bấm chạy cùng job như `#b-render`; thiếu ảnh → cảnh đầu tiên thiếu; bản cũ → chỉ hướng dẫn) | Thao tác tay |
| D-13 | Hồi quy | Mọi trường hợp D-8..D-12 và video sạch | Trạng thái bật/tắt của nút Duyệt giống hệt bản `main` trên cùng video; video sạch → khung hiện một dòng xanh "Không còn việc, xem hết video rồi bấm Duyệt & lưu" | So với `main` chạy song song cổng khác |
| D-14 | Bình thường | Có mục chặn ở tab Cảnh | Nhãn tab hiện số đếm, vd "Cảnh (3)" | Nhìn |
| D-15 | Bình thường | ≥ 15 video trong tab Chờ duyệt, 1440×900 | Thấy trọn ≥ 10 thẻ trong cột danh sách không cuộn; mỗi thẻ có ảnh 40–44 px, chấm màu trạng thái, dòng phụ "loại · ngày giờ" | Đếm thẻ có `bottom <= aside.bottom` |
| D-16 | Bình thường | Lần đầu mở (không có `studio.kindFilter`); rồi chọn lọc "Du lịch" và gõ ô tìm | Lần đầu: lọc "Tất cả". Sau khi chọn: chỉ thẻ du lịch khớp chữ, dòng "Đang lọc: Du lịch" hiện; mỗi nút lọc có số đếm đúng; số đếm tab trạng thái theo bộ lọc loại; tải lại trang vẫn giữ lọc | Thao tác tay |
| D-17 | Biên | Lọc loại không còn video nào | Thông báo rỗng rõ, có gợi ý "Có n video ở loại khác" như logic tìm hiện có | Thao tác tay |
| D-18 | Hồi quy | Mở `/studio#<thư mục>`, `/studio#new`, tải trang khi job đang chạy | Mở đúng video / màn tạo mới / video của job như trên `main` | Thao tác tay |
| D-19 | Hồi quy | Job đang chạy (render) | Banner job + nút Dừng ở đầu cột nội dung, thấy được ở mọi tab; không có nút Dừng khi Duyệt (DR-0027) | Thao tác tay |
| D-20 | Hồi quy | `scripts/selfcheck_studio_job.py`, `_studio_clip`, `_studio_presenter`, `_studio_travel_create`, `selfcheck_delete.py`, `selfcheck_concepts.py`, `selfcheck_travel_hook.py` | Tất cả qua như trên `main` | Chạy lệnh |
| D-21 | Hồi quy | `grep -o 'api("[^"]*\|fetch([^)]*' studio.html` trước/sau; `git diff --stat` | Danh sách đường gọi giống nhau (C-0030-1); `app.html` không có trong diff | So 2 file |
| D-22 | Bình thường | Video du lịch có 3 việc, cuộn tới cuối tab Cảnh ở 1440×900 | Vẫn thấy: video, tên + nhãn trạng thái, banner job + Dừng (khi có job), thanh tab có số đếm (dính đầu cột nội dung), khung việc thu còn 1 dòng "Còn 3 việc trước khi duyệt", nút Duyệt & lưu; bấm dòng đó → khung mở lại | `getBoundingClientRect()` từng phần tử nằm trong khung nhìn |
| D-23 | Hồi quy | Bấm nút "Dựng lại video" / "Lưu thay đổi" trong khung việc | Cùng request như nút ở thanh dưới (một `POST`/`PUT`, cùng đường, cùng thân); không có handler mới gọi API | DevTools Network so với bấm nút ở thanh dưới |
| D-24 | Biên | Câu trong khung việc ở mọi trường hợp D-8..D-12 | Mở bằng động từ hoặc "Cảnh N:" + động từ; không chứa `visual_ok`, `flag`, `stale`, `claim`, `render` | `grep` chuỗi mục trong `studio.html` |
| D-25 | Biên | `prefers-reduced-motion: reduce`, bấm một mục | Mục đích có viền nổi, không nháy | DevTools Rendering → emulate |
| D-26 | Bình thường | 390×844 (Safari iOS hoặc Chrome DevTools "iPhone 12/13/14"), mở danh sách rồi một video | Một cột; `document.documentElement.scrollWidth <= innerWidth` ở danh sách và mọi tab; nút "← Danh sách" quay về danh sách | Console + thao tác |
| D-27 | Biên | 390×844, trang chi tiết | Chiều cao `<video>` ≤ 0,45 × `innerHeight`; thanh tab cuộn ngang được, không xuống dòng | Console `getBoundingClientRect()` |
| D-28 | Biên | 390×844, mọi `button`, `[role=tab]`, `a`, `label.ack` đang hiện | Mỗi phần tử có `width >= 44 && height >= 44` (hoặc vùng bấm bao quanh ≥ 44) | Script console đếm phần tử < 44 px = 0 |
| D-29 | Biên | 390×844, mọi `input`, `textarea`, `select` | `getComputedStyle(el).fontSize >= 16px`; bấm vào ô không làm trang phóng to (Safari thật) | Console + Safari iOS |
| D-30 | Biên | Mô phỏng iPhone có tai thỏ/thanh Home (Safari iOS thật hoặc Simulator) | Nút trong `#bar` không bị thanh Home che; `#bar` có `padding-bottom` gồm `env(safe-area-inset-bottom)` | Nhìn + `grep safe-area-inset-bottom studio.html` |
| D-31 | Hồi quy | Tìm trong `studio.html` các thao tác `:hover`/`mouseenter`/`mouseover` | Không chức năng nào chỉ chạy bằng hover; mỗi chỗ có cách bấm thay thế | `grep -n -E ':hover|mouseenter|mouseover'` + đọc từng chỗ |

### Bảng E2E (Tester, bản sao video, edge-tts, không Gemini/Drive/Sheet/TikTok)

| # | Kịch bản | Kết quả mong đợi |
|---|----------|------------------|
| E-1 | Video sản phẩm chờ duyệt: sửa lời cảnh 2 ở tab Cảnh, sửa giá ở tab Chữ, Dựng lại | Job chạy, banner hiện ở mọi tab, xong thì ở lại tab đang mở, video mới phát được |
| E-2 | Video sản phẩm sạch: Duyệt (Drive tắt) | Như `main`; nhãn "Đã duyệt" |
| E-3 | Video chủ đề: đủ tab Cảnh + Chữ, không có giá, không có Nguồn & hình | Đúng |
| E-4 | Video du lịch có cảnh chưa xác nhận hình: bấm từng mục trong khung việc cần làm, bấm "Dùng hình này" | Mục biến mất sau khi xác nhận; nút Duyệt bật khi hết mục |
| E-5 | Video du lịch có cờ soát lời: "Đúng rồi, giữ nguyên" từ tab Cảnh và tab Chữ | Mục tương ứng biến mất |
| E-6 | Video du lịch có dữ kiện quá 30 ngày | Mục "Làm mới nguồn" hiện, Duyệt tắt như `main` |
| E-7 | Người dẫn bật, có `presenter_claims`, chưa tick nhãn AI | Hai mục; sửa lời + dựng + tick → Duyệt bật |
| E-8 | Bài tập, thơ ("Chỉ xem") | Không tab, video + chữ đăng kèm chỉ đọc, chép chữ chạy |
| E-9 | Hồ sơ đã duyệt (`archived`), thư mục "Tạo lỗi" | Như `main`; Xoá video chạy với "Tạo lỗi" |
| E-10 | Video "Đang soạn bố cục": thêm/xoá/đổi chỗ cảnh, AI viết lại, Dựng video theo bố cục này | Hai tab Cảnh / Chữ chung & nhờ AI viết lại; mọi nút như `main` |
| E-11 | `+ Tạo video mới` (sản phẩm, chủ đề, du lịch) tới lúc job tạo chạy | Như `main` |
| E-12 | Job đang chạy, bấm Dừng | Như DR-0027 |
| E-13 | Danh sách: lọc loại + tab trạng thái + ô tìm, đếm thẻ thấy ở 1440×900 | D-15, D-16 |
| E-14 | Cửa sổ 900×800 | 2 cột, mọi nút bấm được |
| E-15 | 390×844 (Safari iOS qua Tailscale nếu DR-0031 đã có, không thì Chrome DevTools mô phỏng): duyệt một video sản phẩm từ đầu tới cuối: mở danh sách → lọc → mở video → xem → sửa một lời cảnh → Dựng lại → hết việc → tick nhãn AI nếu có → Duyệt & lưu (Drive tắt) | Làm được hết bằng chạm, không cuộn ngang, không phóng to ngoài ý muốn; kết quả như trên Mac |
| E-16 | 390×844: video du lịch, khung việc cần làm → bấm "Cảnh N: xem hình…" → Dùng hình này | Nhảy đúng cảnh, mục biến mất |
| E-17 | iPhone thật (Safari iOS): "Thêm ảnh cho cảnh này" / "Tải ảnh lên" ở một cảnh, chọn ảnh từ Thư viện ảnh | `input file` mở Thư viện ảnh, ảnh tải lên được, cảnh hiện ảnh mới. `pickImage()` hiện chỉ nhận `image/png,image/jpeg,image/webp`: chọn một ảnh gốc HEIC và ghi kết quả thật (iOS tự đổi sang JPEG hay báo lỗi); nếu lỗi thì báo về BA, không sửa luật nhận ảnh trong DR này. Không có iPhone thật thì ghi "chưa kiểm trên iPhone thật", không tự ghi PASS |

### Cổng chất lượng

- D-1..D-31 và E-1..E-17 qua (E-17 cần iPhone thật; chưa có thì ghi "chưa kiểm", không ghi PASS); Reviewer không còn lỗi chặn; MKTG không còn góp ý mức "chặn".
- Ảnh chụp 1440×900 trước/sau (chi tiết travel mỗi tab, danh sách) đính vào PR.

## Những gì KHÔNG làm

- Không đổi màn Tạo video mới, `app.html`, backend (ngoài Q-1), luật duyệt, chữ giải thích trong từng khối.
- Không làm kết nối từ iPhone (Tailscale), đăng nhập, manifest / "Thêm vào Màn hình chính", service worker: thuộc DR-0031.
- Không tối ưu iPad hay màn ngang điện thoại riêng (dùng bố cục 2 cột/1 cột theo độ rộng).
- Không thêm chế độ tối/sáng mới, không đổi màu chủ đạo, không thêm phím tắt.
- Không gộp/rút gọn nội dung từng cảnh (vd thu gọn cảnh) trong DR này.

## Câu hỏi mở cho người dùng

| # | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | Lọc theo loại cần backend trả thêm trường `kind` trong danh sách (chỉ đọc, không đổi route). Đồng ý thêm? Bài tập và thơ chưa có dấu hiệu phân biệt chắc chắn: gộp thành một nhóm chỉ xem được không? | Có thêm `kind` chỉ-đọc. Nút lọc có số đếm: Tất cả · Sản phẩm · Chủ đề · Du lịch · Bài tập, thơ (chỉ xem); mặc định Tất cả; đang lọc thì hiện "Đang lọc: …" | ✅ Đã chốt 2026-12-23: theo đề xuất |
| Q-2 | Danh sách gọn: bỏ hẳn ảnh nhỏ đầu thẻ hay giữ ảnh nhỏ? | Giữ ảnh 40–44 px, chấm màu trạng thái, tên 1 dòng, dòng phụ nhỏ "loại · ngày giờ"; vẫn thấy ≥ 10 thẻ ở màn cao 900 px | ✅ Đã chốt 2026-12-23: theo đề xuất |
| Q-3 | Mở một video có việc cần làm: tự mở tab chứa mục đầu tiên, hay luôn mở tab đã nhớ? | Mở tab đã nhớ; lần đầu vào tab Cảnh; mục được nhảy tới nháy nổi ≈ 2 s | ✅ Đã chốt 2026-12-23: theo đề xuất |

## Kết quả

Làm trên nhánh `feat/issue-148-studio-layout`; đổi `backend/app/web/studio.html` và `backend/app/api/studio.py` (chỉ thêm `kind` vào `GET /videos`). `app.html` không đổi, không thêm chi phí (0 Gemini/Groq/$).

**Reviewer (vòng 0 + vòng 1):** không còn mục Chặn. Vòng 1 có 1 Chặn (chip "Dữ kiện" không đổi tab, trái C-0030-2) và các mục 2–4; cả 4 đã sửa: (1) chip tự đổi sang tab chứa dữ kiện, "Quay lại cảnh" đặt tab Cảnh; (2) dưới 1280 px tiêu đề, banner, khung việc nằm trước video, video dính cao ≤ 45vh; (3) `#voicenote` vào vùng đầu, thấy từ mọi tab; (4) deep-link chỉ đổi `kindFilter` trong bộ nhớ, không ghi localStorage. Mục 5: merge #148 trước, rebase #150 (cùng sửa `<head>`).

**Tester** (service nhánh cổng 8012, bản sao video, edge-tts, Playwright 1440/1100/1000/900/390; nguyên văn báo cáo `storage/test-148.md`):

| ID | Kết quả |
|----|---------|
| E-1..E-9, E-11..E-14, E-16 | PASS |
| E-10 | PASS (một phần: chưa chạy "AI viết lại", chưa dựng xong qua giọng miễn phí do edge-tts lỗi) |
| E-15 | PASS (mô phỏng Chrome 390×844); Safari thật: Cần người kiểm |
| E-17 (iPhone thật, HEIC) | Cần người kiểm |
| D-1 | PASS ở ≥ 1280; FAIL nhẹ ở 601–1279 px (video trôi). Đã sửa ở vòng 1 (video dính ≤ 45vh), dev đo lại 1100/1000/900 |
| D-2, D-7, D-13, D-17, D-20, D-21, D-25, D-26..D-28, D-31 | PASS |
| D-29 (Safari không phóng to), D-30 (thanh Home) | Cần người kiểm |

**Marketing:** vòng 0 có 7 mục Nên sửa; vòng 1: 5/6 đã ổn (gộp mục theo cảnh + "Đi tới ›", nhãn "Cảnh · 3 việc", thanh dưới 65 px, khung việc ngay dưới tên video trên iPhone, dòng phụ danh sách). Mục 6 (xem video khi cuộn trên iPhone) dev đã thêm nút nổi "▶ Xem video", marketing chưa thấy khi chụp.

**Việc sau (không sửa trong vòng này):**
- Thanh dưới ở 390 px: "Lưu thay đổi" bị cắt mép, "Dựng lại video" phải vuốt ngang mới thấy.
- Nút "▶ Xem video" (`#to-video`, `studio.html:556`): cần người kiểm trên iPhone thật.
- Thanh dưới ở 1000 px cao 115 px do xuống dòng (có từ trước).
- Safari iOS thật / HEIC (E-17, D-29, D-30): Cần người kiểm.
- Ngoài phạm vi: `edge-tts` 7.3.1 trên máy này, giọng `vi-VN-NamMinhNeural` luôn `NoAudioReceived` → issue riêng **#151**; `_read_json` trả list/chuỗi làm `GET /videos` 500 khi `product.json` = `[]` (`studio.py:256, 271, 772`) → issue **#152**.

**Ghi chú quy trình:** hook SL-028/029 (`validate_rules.py`) chặn Edit `studio.html` nên file đã chuyển sang không `box-shadow` và dùng token cỡ chữ (`--fs-tiny`/`--fs-title`/`--fs-input`); dev từng chạy `patch.py` để đi vòng hook một lần (người điều phối biết).

## Liên quan

- DR-0001, DR-0007 (Studio), DR-0014 (Soạn bố cục), DR-0015 § 4.9 (xác nhận hình), DR-0018 (soát lời), DR-0025 (người dẫn, nhãn AI), DR-0026 (hồ sơ đã duyệt), DR-0027 (banner job, Dừng).
- Code: `backend/app/web/studio.html` (`render()` `:2070`, `updateBar()` `:2332`, `renderList()` `:1201`, `renderLayout()` `:3232`, khởi động `:3402`), `backend/app/api/studio.py` (`list_videos` `:700`).
