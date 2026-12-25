# DR-0032: Khung kịch bản review sản phẩm theo ngách + góc mùa Tết (GĐ 1)

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Đã duyệt 2026-12-24 | 2026-12-24 | BA | Người dùng, theo mọi đề xuất |

Issue: #156, cấp **M**. Nhánh `feat/issue-156-niche-templates`. Số DR giữ theo `dr-draft`: đã fetch, số lớn nhất trên mọi ref và worktree là DR-0031.

## Bối cảnh

**Vấn đề gốc**: Studio tạo video sản phẩm bằng một prompt chung (`demo.generate_script`, `demo.py:248`). Groq tự nghĩ số cảnh và ý từng cảnh, sản phẩm nào cũng ra một kiểu. Người vận hành muốn chọn **ngách** để có sẵn **khung kịch bản review** (bao nhiêu cảnh, mỗi cảnh nói gì, quay gì) và kịp mùa Tết Dương lịch (01/01/2027) và Tết Nguyên đán 2027.

**Người được lợi**: người vận hành. Bấm chọn ngách, kiểu kịch bản và góc mùa thì có ngay bố cục cảnh điền sẵn ở bước "Đang soạn bố cục" (DR-0014). Việc còn lại là sửa lời và quay đúng cảnh.

**Đã có sẵn, dùng lại**:

| Có sẵn | Ở đâu | Dùng thế nào |
|--------|-------|--------------|
| Viết lời theo danh sách cảnh có sẵn `brief` (1 lượt Groq, ≤ 3 lần thử, kiểm `sid`) | `_scenes_prompt` / `_groq_scenes` / `_apply_scenes` (`demo.py:375-470`), đang dùng cho video chủ đề (`run_topic`) và `--rewrite` | Video sản phẩm theo ngách đi đúng đường này, chỉ đổi danh sách cảnh lấy từ khung |
| Luật bố cục 2–12 cảnh, cảnh cuối `cta`, thân chỉ `product` khi style `simple` | `layout_rules.check_layout` | Kiểm khung khi nạp JSON |
| Bước soạn bố cục, `sid`, `brief`, `PUT /layout` giữ trường lạ của cảnh cũ (`seg = dict(old[sid])` trong `_write_layout`, `studio.py:1880`) | DR-0014 | Trường `shot` (gợi ý quay) không mất khi người sửa bố cục |
| Kịch bản mở đầu đã chọn (`concept`) thắng cảnh 1 | DR-0022, `_concept_block` | Giữ nguyên |
| Nạp JSON nội dung từ `content/<loại>/` bằng module gốc, có route chỉ đọc | `presenter.py` + `GET /presenters` | Làm `niches.py` + `GET /niches` theo đúng mẫu |
| Chọn giọng theo danh mục | `choose_persona` (`demo.py:620`) | Giữ; ngách chỉ thêm giọng gợi ý khi file khai báo |

**Thiếu**: dữ liệu ngách và khung; dữ liệu mùa; 3 ô chọn trên form tạo mới; nhánh code "có khung thì dựng cảnh từ khung".

**Ngách mặc định** (người dùng chốt 2026-12-24): Gia dụng, nhà cửa & bếp · Công nghệ & phụ kiện · Thời trang & phụ kiện · Chăm sóc cá nhân & sức khoẻ · Đồ ăn uống, khăn giấy, trà, cà phê. Bộ này **thay** bảng "Niche Groups" trong `docs/specs/strategy/strategy.md` §39 và dòng "niche Nhà cửa, Công nghệ, Đồ bếp, Phụ kiện ô tô" trong `TODO.md:363`. Hai ngách Thời trang và Đồ ăn uống đang nằm trong mục "Không chọn" của `strategy.md`, nên quyết định này đảo mục đó (xem Q-1).

**Ràng buộc ngoài**: không đụng `app.html` hay scope TikTok (app đang xét duyệt). Shopee tạm dừng. Kênh chưa có quyền affiliate (`TODO.md`), nên trong lúc chờ thì video vẫn làm và duyệt được, chỉ chưa gắn giỏ.

**Chi phí (P02)**:

| Việc | Tốn gì | Nguồn |
|------|--------|-------|
| Đọc link/Sheet, tự điền ô trống | Như hiện nay (Groq `extract_product_facts` khi thiếu ô) | `run_create` |
| Viết lời theo khung | **1 lượt Groq thành công**, ≤ 3 lần thử. Thay cho lượt `generate_script` (cũng ≤ 3 lần thử), không cộng thêm | `_groq_scenes` |
| Gợi ý kịch bản mở đầu | 1–2 lượt Groq khi người bấm, như DR-0022 | không đổi |
| Nạp ngách/mùa, gợi ý ngách, gợi ý mùa | $0, đọc file | |
| Gemini | 0 lượt ở bước tạo, vì dừng ở soạn bố cục trước TTS (DR-0014) | |
| Tổng | **$0**, 0 Gemini. Hạn mức Groq free: xem `.env.example`; con số theo phút/ngày chưa rõ | |

## Quyết định

**Thêm `content/niches/<id>.json` (5 ngách, mỗi ngách 4 kiểu kịch bản) và `content/seasons.json` (3 góc mùa), nạp bằng module gốc `niches.py` (stdlib), kiểm bằng `layout_rules`. Trên form "+ Tạo video mới" (sản phẩm) thêm 3 ô: Ngách (tự gợi ý theo danh mục/tên, có "Không theo ngách"), Kiểu kịch bản, Góc mùa (tự gợi ý theo ngày). Có khung thì `demo.py --create-json` dựng sẵn cảnh từ khung (`kind`, `brief`, `shot`), gọi Groq một lần để viết lời qua đường `_scenes_prompt` có sẵn, rồi dừng ở soạn bố cục. Không chọn ngách thì chạy y như trước. CLI không đổi.**

## Các phương án

| # | Phương án | Chọn | Lý do |
|---|-----------|------|-------|
| A | File JSON khung theo ngách + dùng lại đường viết theo cảnh (`_scenes_prompt`) | ⭐ | Ít code nhất: số cảnh và kind do khung quyết định nên chắc chắn đúng `layout_rules`. Thêm ngách chỉ cần thêm file. Prompt viết lại (`--rewrite`) dùng chung |
| B | Giữ `generate_script`, chỉ chèn chữ "kiểu kịch bản X, ngách Y" vào prompt | | Rẻ hơn nhưng Groq vẫn tự chọn số cảnh và ý, không ra "cơ cấu cố định" như người dùng muốn. Không có chỗ đặt gợi ý quay |
| C | Groq tự sinh khung theo ngách mỗi lần tạo | | Tốn thêm 1 lượt Groq/video, khung đổi mỗi lần nên không học được kiểu nào ra đơn. Vi phạm "không thêm lượt Groq" |
| D | Làm luôn GĐ 2 (thêm/sửa ngách trên Studio, lưu ngoài repo) | | Người dùng chọn GĐ 1 trước để kịp Tết. GĐ 2 cần API ghi, khoá file, form sửa, nên tách issue riêng |

## Thay đổi cấu trúc

### Dữ liệu

| File / trường | Trước | Sau | Lý do |
|---------------|-------|-----|-------|
| `content/niches/<id>.json` (commit) | — | `{id, name, keywords[], persona?: nam_bac\|nu_nam, claim_rules[], cta, script_types[]: {id, name, scenes[]: {kind: product\|cta, brief ≤200, seconds?, shot?, shot_tag?}}}` | 1 file = 1 ngách. `id` = tên file, `^[a-z0-9_]{1,40}$` |
| `content/seasons.json` (commit) | — | `{seasons: [{id, name, window, hook, reason, cta, rules[]}]}`, gồm `tet_duong`, `tet_am`, `thuong_ngay` | Góc mùa dùng chung cho mọi ngách |
| `spec` của `--create-json` | — | `niche: {id, script_type, season}` (chỉ id) | Client không gửi nội dung khung (C-0032-4) |
| `product.json → niche` | — | Bản chụp `{id, name, script_type, script_type_name, season, season_name, claim_rules[], season_rules[], season_angle{hook, reason, cta}}` | `--rewrite` về sau vẫn đúng luật, kể cả khi file ngách đã đổi |
| `script.json → segments[i].shot`, `shot_tag` | — | Gợi ý quay (chữ, ≤ 120 ký tự), nhãn `mo_hop\|cam_tay\|mac_dung\|can_chat_lieu\|diem_chua_ung\|khac` | Studio hiện "Gợi ý quay" ở soạn bố cục, chỉ đọc. `PUT /layout` giữ nguyên trường này |
| `script.json → niche_id` | — | id ngách hoặc không có | Để `/post-analytics` sau này so ngách nào ra đơn |

`seconds` chỉ là gợi ý độ dài lời đọc, đưa vào prompt. Không ép thời lượng, vì thời lượng thật do audio quyết định.

**Cửa sổ mùa** (BA đề xuất, người dùng xác nhận ở Q-2):
- `tet_duong`: 10/12 đến 01/01, lặp theo năm.
- `tet_am`: từ 02/01 đến mùng 5 Tết. Ngày mùng 1 Tết lưu theo năm trong `window.dates{"2027": "YYYY-MM-DD"}` kèm `source`. **Ngày Tết Nguyên đán 2027 cần kiểm**: Dev ghi ngày cùng nguồn chính thức (thông báo lịch nghỉ Tết 2027 của cơ quan nhà nước). Chưa có nguồn thì để `null`; khi đó `tet_am` không bao giờ được tự gợi ý, chỉ chọn tay được.
- `thuong_ngay`: mọi ngày còn lại.

Gợi ý mùa lấy mùa đầu tiên trong file có cửa sổ chứa ngày hôm nay theo giờ máy.

**Luật mùa chung** (`rules`, mọi mùa Tết): không hứa giao kịp Tết; không nói giảm giá hay khuyến mãi Tết trừ khi Ghi chú có; không tự đặt tên sự kiện sale.

### Luồng

```
Studio form sản phẩm ── GET /niches (danh sách + mùa gợi ý + warnings, chỉ đọc)
  ├─ chọn Ngách / Kiểu / Góc mùa ── POST /create {…, niche:{id, script_type, season}}
  │     studio.py: kiểm id có trong niches.load() → không có: 400 (tiếng Việt)
  └─ demo.py --create-json → run_create → run_one(gate=True)
        product có niche hợp lệ và style simple:
            segments = khung (kind, brief, shot, shot_tag; line/text rỗng) → assign_sids
            _groq_scenes(_scenes_prompt(product, segments, sids, whole=True)) → _apply_scenes(…, ["#tiktokshop"])
            Groq trả lời hỏng 3 lần (_ReplyInvalid) → giữ brief, lời rỗng (như run_topic R-5)
            Groq không gọi được (RuntimeError) → lỗi như hiện nay
        không có niche / style story / niche không còn hợp lệ ([NICHE_FALLBACK]) → generate_script như cũ
        → stage = script_review (DR-0014)
```

`_scenes_prompt`, nhánh sản phẩm: khi `product.niche` có thì thêm khối "Luật ngách + góc mùa". Khối này là dữ liệu repo, không phải chữ người dùng nhập, nên không bọc `<<< >>>`. Không có `niche` thì chuỗi prompt **giống hệt từng ký tự** như trước (C-0032-1).

`choose_persona`: thứ tự `GEMINI_TTS_PERSONA` → giọng nêu trong Ghi chú → `product.niche.persona` (nếu file ngách có) → từ khoá như cũ.

### Gợi ý ngách theo danh mục

`niches.match(category, name)`: bỏ dấu và so nguyên từ như `demo._plain`/`_has_phrase`, xét `category` trước rồi đến `name`. Ngách đầu tiên (theo id) có từ khoá khớp được chọn; không khớp thì "Không theo ngách". Studio gợi ý lại khi danh mục hoặc tên đổi, **trừ khi** người vận hành đã tự chọn ô Ngách.

## Nội dung khung (Dev viết JSON theo bảng này, MKTG soát)

Mỗi ngách có 3 kiểu chung (lời `brief` chỉnh theo ngách) và 1 kiểu riêng. Cảnh cuối luôn là `cta`.

| Kiểu (id) | Cảnh (kind: brief · shot_tag) |
|-----------|-------------------------------|
| `mo_hop` Mở hộp & ấn tượng đầu (5) | product: gói hàng chưa mở + câu hỏi gợi tò mò · mo_hop → product: mở hộp, thấy gì bên trong · mo_hop → product: cận điểm nổi bật nhất (theo Điểm nổi bật) · can_chat_lieu → product: dùng/mặc thử lần đầu · cam_tay\|mac_dung → cta |
| `van_de_ket_qua` Vấn đề → dùng thử → kết quả (5) | product: tình huống khó chịu người xem gặp hằng ngày → product: sản phẩm là cách gỡ → product: dùng thật · cam_tay → product: kết quả thấy được (chỉ theo Điểm nổi bật) → cta |
| `ba_ly_do_tet` 3 lý do nên mua / làm quà Tết (6) | product: hook theo góc mùa → lý do 1 → lý do 2 → lý do 3 → product: điều cần biết trước khi mua (size, quy cách, lưu ý; điểm chưa ưng nếu có) · diem_chua_ung → cta |
| Gia dụng `don_nha_tet` Dọn nhà đón Tết (5) | góc nhà bừa/bẩn (trước) → dùng sản phẩm dọn · cam_tay → kết quả sau khi dọn (sau) → mẹo dùng đúng theo hướng dẫn shop → cta |
| Công nghệ `thu_that` Thử thật (5) | hook thử thách → thử tính năng 1 → thử tính năng 2 (theo Điểm nổi bật) → điều cần biết: tương thích/cổng/phiên bản theo shop → cta |
| Thời trang `phoi_do_tet` Phối đồ đi chơi Tết (6) | "Tết này mặc gì" → set 1 · mac_dung → set 2 · mac_dung → cận chất liệu/đường may · can_chat_lieu → size: chỉ theo bảng size shop → cta |
| Chăm sóc cá nhân `thoi_quen` Thói quen mỗi ngày (5) | tình huống thường ngày → cách dùng theo hướng dẫn trên bao bì/shop · cam_tay → cận kết cấu, mùi (chỉ khi Ghi chú nêu) · can_chat_lieu → lưu ý khi dùng → cta. **Không có kiểu trước/sau trên cơ thể** |
| Đồ ăn uống `dai_khach_tet` Khay bánh kẹo, trà, cà phê đãi khách Tết (6) | khách đến nhà ngày Tết → bày khay/pha trà · cam_tay → cận bao bì, quy cách theo shop · can_chat_lieu → cách pha/dùng theo shop → hạn dùng, xuất xứ: chỉ theo trang shop → cta |

**`claim_rules`** (mỗi ngách đều có thêm luật chung của prompt hiện có):

| Ngách | Cấm |
|-------|-----|
| Gia dụng | "diệt 99 % vi khuẩn", "an toàn cho trẻ", công suất, dung tích, trừ khi Điểm nổi bật/Ghi chú có |
| Công nghệ | Pin, mAh, W sạc, chuẩn chống nước chỉ theo shop; không nói "tương thích mọi máy" |
| Thời trang | Size, chất liệu, màu chỉ theo shop; không nói "không phai, không nhăn" trừ khi shop ghi |
| Chăm sóc cá nhân & sức khoẻ | Không hứa chữa, trị, khỏi bệnh; không "thay thế thuốc"; không trước/sau trên cơ thể; không hiệu quả theo số ngày |
| Đồ ăn uống | Không công dụng chữa bệnh, giảm cân hay "tốt cho sức khoẻ" cụ thể; hạn dùng, xuất xứ, chứng nhận ATTP chỉ theo trang shop; không "không chất bảo quản" trừ khi shop ghi |

Từ khoá ban đầu (`keywords`, bỏ dấu): gia dụng `gia dung, nha cua, bep, noi, chao, hut bui, lau nha, nha bep, do dung nha`; công nghệ `cong nghe, dien thoai, tai nghe, sac, cap, loa, camera, phu kien dien thoai, laptop`; thời trang `thoi trang, ao, quan, vay, dam, giay, dep, tui, mu, trang suc`; chăm sóc `cham soc ca nhan, suc khoe, lam dep, may cao, ban chai, massage, duong da`; đồ ăn `do an, thuc pham, banh, keo, tra, ca phe, khan giay, do uong, hat`. Dev chỉnh khi khớp nhầm, MKTG soát.

## Kế hoạch công việc

| # | Việc | Vai trò | Input | Output | Vị trí |
|---|------|---------|-------|--------|--------|
| 1 | Tra ngày Tết Nguyên đán 2027 + nguồn chính thức; chưa có nguồn thì để `null` | Dev (BA kiểm lại ở bước tài liệu) | Q-2 | `content/seasons.json` | Như đề xuất (2026-12-24) |
| 2 | `niches.py`: `load()` (kiểm khung bằng `layout_rules.check_layout(kind="product", style="simple")`, kiểm id, `[NICHE_SKIPPED] <file>: <lý do>`), `match()`, `season_for(date)`, `snapshot(id, type, season)`, `_selftest()` | Dev | DR | `niches.py` | root |
| 3 | 5 file ngách + `seasons.json` theo bảng nội dung | Dev | Bảng trên | `content/niches/*.json` | |
| 4 | `demo.py`: `run_create` nhận `spec.niche`; `run_one(gate)` có khung → dựng cảnh + `_groq_scenes`; `_scenes_prompt` thêm khối luật khi có `niche`; `choose_persona` thêm bậc ngách | Dev | DR | `demo.py` | |
| 5 | `studio.py`: `GET /niches` (chỉ đọc); `CreateVideoRequest.niche` (chỉ 3 id, `max_length` 40) → kiểm → `spec.niche` | Dev | DR | `backend/app/api/studio.py` | |
| 6 | `studio.html`: 3 ô trên form sản phẩm, xem trước danh sách cảnh của kiểu đã chọn; "Gợi ý quay" ở soạn bố cục. CSS theo C-0032-6 | Dev | DR | `backend/app/web/studio.html` | |
| 7 | Soát diff theo C-0032-x, D-n; prompt không ngách giống hệt trước | Reviewer | diff | báo cáo | |
| 8 | Soát `niches.py` (đọc file, id, không traversal) và route mới | Tech Lead (nhẹ) | diff | báo cáo | |
| 9 | E2E bảng dưới, Groq giả hoặc thật (≤ 7 lượt), không Gemini | Tester | DR | báo cáo | thư mục tạm |
| 10 | Soát nội dung 5 ngách (khung, luật cấm, CTA, góc Tết) + độ dễ dùng 3 ô mới | MKTG | JSON, Studio | `marketing-review.md` | |
| 11 | Cập nhật tài liệu SSoT, mục Kết quả | BA | báo cáo | docs | |

Nhóm song song: Dev #2–#4 (Python gốc) và #5–#6 (backend/UI) chung giao kèo `spec.niche` và `GET /niches`, không sửa chung file.

## Rủi ro và giả định

- **R-1** Groq viết lời vượt ý cảnh hoặc bỏ luật ngách. Xử lý: luật đi trong mọi prompt viết và viết lại. Video chăm sóc và đồ ăn vẫn qua review kịch bản (DR-0024, nếu bật) và người duyệt.
- **R-2** Gợi ý ngách nhầm, ví dụ danh mục mặc định trên form là "Nhà cửa" nên luôn gợi ý Gia dụng. Xử lý: ô Ngách luôn hiện, đổi được. Gợi ý chỉ là mặc định.
- **R-3** Ngày Tết Âm sai thì gợi ý mùa sai. Xử lý: `null` khi chưa có nguồn; người vận hành vẫn chọn tay.
- **R-4** Khung 5–6 cảnh cố định có thể dài hơn video hiện nay. Chưa có số liệu ra đơn theo độ dài. Xử lý: sửa hoặc xoá cảnh ở soạn bố cục; ghi `niche_id` để đo sau.
- **A-1** Studio luôn gửi `style = simple` cho sản phẩm (mặc định form). Có `style = story` thì bỏ qua ngách, ghi `[NICHE_FALLBACK] story`.

## Ràng buộc mới

- **C-0032-1** Không chọn ngách (`niche` thiếu hoặc `null`), và mọi lệnh CLI `--sheet/--csv/--product/--sheet-row`, cho ra prompt, số lượt Groq và cấu trúc `script.json` **giống hệt trước DR**. Lý do: không làm hỏng luồng đang chạy. Gỡ: DR mới.
- **C-0032-2** Tạo theo ngách không thêm lượt Groq: đúng 1 lượt viết thành công (≤ 3 lần thử) thay cho `generate_script`. 0 Gemini, 0 TTS ở bước tạo.
- **C-0032-3** Mọi file ngách và mùa được kiểm khi nạp (`layout_rules.check_layout` + kiểu trường + id). Hỏng thì bỏ qua kiểu hoặc ngách đó, ghi `[NICHE_SKIPPED]`, `GET /niches → warnings`. Studio và `demo.py` không sập. `seasons.json` hỏng thì chỉ còn `thuong_ngay` (luật rỗng).
- **C-0032-4** API chỉ nhận id (`^[a-z0-9_]{1,40}$`), không nhận nội dung khung hay luật từ client. `niches.py` chỉ đọc `content/niches/*.json` trực tiếp trong thư mục (không theo symlink ra ngoài). Id không có thì `POST /create` 400.
- **C-0032-5** `claim_rules` + `rules` của mùa chụp vào `product.json → niche` và vào mọi prompt viết hoặc viết lại của video đó. Không câu nào hứa giao kịp Tết hay khuyến mãi Tết nếu Ghi chú không có.
- **C-0032-6** CSS mới trong `studio.html`: không `box-shadow`, không `font-size` px (dùng `--fs-*`), không `gap: 0;` (hook SL-028/029).
- **C-0032-7** Không đổi `app.html`, cột Sheet (`SHEET_COLUMNS`), không thêm biến `.env`.

supersedes: không (DR mới). Thay bảng ngách trong `strategy.md` và `TODO.md` (tài liệu, không phải DR).

## Tài liệu SSoT bị ảnh hưởng

| Tài liệu | Nội dung | Xong |
|----------|----------|------|
| `docs/specs/architecture/capabilities/script-gen.md` | Khung ngách, góc mùa, luật cấm, C-0032-x | ☐ |
| `docs/specs/architecture/capabilities/video-render.md` § Studio | 3 ô mới, `GET /niches`, "Gợi ý quay" | ☐ |
| `docs/specs/strategy/strategy.md` §39 + "Không chọn" | Bảng 5 ngách mới | ☐ |
| `docs/operations/huong-dan-van-hanh-hang-ngay.md` | Chọn ngách, kiểu, mùa; thêm ngách = nhờ Dev thêm file (đến GĐ 2) | ☐ |
| `.claude/CLAUDE.md` § Studio | 1 dòng DR-0032 | ☐ |
| `TODO.md` | Ngách mới, Q-2 ngày Tết, GĐ 2 | ☐ |
| `.env.example` | Không đổi | — |

## File thay đổi

- **Mới**: `niches.py`, `content/niches/{gia_dung,cong_nghe,thoi_trang,cham_soc,do_an_uong}.json`, `content/seasons.json`.
- **Sửa**: `demo.py`, `backend/app/api/studio.py`, `backend/app/web/studio.html`, `scripts/selfcheck_layout.py` (thêm ca ngách, Groq giả).
- **Không đổi**: `layout_rules.py`, `app.html`, `product_sources.py`, `travel.py`, `.env.example`.

## Tiêu chí hoàn thành (DoD)

### Bảng quyết định (code)

| D | Loại | Đầu vào | Mong đợi | Cách kiểm |
|---|------|---------|----------|-----------|
| D-1 | bình thường | `python niches.py --selftest` (hoặc `_selftest`) | In `niches selftest OK`; 5 ngách × 4 kiểu nạp được | lệnh |
| D-2 | bình thường | spec có `niche {gia_dung, don_nha_tet, tet_duong}`, Groq giả trả đủ `sid` | `script.json`: 5 cảnh, `kind` và `brief` đúng khung, `shot`/`shot_tag` có, `stage=script_review`, `niche_id=gia_dung`; `product.json → niche.claim_rules` không rỗng; 0 file `audio_*` | selfcheck đếm lượt Groq giả = 1 |
| D-3 | bình thường | Như D-2 | Prompt gửi Groq chứa mọi `claim_rules` của ngách + `season_angle.hook` + luật "không hứa giao kịp Tết" | selfcheck `assert` trong chuỗi prompt |
| D-4 | hồi quy | spec không `niche`; và `niche: null` | Prompt `generate_script` giống hệt bản `main` (so sha256 chuỗi prompt với Groq giả); `product.json` không có khoá `niche` | selfcheck so hash |
| D-5 | hồi quy | `_scenes_prompt` của product không `niche` (đường `--rewrite`) | Chuỗi giống hệt `main` | so hash |
| D-6 | bình thường | `--rewrite` trên thư mục có `product.json → niche`, sau đó xoá file ngách khỏi `content/niches/` | Prompt viết lại vẫn có luật (lấy từ bản chụp) | selfcheck |
| D-7 | lỗi | File ngách JSON sai cú pháp / kiểu có cảnh cuối không phải `cta` / 13 cảnh / `kind: story` / brief > 200 ký tự | Ngách (hoặc kiểu) bị bỏ, `[NICHE_SKIPPED] <file>: <lý do>` ở stderr; ngách khác vẫn nạp; `GET /niches` 200 có `warnings` | selfcheck với thư mục tạm qua tham số `content_dir` |
| D-8 | lỗi | `POST /create` với `niche.id` không có / `script_type` không thuộc ngách / `season` lạ / id `../x` | 400, thông báo tiếng Việt, không tạo job | gọi API thử |
| D-9 | biên | Ngách bị xoá giữa lúc Studio kiểm và lúc `demo.py` chạy | `[NICHE_FALLBACK] missing`, chạy `generate_script` như cũ, không sập | selfcheck |
| D-10 | lỗi | Groq giả trả thiếu `sid` 3 lần | Cảnh giữ `brief`, lời rỗng, `stage=script_review`, exit 0 (như video chủ đề) | selfcheck |
| D-11 | biên | `season_for`: 2026-12-09 / 2026-12-10 / 2027-01-01 / 2027-01-02, `tet_am` date `null` | `thuong_ngay` / `tet_duong` / `tet_duong` / `thuong_ngay` | selftest |
| D-12 | biên | `match`: "Tai nghe bluetooth" → công nghệ; "Trà ô long" → đồ ăn; "Áo khoác" → thời trang; "xem phim" không khớp "xe"; danh mục rỗng, tên lạ → không ngách | Đúng như ghi | selftest |
| D-13 | bình thường | Ngách có `persona`, `GEMINI_TTS_PERSONA` trống, Ghi chú không nêu giọng | `voice_persona` = persona ngách; có `GEMINI_TTS_PERSONA` thì env thắng | selfcheck |
| D-14 | biên | spec có `niche` + `style: story` | `[NICHE_FALLBACK] story`, đường cũ | selfcheck |
| D-15 | hồi quy | `PUT /layout` trên video theo ngách (sửa lời cảnh s2) | `shot`/`shot_tag` của mọi cảnh giữ nguyên | đọc `script.json` |
| D-16 | hồi quy | `layout_rules.py --selftest`, `selfcheck_layout.py`, `selfcheck_motion.py` | Đều OK | lệnh |
| D-17 | quy ước | `grep -nE 'box-shadow|font-size:\s*[0-9.]+px|gap:\s*0;' ` trên phần diff của `studio.html` | Không dòng mới nào | `git diff \| grep` |

### Bảng E2E (Tester, Studio chạy local, edge-tts, không Gemini/Drive/Sheet thật)

| E | Ca | Thao tác | Mong đợi |
|---|----|----------|----------|
| E-1 | Gia dụng | Tên "Cây lau nhà xoay 360", danh mục "Nhà cửa" → ô Ngách tự chọn Gia dụng → kiểu "Dọn nhà đón Tết", mùa Tết Dương → Tạo | "Đang soạn bố cục" có 5 cảnh đúng khung, mỗi cảnh hiện "Gợi ý quay"; lời không có số liệu ngoài Điểm nổi bật |
| E-2 | Công nghệ | "Tai nghe bluetooth" → tự chọn Công nghệ → "Thử thật" | 5 cảnh; không câu nào nêu mAh/giờ pin nếu Điểm nổi bật không có |
| E-3 | Thời trang | "Áo dài cách tân" → "Phối đồ đi chơi Tết" | 6 cảnh; cảnh size ghi "theo bảng size shop", không tự nêu size |
| E-4 | Chăm sóc | "Máy cạo râu" → "Thói quen mỗi ngày" | Không có chữ "chữa", "trị", "khỏi" |
| E-5 | Đồ ăn uống | "Trà ô long túi lọc" → "Khay đãi khách Tết", mùa Tết Âm (chọn tay) | 6 cảnh; không câu nào nói tốt cho sức khoẻ hay hạn dùng tự bịa; hook theo góc Tết Âm |
| E-6 | Góc mùa | Mở form ngày 24/12/2026 | Ô Góc mùa mặc định "Tết Dương lịch"; đổi được sang Thường ngày |
| E-7 | Không ngách | Chọn "Không theo ngách" → Tạo | Như trước DR (số cảnh do AI tự chọn, không có "Gợi ý quay") |
| E-8 | JSON hỏng | Thêm 1 file ngách hỏng vào bản sao `content/niches/` → tải lại form | Ngách đó không hiện, có dòng cảnh báo nhỏ; 5 ngách còn lại dùng bình thường |
| E-9 | Kèm DR-0022 | Chọn ngách + 1 thẻ "Gợi ý 3 kịch bản mở đầu" | Cảnh 1 theo thẻ đã chọn, các cảnh sau theo khung |
| E-10 | Dựng tiếp | Ở E-1 bấm "Dựng video theo bố cục này" (edge) | Ra `video.mp4`, Duyệt được như video thường |

### Cổng chất lượng

Reviewer không còn Bug. Tech Lead không có lỗi bảo mật ở `niches.py`/route. Tester PASS D-1..D-17, E-1..E-10 (báo nguyên văn). MKTG đồng ý nội dung 5 ngách.

## Những gì KHÔNG làm

- GĐ 2: thêm/sửa/nhân bản ngách trên Studio, lưu ngoài repo (issue sau).
- Video chủ đề, du lịch, thơ, bài tập: không có ngách.
- CLI `--sheet/--csv/--product`: không có cột/cờ `niche`. Lý do: phải đổi `SHEET_COLUMNS` và Sheet thật, mà Studio đã đủ cho mùa Tết. Nếu cần thì thêm ở GĐ 2.
- `--suggest-json` (gợi ý mở đầu) chưa nhận ngách/mùa.
- Lịch đăng, đo ngách nào ra đơn (chỉ ghi `niche_id` để làm sau).
- Gợi ý ngách bằng AI.

## Phối hợp với #144

#144 ("Hàng tôi đã mua") gắn nhãn clip/ảnh tự quay và gán vào cảnh. Hai bên dùng chung bộ `shot_tag` của DR này (`mo_hop`, `cam_tay`, `mac_dung`, `can_chat_lieu`, `diem_chua_ung`, `khac`), để clip có nhãn tự rơi vào cảnh có `shot_tag` trùng. DR nào merge sau thì dùng lại, không đặt bộ nhãn thứ hai.

## Câu hỏi mở cho người dùng

| Q | Câu hỏi | Đề xuất của BA | Trả lời |
|---|---------|----------------|---------|
| Q-1 | `strategy.md` đang để Quần áo và Thực phẩm chức năng trong mục "Không chọn". Thời trang và Đồ ăn uống nay vào ngách. Thực phẩm chức năng (viên uống, bột…) có tính là "Đồ ăn uống" không? | Không. Thực phẩm chức năng vẫn loại; ngách Đồ ăn uống chỉ gồm bánh kẹo, trà, cà phê, đồ uống, khăn giấy | Không, thực phẩm chức năng vẫn loại (2026-12-24) |
| Q-2 | Cửa sổ mùa: Tết Dương 10/12 → 01/01, Tết Âm 02/01 → mùng 5 Tết, còn lại Thường ngày? | Đồng ý như trên; ngày Tết Âm 2027 Dev tra nguồn chính thức, chưa có nguồn thì chỉ chọn tay | |
| Q-3 | Mỗi ngách 4 kiểu (3 chung + 1 riêng) đủ cho đợt Tết chưa? | Đủ cho GĐ 1; thêm kiểu sau khi có số liệu `/post-analytics` | 4 kiểu/ngách (2026-12-24) |
| Q-4 | Ngách "Phụ kiện xe máy/ô tô" cũ có giữ không? | Bỏ khỏi bộ mặc định (người dùng không chọn); muốn lại thì thêm 1 file JSON | Bỏ ngách xe máy/ô tô (2026-12-24) |

## Kết quả

(Điền sau khi Dev, Reviewer, Tech Lead, Tester, MKTG xong.)

## Liên quan

- DR-0014 (soạn bố cục, `sid`, `_scenes_prompt`), DR-0022 (kịch bản mở đầu), DR-0024 (review kịch bản), DR-0025 (mẫu `content/presenters` + `presenter.py`), DR-0030 (quy ước CSS Studio).
- Issue #156, #144.
- Code: `demo.py` `generate_script` :248, `_scenes_prompt` :375, `run_topic` :492, `choose_persona` :620, `run_create` :2433, `run_one` :2566; `backend/app/api/studio.py` `CreateVideoRequest` :2034, `_write_layout` :1880, `create_video` :2476; `layout_rules.py`.
