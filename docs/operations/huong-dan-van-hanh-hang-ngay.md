# Hướng dẫn vận hành hằng ngày

Dành cho người đăng video TikTok Shop Affiliate hằng ngày. Không cần biết lập trình: chỉ cần làm theo từng bước, gõ đúng lệnh được cho sẵn.

Áp dụng **sau khi TikTok đã duyệt app** TT Affiliate.

---

## 1. Ai làm việc gì

Hệ thống hiện tại **không tự đăng video**. Máy lo phần viết kịch bản, đọc giọng và dựng video. Người lo chọn sản phẩm, duyệt và bấm đăng.

| Việc | Ai làm | Ghi chú |
|---|---|---|
| Chọn sản phẩm trên TikTok Shop | **Người** | Mỗi tuần 5–10 sản phẩm |
| Dán link sản phẩm trên **Studio** (hoặc vào Google Sheet) | **Người** | Bấm **+ Tạo video mới** trên Studio hoặc điền Sheet "Tiktok" |
| Điền tên, giá, ảnh, số đã bán, ý chính | Máy | Đọc từ trang sản phẩm TikTok Shop khi bấm **Lấy thông tin sản phẩm** |
| Kiểm tra lại giá, ảnh sản phẩm và các ý máy điền | **Người** | Bắt buộc (ngay trên màn hình Tạo video của Studio) |
| Viết kịch bản, caption, hashtag | Máy (AI) | Tự động khi bấm **Viết kịch bản**; bạn xem và sửa bố cục trước khi dựng |
| Đọc giọng | Máy (AI) | Tự động |
| Ảnh nhân vật cho video kiểu tiểu phẩm | **Người**, dùng Gemini | Bỏ qua được nếu chọn video kiểu đơn giản |
| Dựng video | Máy | Tự động |
| Duyệt video trước khi đăng, sửa chữ hoặc lời đọc nếu cần | **Người** | Bắt buộc, làm trên trang **Studio** |
| Gửi video vào điện thoại | Máy | Bấm 1 nút trên trang web |
| Gắn giỏ hàng, bật nhãn AI, bấm Đăng | **Người** | Trên app TikTok |
| Ghi kết quả | **Người** | Sau 48 giờ |

---

## 2. Việc làm một lần, khi TikTok vừa duyệt app

Nhờ người phụ trách kỹ thuật làm phần này, hoặc tự làm theo đúng thứ tự.

1. Vào [developers.tiktok.com](https://developers.tiktok.com), mở app, chọn **Production**.
2. Chép **Client key** và **Client secret** của Production.
3. Mở file `.env` trong thư mục dự án, thay 2 dòng sau bằng giá trị vừa chép, rồi lưu:
   ```
   TIKTOK_CLIENT_KEY=...
   TIKTOK_CLIENT_SECRET=...
   ```
4. Trong Production → **Login Kit** → tab **Web**, kiểm tra Redirect URI là:
   ```
   https://chungkhoantony1983.github.io/tt-affiliate/app.html
   ```

> **Không** gửi Client secret cho ai, không chụp màn hình file `.env`.

Key Sandbox chỉ dùng được với tài khoản thử. Sau bước này, app dùng được với tài khoản thật.

### Kết nối Google Drive (làm một lần)

Video đã duyệt được tải lên Google Drive, mỗi sản phẩm một thư mục con, rồi xoá khỏi máy cho nhẹ. Chương trình đăng nhập Drive bằng **tài khoản Google của bạn**, vì tài khoản bot đọc Google Sheet không có dung lượng Drive.

1. Vào [console.cloud.google.com](https://console.cloud.google.com), chọn project **omni-affiliate**.
2. **APIs & Services → Library**, tìm **Google Drive API**, bấm **Enable**.
3. **APIs & Services → OAuth consent screen**: thêm email của bạn vào **Test users**, rồi bấm **Publish app** để chuyển sang **In production**. Nếu để ở Testing, cứ 7 ngày lại phải đăng nhập lại.
4. **APIs & Services → Credentials → Create credentials → OAuth client ID**, loại **Desktop app**. Bấm **Download JSON**, đổi tên thành `google-oauth-client.json`, bỏ vào thư mục dự án.
5. Mở file `.env`, thêm dòng:
   ```
   DRIVE_FOLDER_ID=18PdyjmrQD7MTqkhiR66pfYsIMAYZLEdz
   ```
6. Lần đầu duyệt video, trình duyệt sẽ mở trang đăng nhập Google. Chọn tài khoản, bấm **Continue** ở cảnh báo "Google hasn't verified this app" (app của chính bạn), cho phép. Từ lần sau không phải đăng nhập nữa.

> Không gửi `google-oauth-client.json`, `google-drive-token.json` cho ai.

---

## 3. Mỗi buổi làm việc: bật máy chủ

Làm một lần ở đầu buổi.

**Cách nhanh:** mở Finder, vào thư mục dự án → `scripts`, **bấm đúp** file `mo-studio.command`. Một cửa sổ Terminal hiện ra và trình duyệt tự mở trang Studio (`http://127.0.0.1:8000/studio`). **Để nguyên cửa sổ Terminal đó** trong suốt buổi. Đóng cửa sổ là tắt máy chủ.

Cách gõ lệnh (nếu bấm đúp không chạy):

1. Mở ứng dụng **Terminal** (bấm `Cmd + Space`, gõ `Terminal`, Enter).
2. Dán lệnh sau, Enter:
   ```bash
   cd ~/Documents/project/tiktok_affiliate
   ```
3. Dán lệnh sau, Enter:
   ```bash
   .venv/bin/uvicorn --app-dir backend app.creator_main:app --host 127.0.0.1 --port 8000
   ```
4. Thấy dòng `Uvicorn running on http://127.0.0.1:8000` là xong. **Để nguyên cửa sổ này**, không tắt trong suốt buổi.

Để chạy các lệnh khác ở mục 4, mở thêm một cửa sổ Terminal mới (`Cmd + N`) và gõ lại lệnh `cd` ở bước 2.

Hết buổi: bấm vào cửa sổ máy chủ, nhấn `Ctrl + C`.

### 3b. Dùng Studio trên iPhone (không bắt buộc, DR-0031)

Mở Studio từ iPhone qua Tailscale (mạng riêng chỉ có máy của bạn, không ra Internet). Mac vẫn là nơi chạy mọi việc; iPhone chỉ là màn hình.

**Đã làm sẵn trên máy này:** cài Tailscale, đăng nhập, đặt tên máy, bật MagicDNS và HTTPS Certificates. Chỉ còn các bước sau (ví dụ dưới đây là giả, thay bằng tên và email của bạn, không đăng lên GitHub):

1. Mở file `.env` trong thư mục dự án, thêm 2 dòng:
   `STUDIO_REMOTE_HOST=ten-may.tailxxxx.ts.net`
   `STUDIO_REMOTE_USERS=email-tailscale-cua-ban@gmail.com`
   (tên máy xem ở trang quản trị Tailscale → Machines; email là email bạn đăng nhập Tailscale).
2. Bật lại Studio (Ctrl + C ở cửa sổ cũ, rồi bấm đúp `scripts/mo-studio.command`), vì Studio chỉ đọc `.env` lúc bật.
3. Mở Terminal, chạy một lần (lệnh nhớ cả sau khi khởi động lại Mac):
   `/Applications/Tailscale.app/Contents/MacOS/Tailscale serve --bg 8000`
   Lệnh in ra link `https://ten-may.tailxxxx.ts.net`.
4. **Không bao giờ** chạy `tailscale funnel` hay bật "Funnel": Funnel mở Studio ra cả Internet.
5. Trên iPhone: App Store → cài **Tailscale** → đăng nhập **cùng tài khoản** → bật nút gạt. Mở Safari, gõ link ở bước 3. Thấy Studio thì bấm nút Chia sẻ → **Thêm vào Màn hình chính** → Thêm.

**Mỗi lần dùng:**
- Mac phải bật, cửa sổ Terminal của Studio còn mở. Studio tự giữ Mac không ngủ trong 90 phút kể từ lần cuối bạn mở Studio trên iPhone (và lúc đang làm video). Đổi số phút: `STUDIO_AWAKE_IDLE_MIN` trong `.env` (`0` = không giữ). **Mac đã ngủ (hoặc gập nắp) thì iPhone không đánh thức được**, phải bật Mac bằng tay.
- Không vào được: kiểm Tailscale trên iPhone đang bật, Mac còn thức, cửa sổ Studio còn mở.
- Báo "Thiết bị này chưa được phép mở Studio": email trên iPhone khác `STUDIO_REMOTE_USERS`.
- Nút "Tạo người dẫn nói" (tốn tiền) không có trên iPhone; Studio ghi "Tạo người dẫn nói chỉ làm trên Mac".
- Mất iPhone: trang quản trị Tailscale → Machines → chọn iPhone → Remove.

**Tắt đường iPhone:** xoá dòng `STUDIO_REMOTE_HOST` trong `.env`, bật lại Studio, rồi chạy `tailscale serve --https=443 off`.

### 3c. Tự đăng video không bán hàng qua Buffer (làm một lần, DR-0037)

Áp dụng cho video du lịch, chủ đề, bài tập, thơ. Video bán hàng vẫn đăng tay để gắn giỏ hàng.

1. Tạo tài khoản ở [buffer.com](https://buffer.com) (gói miễn phí), bấm nối kênh **TikTok** và cho phép.
2. Trong Buffer, đặt **lịch đăng** (Posting schedule) của kênh: những giờ bạn muốn video lên, đúng múi giờ Việt Nam.
3. Mở [publish.buffer.com/settings/api](https://publish.buffer.com/settings/api), tạo khoá API.
4. Mở file `.env`, thêm 2 dòng rồi lưu. **Không** gửi khoá cho ai:
   ```
   BUFFER_API_KEY=khoá vừa tạo
   BUFFER_AUTO_POST=
   ```
5. Kiểm tra (không đăng gì): `.venv/bin/python buffer_publish.py --check`. Phải thấy tên kênh TikTok của bạn.
6. Khởi động lại Studio. Mở một video không bán hàng đã duyệt → **Xếp lịch đăng qua Buffer**, rồi xem video có trong lịch của Buffer không.
7. Video đầu lên đúng (công khai, có nhãn AI) thì sửa thành `BUFFER_AUTO_POST=1`. Từ đó bấm **Duyệt** là video tự vào lịch đăng.

- Gói miễn phí giữ tối đa **10 video chờ** mỗi kênh.
- Muốn đổi giờ hoặc huỷ: làm trong Buffer. Buffer đăng lỗi vào giờ hẹn thì cũng xem ở đó.
- Studio báo "không rõ kết quả": mở Buffer xem video đã có trong lịch chưa rồi mới gửi lại, để khỏi đăng hai lần.

---

## 4. Quy trình mỗi video

### Bước 1. Chọn sản phẩm

1. Mở app TikTok → **TikTok Shop** → **Sàn tiếp thị liên kết** (Affiliate Center).
2. Chọn sản phẩm:
   - Giá 100.000–500.000 ₫.
   - Hoa hồng từ 10% trở lên.
   - Đã có người mua, càng nhiều càng tốt.
   - Hợp với kênh: nhà cửa, công nghệ, đồ bếp, phụ kiện ô tô.
3. Bấm **Thêm vào showcase**. Không có bước này thì lúc đăng sẽ không gắn được giỏ hàng.
4. Trên trang sản phẩm, bấm **Chia sẻ → Sao chép liên kết**.

### Bước 2. Chuẩn bị sản phẩm (trên Google Sheet hoặc dùng thẳng link TikTok)

Bạn có thể dán sẵn danh sách sản phẩm vào Google Sheet **Shopee_Tiktok_Affiliate_Management** (tab **Tiktok**), hoặc cầm thẳng link sản phẩm vừa sao chép để qua **Bước 3** làm ngay trên trang web Studio.

Nếu dùng Google Sheet, mỗi dòng là một sản phẩm (bắt đầu từ **dòng số 2**, vì dòng 1 là tiêu đề cột). Chỉ cần điền 2 ô:

| Cột | Ghi gì | Ví dụ |
|---|---|---|
| `name` | Tên ngắn gọn để dễ nhận ra | `Trà oolong` |
| `product_url` | Link vừa sao chép | `https://vt.tiktok.com/...` |

Các ô khác để trống, máy sẽ tự điền khi tạo video. Ô nào bạn đã điền thì máy giữ nguyên.

Lưu ý:
- `commission_pct` (% hoa hồng) máy **không** đọc được vì chỉ hiện trong Affiliate Center. Tự điền nếu muốn theo dõi.
- Giá trên TikTok Shop thay đổi theo ngày. Không muốn video nhắc giá thì nhập `0` vào ô giá (hoặc cột `price`).
- Sản phẩm sức khoẻ, thực phẩm, làm đẹp: kiểm tra ô Ghi chú (`notes`) có ghi những điều không được nói, ví dụ "không chữa bệnh".
- Muốn bỏ qua một sản phẩm trên Sheet: ghi `skip` vào ô `status`.

### Bước 3. Tạo video

#### Cách 1: Tạo video ngay trên trang web Studio (khuyên dùng — không cần gõ lệnh)

1. Mở trang Studio (`http://127.0.0.1:8000/studio`, đã bật ở mục 3). Ở đầu cột bên trái, bấm nút **+ Tạo video mới** (trên điện thoại nếu muốn quay lại danh sách thì bấm **← Danh sách**). Chọn ô **Sản phẩm TikTok Shop** (video bài tập, mẹo, kiến thức: xem mục 4d).
2. **Bước 1: Chọn sản phẩm** — chọn một trong hai cách:
   - **Dán link TikTok Shop**: dán link sản phẩm vào ô **Link sản phẩm TikTok Shop**.
   - **Chọn dòng trên Google Sheet**: chọn sản phẩm trong **Danh sách chọn nhanh từ Google Sheet** (ví dụ `Dòng 2 — Nồi chiên không dầu 5L (189.000đ) [Chưa tạo]`), hoặc gõ số dòng vào ô **Số dòng trên Google Sheet** (nhìn cột số bên trái bảng tính, bắt đầu từ **dòng 2**; dòng 1 là dòng tiêu đề cột).
   - Bấm nút **Lấy thông tin sản phẩm** và chờ 1–3 giây để máy tự điền tên, giá, ảnh và điểm nổi bật.
   - *(Nếu TikTok tạm chặn đọc tự động từ link đó, trang sẽ hiện thông báo màu vàng hướng dẫn bạn tự điền Tên sản phẩm, Giá bán và tải Ảnh sản phẩm ở ngay bên dưới — không cần chạy lại).*
3. **Bước 2: Kiểm tra giá & Ảnh sản phẩm**:
   - **Giá sản phẩm hiện trên video (đồng)**: gõ hoặc dán giá (ví dụ `189000` hoặc `189.000`). Nhìn dòng chữ ngay bên dưới ô giá (ví dụ: *Sẽ hiện trên video: 189.000đ (Một trăm tám mươi chín nghìn đồng)*) để chắc chắn không gõ thừa hay thiếu số `0`. Nếu muốn **ẩn giá** trên video, nhập **`0`** (*Không hiện giá trên video*). Nếu tạo từ dòng Google Sheet và bạn sửa lại giá ở đây, máy sẽ tự cập nhật giá mới lên đúng dòng đó trên Google Sheet.
   - **Ảnh sản phẩm (tối đa 10 ảnh)**: mặc định có 3 ô, bấm **+ Thêm ô ảnh** nếu cần thêm. Kiểm tra các ô **Ảnh 1 (Ảnh chính)**, **Ảnh 2**, **Ảnh 3** (*Ảnh 1 quan trọng nhất vì sẽ xuất hiện ở cảnh mở đầu và cảnh kêu gọi mua*). Ở mỗi ô, bạn có thể bấm **+ Tải ảnh lên** (hoặc **Đổi ảnh** / **Xoá**) để chọn ảnh PNG, JPG, WEBP từ máy tính/điện thoại làm ảnh đầu vào cho video.
   - **Hàng tôi đã mua (hình và clip tôi tự quay)**, không bắt buộc: dùng khi bạn đã mua món hàng và tự quay. Xem **Quay hàng đã mua** ngay dưới danh sách này. Bấm **Chọn hình/clip** (chọn nhiều file một lần được), chọn nhãn cho từng file, viết ghi chú ngắn nếu cần, rồi tick đủ 3 ô xác nhận. Làm khối này **sau khi** bấm **Lấy thông tin sản phẩm**, vì bấm lại nút đó sẽ xoá các file đã tải.
4. **Bước 3: Thông tin chi tiết & Kiểu video**:
   - Kiểm tra lại **Tên sản phẩm**, **Điểm nổi bật (mỗi ý 1 dòng)**, **Danh mục** và **Ghi chú / Lưu ý khi viết kịch bản** (bắt buộc xoá những ý quảng cáo quá lời của người bán nếu có).
   - Chọn **Kiểu video**:
     - **Tiểu phẩm câu chuyện**: có nhân vật đối thoại đời thường rồi giới thiệu sản phẩm (cần thêm ảnh nhân vật ở Bước 4).
     - **Giới thiệu ngắn gọn**: chỉ dùng ảnh sản phẩm và giọng người dẫn, dựng nhanh.
5. Chọn **Giọng đọc** (Gemini hoặc miễn phí), rồi bấm nút **Viết kịch bản** ở thanh dưới cùng. Bước này chỉ dùng AI viết chữ (miễn phí), **chưa tốn lượt giọng đọc**.
6. Chờ máy viết xong. Bạn có thể đóng trang, video sẽ hiện trong danh sách với nhãn **Đang soạn bố cục**. Tiếp theo làm **Bước 3b**.

**Quay hàng đã mua** (cho khối **Hàng tôi đã mua**):

- Không cần đổi cài đặt iPhone: tải thẳng ảnh **HEIC** và clip **MOV** (kể cả quay HDR) lên Studio, máy tự đổi định dạng. Mỗi clip tối đa 1 GB. Clip HDR hoặc nặng quá 15 MB chỉ giữ **20 giây đầu**.
- Quay dọc, gần cửa sổ, mỗi clip 5–10 giây: bóc hộp, cầm trên tay hoặc dùng thử, cận chất liệu, đặt cạnh vật quen để thấy kích thước.
- **Che nhãn vận đơn** (tên, số điện thoại, địa chỉ) trước khi quay. Máy không tự nhận ra.
- Video chỉ lấy đoạn đầu clip, dài bằng cảnh, và tắt tiếng clip. Cắt bỏ phần đầu thừa trong app Ảnh trước khi tải lên.
- AI không xem được hình, chỉ đọc nhãn và ghi chú. Chọn sai nhãn thì lời đọc không khớp hình.
- Ở bước soạn bố cục, mục **Hình cho cảnh này** hiện khung hình của từng clip, bấm để chọn cho cảnh đó (mọi cảnh trừ cảnh kêu gọi mua, kể cả video kiểu kể chuyện). Cảnh mở đầu nên dùng hình bạn cầm hoặc dùng hàng.
- Clip tự quay không lên Google Drive khi duyệt. Giữ bản gốc trên điện thoại.

#### Bước 3b. Soạn bố cục, rồi dựng video

Video mới tạo trên Studio (sản phẩm hoặc bài tập/mẹo/kiến thức) chưa có giọng đọc và chưa có hình. Bạn xem và sửa **bố cục** (danh sách cảnh) trước, máy chỉ đọc giọng và dựng khi bạn bấm dựng.

1. Chọn video có nhãn **Đang soạn bố cục** (thẻ ghi **Chưa dựng video**). Đầu màn hình có dải bước: **Soạn bố cục → Dựng và xem thử → Duyệt & lưu**.
2. Mỗi cảnh là một thẻ (bấm vào để mở). Trong thẻ có:
   - **Ý cảnh**: để AI hiểu cảnh này nói gì, không hiện trong video.
   - **Lời đọc**: câu giọng sẽ đọc.
   - **Chữ trên hình**: chữ lớn trên video.
   - Chọn ảnh cho cảnh (video bài tập/mẹo/kiến thức): mặc định **Tự chọn**.
3. Sửa bố cục:
   - **+ Thêm cảnh ở đây** (giữa hai thẻ): thêm cảnh mới. Ghi **Ý cảnh**, rồi tự gõ **Lời đọc** hoặc bấm **AI viết lại cảnh này**.
   - **↑ / ↓**: đổi chỗ cảnh. **Xoá cảnh**: bỏ cảnh (có hỏi lại).
   - Cảnh cuối (lời kêu gọi mua của video sản phẩm, lời kết của video bài tập/mẹo) bị khoá, nút mờ, có ghi lý do.
   - **AI viết lại cảnh này**: AI viết lại lời đọc và chữ trên hình của riêng cảnh đó (ô **Yêu cầu cho AI** để ghi thêm, ví dụ "ngắn hơn"). Không ưng thì bấm **Dùng lại câu cũ**.
   - **AI viết lại cả kịch bản** (cuối trang): viết lại lời mọi cảnh, câu mở đầu, caption, hashtag. Số cảnh và thứ tự giữ nguyên. Không hoàn tác.
4. Trang **tự lưu** trước khi chạy AI hoặc dựng. Muốn lưu giữa chừng thì bấm **Lưu bố cục**. Rời trang khi còn chỗ chưa lưu thì trang hỏi lại.
5. Đọc dòng chi phí ở thanh dưới: số cảnh sẽ đọc giọng và số lượt Gemini hôm nay còn. Nếu trang báo **Không đủ lượt Gemini hôm nay**, chọn **Dùng giọng miễn phí cho cả video** hoặc **Để mai**.
6. Bấm **Dựng video theo bố cục này**. Nút bị mờ nếu còn cảnh lỗi (ví dụ cảnh chưa có lời đọc); bấm vào dòng chữ cạnh nút để nhảy tới cảnh đó.
7. Dựng xong, nhãn chuyển sang **Chờ duyệt đăng**: làm **Bước 5**.

**Video đã dựng nhưng sai ý?** Không cần làm lại từ đầu. Ở video **Chờ duyệt đăng**, bấm **Sửa bố cục** (trang hỏi lại). Video cũ vẫn xem được; bạn chưa duyệt được cho tới khi dựng lại. Sửa xong bấm **Dựng video theo bố cục này**: máy chỉ đọc giọng các cảnh mới hoặc đổi lời (mỗi cảnh 1 lượt nếu giọng Gemini). Đổi chỗ hay xoá cảnh không tốn lượt. Đổi ý thì bấm **Bỏ các chỗ vừa sửa** để quay về video cũ, nhưng chỉ làm được **trước** khi bấm dựng. Video đã **Duyệt & lưu** thì không sửa bố cục được.

Khi đang soạn bố cục, các nút **Dựng lại video**, **Duyệt & lưu**, **Xuất sang CapCut**, tải ảnh lên đều bị khoá. Giá sản phẩm sửa ở màn hình thường sau khi đã dựng.

**Máy soát kịch bản (nếu đã bật).** Sau khi viết kịch bản hoặc **AI viết lại cả kịch bản**, máy tự soát từng cảnh (thường 1–3 phút). Bạn vẫn sửa và dựng được trong lúc chờ.

- Đầu trang hiện **Đang review…**, xong thì hiện **Review xong: …** (số cảnh cần xem lời, thiếu hình) hoặc **Review xong: máy chưa thấy lỗi.**
- Mỗi cảnh có nhãn **Cần xem** (bấm mở cảnh để đọc lý do và *Gợi ý*), **Chưa thấy lỗi**, **Chưa chấm** hoặc **Thiếu hình**. Gợi ý không tự chép vào lời đọc: muốn dùng thì tự sửa.
- Sửa lời xong, trang báo **Bạn đã sửa kịch bản sau lần review này**: bấm **Review lại** (miễn phí, không tốn lượt Gemini/Groq).
- Review lỗi hay quá lâu chỉ hiện dòng cảnh báo vàng. Bạn vẫn bấm **Dựng video theo bố cục này** và **Duyệt & lưu** bình thường. Đây chỉ là gợi ý của máy, bạn vẫn cần tự đọc.
- Video du lịch tạo trên Studio cũng có dải này ở trang video. Máy không soát lại nguồn: nhãn **Cần xem lời** của phần soát nguồn vẫn là riêng.
- Không thấy dải nào: tính năng đang tắt. Muốn bật, nhờ người cài máy đặt `SCRIPT_REVIEW_AGENT=on` trong `.env` rồi tắt và mở lại Studio.

**Bản nháp tạo nhầm**: mở bản nháp → bấm **Xoá video** (cạnh tên video) → xác nhận. Máy chuyển thư mục vào `_trash`, lấy lại được (xem "Xoá video khỏi Studio" ở bước 5). Nếu tạo từ dòng Sheet, ghi thêm `skip` vào ô `status` của dòng đó để máy không làm lại.

#### Cách 2: Chạy hàng loạt bằng lệnh Terminal (cách phụ)

Nếu muốn máy chạy tự động lần lượt mọi dòng đang để trống `status` trên Google Sheet (hoặc chỉ chạy 1 dòng chỉ định từ cửa sổ Terminal thứ hai):

```bash
# Chỉ điền trước các ô trống trên Google Sheet để xem trước, chưa tạo video
.venv/bin/python demo.py --sheet --fill-only

# Tạo video cho 1 dòng cụ thể trên Google Sheet (từ dòng 2 trở đi)
.venv/bin/python demo.py --sheet-row 2 --style simple

# Chạy hàng loạt mọi dòng có status trống. Mặc định là kiểu đơn giản (tự động hoàn toàn, không cần ảnh nhân vật)
.venv/bin/python demo.py --sheet
# Kiểu tiểu phẩm (có nhân vật, cần ảnh nhân vật): thêm --style story, hoặc ghi "story" vào cột style của dòng đó
.venv/bin/python demo.py --sheet --style story
```

Giọng đọc được chọn tự động theo **Danh mục** (`category`) và tên sản phẩm:

| Sản phẩm | Giọng |
|---|---|
| Điện tử, công nghệ, máy móc, dụng cụ, ô tô/xe, thể thao, tập luyện | Nam Hà Nội |
| Sức khỏe, gia đình, mẹ và bé, người già, quà tặng, tình cảm, và mọi loại khác | Nữ Sài Gòn |

Muốn đổi giọng cho một sản phẩm thì sửa ô **Danh mục** (ví dụ ghi `Điện tử` để dùng giọng nam). Video nằm trong thư mục `~/Documents/tiktok_video/<product|sport|travel>/<ngày giờ>_<tên sản phẩm>/` (`storage/videos/` cũ vẫn được đọc).

Máy tự ghi vào cột `status` trên Google Sheet:

| Giá trị | Nghĩa |
|---|---|
| `script_review` | Tạo trên Studio, đang soạn bố cục, chưa dựng: làm bước 3b. Máy không chạy lại dòng này khi chạy `--sheet` |
| `review` | Đã dựng xong, chờ bạn duyệt trên Studio: làm bước 5 |
| `done` | Đã duyệt video, chờ đăng |
| `needs_images` | Kiểu tiểu phẩm, đang chờ ảnh nhân vật: làm bước 4 |
| `skip` | Bạn tự ghi, máy bỏ qua |

### Bước 4. Ảnh nhân vật (chỉ với kiểu tiểu phẩm)

Video có nhãn **Cần ảnh** trên Studio là video kiểu tiểu phẩm còn thiếu ảnh nhân vật. Video hiện tại chỉ là bản nháp, dùng ảnh sản phẩm thay chỗ nhân vật.

1. Mở Studio, chọn video đó. Kéo xuống mục **Từng cảnh**.
2. Mở [gemini.google.com](https://gemini.google.com), tạo **một** cuộc trò chuyện mới.
3. Ở từng cảnh "Chưa có ảnh", bấm **Chép gợi ý tạo ảnh**, dán vào Gemini. Từ cảnh thứ 2, thêm câu: *"Giữ nguyên các nhân vật giống hệt ảnh trước."*
4. Tải ảnh Gemini tạo về máy, quay lại Studio, bấm **Tải ảnh lên** ở đúng cảnh đó. Không cần đổi tên file.
5. Đủ ảnh thì bấm **Dựng lại video**. Đợi 1–2 phút, nhãn chuyển sang **Chờ duyệt đăng**.

Studio nhận ảnh PNG, JPG, WEBP và HEIC của iPhone, tối đa 15 MB.

Không dùng hình người nổi tiếng hay nhân vật phim: TikTok có thể gỡ video hoặc khoá tính năng tiếp thị liên kết.

### Bước 4a. Video có chuyển động, và thêm clip cho cảnh

Từ nay video sản phẩm và video chủ đề tự có chuyển động, bạn không cần làm gì thêm:

- Mỗi ảnh được máy "quay" chậm: phóng vào, kéo ra, lia ngang hoặc lên, đổi kiểu khoảng 3 giây một lần. Cảnh đầu đổi sớm (khoảng giây 1,5) để giữ chân người xem.
- Các cảnh chuyển sang nhau bằng hiệu ứng hoà tan (hình cũ mờ dần vào hình mới).
- Phụ đề hiện từng cụm theo lời đọc, nằm giữa phía dưới, không chạy theo ảnh.
- Mặc định **không có** tiếng "vút" khi chuyển cảnh.
- Video cũ bấm **Dựng lại video** sẽ ra kiểu mới, khác bản bạn đã xem. Xem lại trước khi duyệt.

**Ảnh phải không có chữ.** Ảnh có sẵn chữ sẽ bị phụ đề đè lên. Khi tạo ảnh trong Gemini, luôn thêm câu: *"Ảnh không có chữ, phụ đề, logo."* Ảnh cũ có chữ thì tạo lại ảnh không chữ rồi tải lên thay. Không nhờ AI vẽ sản phẩm, người cầm hộp sản phẩm, hay da/cơ thể "trước và sau": chỉ dùng AI cho người, bối cảnh, vấn đề.

**Muốn một cảnh dùng clip thay ảnh (làm ngay trên Studio):**

1. Tạo clip dọc khoảng 8 giây trong Gemini (MP4 hoặc MOV, không có chữ, không vẽ sản phẩm, không vẽ da/cơ thể trước–sau).
2. Mở video trên Studio, kéo xuống mục **Từng cảnh**, ở cảnh muốn thay bấm **Tải clip** (hoặc **Đổi clip**) và chọn file clip. Không cần tự đổi tên file.
3. Đọc câu tóm tắt ở thanh dưới cùng ngay sau khi tải: máy kiểm tra clip luôn và báo sẽ làm gì (dùng phần đầu, chiếu chậm lại, hay nối thêm ảnh dự phòng). Nếu clip hỏng hoặc sai định dạng, máy từ chối ngay để bạn tải lại file gốc. Bấm/chạm vào khung **Clip** để xem thử.
4. Nếu muốn quay lại dùng ảnh: bấm **Bỏ clip** và xác nhận. Ảnh cũ vẫn được giữ làm **Ảnh dự phòng**.
5. **Ảnh/clip lỡ có chữ sẵn:** tích ô **Ảnh/clip đã có chữ sẵn (tắt phụ đề cảnh này)** để phụ đề không đè lên chữ cũ (khuyên dùng: vẫn nên tạo ảnh/clip không chữ để đẹp nhất). Khi bạn tải ảnh hoặc clip mới cho cảnh đó, ô này tự bỏ tích.
6. Nếu thấy khung cảnh báo **"Clip cảnh N không dùng được, video đang dùng ảnh"**: file clip đó không giải mã được khi dựng nên máy đã tự dùng ảnh dự phòng — hãy bấm **Đổi clip** để tải file MP4 khác (hoặc **Bỏ clip**).
7. Làm xong hết các cảnh cần đổi thì bấm **Dựng lại video** **một lần** để áp dụng.

Video có clip hoặc ảnh AI: khung **Chữ đăng kèm video** có badge cam nhắc **Khi đăng: BẬT nhãn "Nội dung do AI tạo"**. Video cũ chưa dựng kiểu mới có dòng nhắc trước nút **Dựng lại video**.

Nếu không thích kiểu mới: nhờ người hỗ trợ kỹ thuật thêm dòng `VIDEO_MOTION=0` vào file `.env`, khởi động lại Studio, rồi dựng lại (video về kiểu ảnh tĩnh cũ). Muốn có tiếng "vút": dòng `VIDEO_SFX=1`.

Dự án xuất sang CapCut (nút **Xuất sang CapCut**) vẫn là kiểu cũ: không có chuyển động, không có clip.

### Bước 5. Duyệt video

Làm xong video, máy **không hỏi gì trên Terminal** nữa mà dừng lại chờ bạn duyệt trên trang Studio (`http://127.0.0.1:8000/studio`, xem mục 3).

> **Nhờ AI marketing xem trước (không bắt buộc, miễn phí):** trong Claude Code, gõ `/video-review`. AI xem từng video đang chờ duyệt rồi ghi nhận xét vào file `marketing-review.md` trong thư mục video: câu mở đầu có giữ chân người xem không, có câu nào nói quá hay không có nguồn không, chữ có bị nút TikTok che không, caption và hashtag ổn chưa. AI chỉ đề xuất. Muốn áp dụng, bạn trả lời đề xuất nào cần sửa, AI sẽ sửa và dựng lại video, nhưng **không tự duyệt**. AI không nghe được giọng đọc, nên bạn vẫn phải tự nghe.

> **Video có người dẫn AI** (mục 4f): phải tick **Đã bật nhãn Nội dung do AI tạo khi đăng** ở thanh Duyệt thì mới Duyệt được.

1. Chọn video có nhãn **Chờ duyệt đăng** ở danh sách bên trái. Video sai ý (sai cảnh, thiếu ý, thừa cảnh) thì bấm **Sửa bố cục** (xem Bước 3b) thay vì làm lại từ đầu.
2. Xem hết video, nghe kỹ giọng đọc. Kiểm tra:
   - Lời nói đúng sự thật, không hứa quá mức, không bịa thông số.
   - Không sai chính tả trên màn hình.
   - Giá đúng, nếu có hiện giá.
3. Chỗ nào chưa đạt thì sửa ngay trên trang:

| Muốn sửa | Sửa ở | Sau đó |
|---|---|---|
| Lời giới thiệu, hashtag khi đăng | **Chữ đăng kèm video** | Bấm **Lưu thay đổi**. Không cần dựng lại |
| Câu mở đầu, giá trên video | **Chữ trên video** *(khi đổi Giá, trang sẽ hiện chữ đọc tiền và nhắc bạn kiểm tra lại Lời giới thiệu & Lời đọc xem có câu nào đang nhắc giá cũ không)* | Bấm **Dựng lại video** (1–2 phút) |
| Chữ nhỏ trên từng cảnh | **Từng cảnh** → Chữ trên màn hình | Bấm **Dựng lại video** |
| Câu giọng nói đọc sai hoặc chưa hay | **Từng cảnh** → Lời đọc | Bấm **Dựng lại video**. Chỉ câu đã sửa được đọc lại |
| Ảnh sản phẩm xấu hoặc sai | **Ảnh sản phẩm** → Thay ảnh | Bấm **Dựng lại video** |

4. Đạt rồi thì bấm **Duyệt & lưu**, xác nhận. Máy sẽ:
   - lưu caption để dán (file `post.txt` trong thư mục video);
   - tự ghi `done` vào Google Sheet;
   - tải cả thư mục lên Google Drive vào `<tên sản phẩm>/<ngày giờ>_<tên>/`, kiểm tra từng file đã lên đủ, rồi **xoá bản trên máy**. Trước khi xoá, máy giữ lại một bản chữ (caption, lời đọc, link Drive, ngày duyệt) để bạn tra lại sau. Trang hiện link thư mục Drive. Nếu tải lên lỗi (mất mạng, chưa kết nối Drive), máy giữ nguyên thư mục, không mất gì.

**Tra lại video đã duyệt** (ví dụ lúc đăng tay cần chép caption, hay tải video về điện thoại):

1. Trên Studio, mở tab **Đã duyệt**. Video đã lên Drive và bị xoá khỏi máy có nhãn **Đã lưu trên Drive** và dòng "Video ở Drive, máy chỉ giữ chữ đăng kèm". Gõ tên sản phẩm vào ô tìm cho nhanh (đang ở tab khác thì trang báo "Có … video khớp ở tab Đã duyệt").
2. Bấm vào video. Trang không có video để xem, chỉ có ngày duyệt, chữ đăng kèm và lời đọc từng cảnh. Không sửa, dựng lại hay xoá được.
3. Bấm **Mở video trên Drive** để tải video về điện thoại, bấm **Chép chữ đăng kèm** rồi dán khi đăng. Nếu trang báo "Chưa có liên kết Drive", mở Google Drive và tìm theo tên thư mục ghi ngay đó.

Video duyệt **trước ngày 12/12/2026** (trước khi có tính năng này) không có bản chữ trên máy nên không hiện trên Studio: chỉ tìm được trên Google Drive.

Nếu sau khi Duyệt, thông báo có dòng `[ARCHIVE_FAILED]`: video **đã** lên Drive, nhưng máy không lưu được bản chữ nên **giữ nguyên** thư mục video trên máy (không xoá). Không cần bấm Duyệt lại (bấm lại có thể tạo thêm một thư mục trùng trên Drive). Báo người kỹ thuật kiểm tra ổ đĩa.

Các bản chữ nằm trong `~/Documents/tiktok_video/_approved/` (hoặc `_approved` trong `VIDEO_ROOT`), mỗi video một thư mục nhỏ, không có video hay ảnh. Máy không tự dọn; muốn bỏ một video khỏi danh sách thì xoá tay thư mục của nó ở đây. Drive không đổi.

**Lượt giọng Gemini:** giọng Gemini miễn phí chỉ có **10 lượt mỗi ngày** cho mọi video, mỗi câu sửa tốn 1 lượt. Trang báo trước số lượt sẽ dùng. Nếu hết lượt, video và giọng cũ vẫn giữ nguyên. Khi đó chọn **Đọc lại toàn bộ bằng giọng miễn phí**, hoặc để mai sửa tiếp. Một video không được trộn hai loại giọng.

Lưu ý: giọng Gemini đôi khi đọc sai chữ, ví dụ "pha" thành "sờ và". Sửa câu đó trong **Lời đọc** (có thể viết lại cho dễ đọc hơn) rồi dựng lại.

Video không đạt và không muốn sửa: cứ để đó, ghi `skip` vào ô `status` trên Sheet. Muốn làm lại từ đầu bằng kịch bản mới: xoá trống ô `status`, chạy lại bước 3.

Video bài tập (nhãn **Chỉ xem**) làm bằng công cụ khác: chỉ xem và chép chữ đăng kèm được, không sửa trên Studio.

> Muốn duyệt kiểu cũ trên Terminal (gõ `y/n`): thêm dòng `APPROVAL_MODE=terminal` vào file `.env`.

**Xoá video khỏi Studio:** mở video → bấm **Xoá video** → xác nhận. Thư mục được chuyển vào `~/Documents/tiktok_video/_trash/` (hoặc `_trash` trong `VIDEO_ROOT`), không xoá hẳn. Muốn lấy lại: kéo thư mục đó về `product/`, `sport/` hoặc `travel/` (nếu có đuôi ngày giờ do trùng tên thì xoá đuôi). Drive, TikTok, Google Sheet không đổi. Máy không tự dọn `_trash`, muốn giải phóng ổ đĩa thì xoá tay.

### Giao diện Studio: tab, khung việc, lọc (DR-0030)

- **Danh sách bên trái**: hàng nút trên cùng lọc theo trạng thái (Nháp / Chờ duyệt / Đã duyệt), hàng dưới lọc theo loại (Tất cả, Sản phẩm, Chủ đề, Du lịch, Bài tập/thơ), mỗi nút có số đếm. Đang lọc thì có dòng "Đang lọc: …". Máy nhớ lựa chọn lần sau.
- **Mở một video**: video nằm ở giữa và đứng yên khi bạn cuộn. Bên phải là các **tab**: **Cảnh** (sửa lời, hình từng cảnh), **Chữ đăng kèm** (tiêu đề, giá, caption), **Nguồn & hình** (chỉ video sản phẩm/du lịch), **Người dẫn**. Sửa ở tab nào cũng bấm **Lưu thay đổi** rồi **Dựng lại video** ở thanh dưới.
- **Khung "Việc cần làm trước khi duyệt"**: liệt kê từng việc còn lại (xác nhận hình, câu AI nghi lệch nguồn, tick nhãn AI…). Bấm một dòng ("Đi tới ›") để nhảy tới đúng chỗ, làm xong dòng đó biến mất. Hết dòng thì nút **Duyệt** sáng. Thanh dưới ghi "Còn N việc trước khi duyệt ↑": bấm để lên khung này.
- **Trên iPhone**: khung việc nằm ngay dưới tên video; khi cuộn xuống sửa chữ, bấm **▶ Xem video** (nút nổi) để quay lên xem. Thanh dưới có thể phải vuốt ngang mới thấy nút **Dựng lại video** (đã ghi nhận, sẽ gọn lại sau).

### Bước 6. Gửi video vào điện thoại

> **App TikTok chưa được duyệt** (bị từ chối, ghi nhận 2026-12-28), nên key Production chưa dùng được. Video bán hàng dùng **cách A**. Video không bán hàng có thể tự đăng qua Buffer (mục 3c). Cách B chỉ dành cho khi app được duyệt.

**Cách A. Chuyển tay (đang dùng)**

1. Trên iPhone, mở app **Google Drive** → thư mục của sản phẩm → tải `video.mp4` về. Hoặc gửi từ Mac sang bằng **AirDrop**.
2. Mở `post.txt` cùng thư mục, copy caption.
3. Mở app TikTok → **+** → **Tải lên** → chọn video → làm tiếp từ mục 3 của Bước 7.

**Cách B. Gửi qua app TT Affiliate (chỉ khi app được duyệt)**

1. Mở bằng **Google Chrome**: [chungkhoantony1983.github.io/tt-affiliate/app.html](https://chungkhoantony1983.github.io/tt-affiliate/app.html)
2. Nếu Chrome hỏi quyền truy cập mạng cục bộ, chọn **Allow**.
3. Bấm **Login with TikTok**, cho phép. Mỗi lần bật lại máy chủ phải đăng nhập lại.
4. Chọn video trong danh sách, bấm phát thử.
5. Bấm **Copy caption**, rồi **Send to TikTok inbox**.
6. Chờ dòng chữ xanh **"Sent. Check the notification…"**.

> TikTok chỉ cho **tối đa 5 video đang chờ đăng trong 24 giờ**. Gửi xong thì đăng luôn, đừng gửi dồn.

### Bước 7. Đăng trên điện thoại

1. Mở app TikTok → **Hộp thư** → thông báo *"Video của bạn từ TT Affiliate đã sẵn sàng"*.
2. Bấm vào, bấm **Tiếp**.
3. Dán caption, lấy từ `post.txt` hoặc đã copy ở bước 6. TikTok cho tối đa 5 hashtag.
4. **Thêm liên kết → Sản phẩm** → chọn đúng sản phẩm trong showcase.
5. **Cài đặt khác** → **bật nhãn "Nội dung do AI tạo"**. Bắt buộc, vì giọng đọc và hình nhân vật do AI tạo.
6. Chọn **Mọi người** được xem, bấm **Đăng**.

### Bước 8. Ghi kết quả

Sau 48 giờ, mở `TODO.md`, mục **4. Nhật ký video đã đăng**, thêm một dòng: ngày, sản phẩm, hoa hồng, kiểu hook, thời lượng, lượt xem, lượt bấm giỏ hàng, số đơn.

---

## 4b. Video bài tập hằng ngày (không bán hàng)

Mỗi ngày 1 video, đi lần lượt theo giáo trình `content/exercise_curriculum.json`: Bát Đoạn Cẩm, rồi Thái Cực Quyền 24 thức. Lời đọc và chữ trên màn hình lấy nguyên văn từ giáo trình, không cho AI viết lại. Giọng nam Hà Nội.

Mọi chuỗi bài đều theo cùng một khung:

| Thứ tự | Video | Nội dung |
|---|---|---|
| 1 | **Mở đầu** | Gợi tò mò: nguồn gốc, dành cho ai, 1–2 điểm nổi bật có nguồn, tập khi nào cho hợp |
| 2 | **Từng động tác** | Mỗi ngày 1 động tác: chuẩn bị, từng bước, số lần, lưu ý |
| 3 | **Tổng kết** | Điểm lại mọi động tác liền một mạch, không quá 3 phút |

Chuỗi mới phải soạn đủ cả ba phần trong giáo trình và được duyệt trước, máy mới làm. Số liệu trong video mở đầu phải có nguồn, ghi ở mục `_sources`.

**1. Chạy lệnh:**
```bash
.venv/bin/python demo.py --exercise
```

**2. Hình:** máy tự vẽ, bạn không phải tạo clip. Nhân vật là ông cụ nét mực tập trên cuộn giấy cổ (DR-0036), tay chân đi đúng từng bước trong giáo trình. Lần đầu mỗi bài mất thêm khoảng một phút để vẽ.

Chuỗi bài mới (ví dụ Thái Cực Quyền) phải được soạn thêm động tác trong `ink_figure.py`; nhờ Claude làm sau khi bạn duyệt giáo trình.

**3. Duyệt:** hiện tại video bài tập **vẫn duyệt trên Terminal**: máy mở video và hỏi `y/n` ngay trong cửa sổ đang chạy lệnh (sắp chuyển lên Studio, việc #119). Gõ `y` thì máy đánh dấu video đó đã làm và tải lên Drive vào `video_output/Bài tập - Bát Đoạn Cẩm/`. Gõ `n` thì sửa xong chạy lại không tốn lượt đọc giọng:
```bash
.venv/bin/python demo.py --exercise-rerender storage/videos/<thư mục vừa tạo>
```
Lệnh này cũng vẽ lại hình theo bản động tác mới nhất. Bước nào nhìn chưa đúng thì báo Claude số bài và số bước.

**Nghe kỹ con số.** Giọng AI có thể đọc sai số, ví dụ "mười bảy" thành "mười bảy nghìn". Câu nào có số phải nghe lại.

**4. Đăng:** như video sản phẩm, nhưng **không gắn sản phẩm**. Vẫn bật nhãn **"Nội dung do AI tạo"**.

Clip bài tập đã làm được giữ trong `storage/clips/`, không bị xoá sau khi đăng.

---

## 4c. Video du lịch (tiếng Anh)

Mỗi video trả lời **một câu hỏi thật của du khách** về Việt Nam (visa, đi lại, văn hoá, ẩm thực). Giọng Mỹ, phụ đề tiếng Việt, mọi câu đều có nguồn chính thức. **Không bán hàng**, không gắn sản phẩm.

### Chuẩn bị (làm một lần)

1. Mở Google Sheet, chọn **Tệp → Nhập → Tải lên**, chọn file `content/travel/seed-questions.csv` (30 câu hỏi đầu).
2. Ở bước nhập, chọn **"Chèn các hàng mới vào trang tính hiện tại"** nếu đang đứng ở tab `Travel` trống. Nếu chưa có tab, chọn **"Chèn trang tính mới"** rồi đổi tên tab thành `Travel`.
3. Tên tab phải là `Travel`. Muốn đặt tên khác thì nhờ người phụ trách kỹ thuật đặt `TRAVEL_TAB` trong `.env`.
4. Cột `notes` là ghi chú nội bộ cho mình, không lên video. Đọc kỹ trước khi làm hàng đó.

### Tạo video

**Cách 1 (trên Studio, không gõ lệnh):** **+ Tạo video mới** → ô **Du lịch Việt Nam**, rồi chọn một trong hai:

- **Nhập câu hỏi mới** (không cần Google Sheet): gõ **Câu hỏi của khách du lịch (tiếng Anh)**, chọn **Nhóm chủ đề**, rồi điền **Link nguồn chính thức** (mỗi dòng một link) hoặc **Thông tin tự chép từ trang chính thức** (theo mẫu `câu tóm tắt | câu chép nguyên văn | link`, xem mục "Trang chặn máy tải" bên dưới). Phải có ít nhất một trong hai, máy không tự tìm nguồn. Studio báo ngay nếu link không thuộc danh sách nguồn tin cậy, hoặc thuộc trang chặn máy tải (lúc đó chép tay câu cần dùng). **Tuỳ chọn thêm** (thu gọn): loạt video, cách mở đầu, ghi chú cho AI.
- **Chọn từ tab Travel**: chọn câu hỏi trong danh sách (các dòng tab Travel còn trống ô `status`).

Bấm **Tạo video du lịch**. Máy làm luôn tới khi video vào mục **Chờ duyệt** (vài phút), không có bước soạn bố cục, không tốn lượt Gemini. Nếu máy báo **Chưa tạo được video** (thường do không có câu nào khớp nguyên văn trang nguồn), chữ bạn đã nhập vẫn còn trong form: sửa link hoặc thêm thông tin tự chép rồi bấm lại.

Video tạo bằng câu hỏi mới **không** thêm dòng vào tab Travel. Nếu câu hỏi giống hệt một dòng tab Travel còn trống `status`, dòng đó tự chuyển sang `review` để lịch 07:00 không làm lại. Lịch 07:00 chỉ đếm video chờ duyệt theo tab Travel, nên không thấy video tạo bằng câu hỏi mới.

**Cách 2 (lệnh):** chạy lệnh trong cửa sổ Terminal thứ hai (mục 4, bước 3), vẫn đang ở thư mục dự án. Mỗi lần chạy ra **một video**:
```bash
.venv/bin/python demo.py --travel --sheet
```
Muốn chọn điểm đến hoặc đối tượng khác với mặc định (hiện là `vn` và `en-us`):
```bash
.venv/bin/python demo.py --travel --sheet --destination vn --audience en-us
```
Máy lấy hàng đầu tiên có `status` trống, tải trang nguồn, kiểm câu trích, viết kịch bản, tìm hình đúng món cho từng cảnh (chỉ Pixabay, Pexels, Wikimedia), đọc giọng miễn phí (edge-tts, không tốn lượt Gemini), dựng video rồi dừng. Cảnh nào không tìm được hình đúng thì máy làm **thẻ chữ** (nếu cảnh đó không được dùng ảnh AI, xem "Thẻ chữ" bên dưới) hoặc hiện tấm thẻ tối **"Thiếu hình cảnh N"**: máy không lấy bừa. Mở Studio để làm tiếp (xem "Hình từng cảnh" bên dưới).

Video nay kể như một câu chuyện ngắn. Trên Studio mỗi cảnh có nhãn: **Mở đầu** (câu hỏi), **Chuyển ý** (câu nối, không có dữ kiện), **Trả lời** (dữ kiện có nguồn), **Hẹn tập sau** (chỉ có ở video thuộc series), **Kết**.

### Đọc đối chiếu lời với câu trích (bắt buộc, mọi video)

Máy kiểm được **con số**, nhưng **không** kiểm được tên món, nguyên liệu, rau. Lần thử 2026-11-30 máy vẫn viết ra những thứ trang nguồn không nói ("sốt vang / beef" trong bánh mì, "meatballs" trong bún chả, "mint" trong phở). Vì vậy trước khi Duyệt:

1. Mở từng cảnh **Trả lời** trên Studio, đặt lời đọc cạnh **câu trích** của dữ kiện cảnh đó.
2. Mỗi tên món, nguyên liệu, con số, chữ "luôn / thường / hiếm khi" trong lời đọc phải có trong câu trích. **Không có thì sửa hoặc xoá chữ đó**, bấm **Lưu**, rồi **Dựng lại video**.
3. Cảnh **Chuyển ý** và **Hẹn tập sau** không được có dữ kiện, con số hay lời khen ("ngon nhất", "chuẩn vị").
4. Chữ trên màn hình phải cùng ý với lời đọc (cảnh cuối hay bị lệch). Câu mở đầu là câu hỏi thì phải có dấu **"?"**.

Chưa đọc đối chiếu xong thì **chưa Duyệt**, kể cả khi mọi hình đã xác nhận.

### Thẻ chữ (cảnh không có hình phù hợp)

Với visa, hộ chiếu, giấy tờ… máy không được dùng ảnh AI và thường không có ảnh thư viện đúng. Khi đó máy làm **thẻ chữ**: chữ to trên nền đồ hoạ (vd "Single entry: $25"), dưới có tên nguồn và "Info as of <tháng năm>". Cảnh mở đầu thiếu hình thì thành **thẻ câu hỏi** (chỉ có câu hỏi, không có dòng nguồn).

- Trên Studio cảnh đó có chip **Thẻ chữ**. Mỗi video có **tối đa 2 thẻ** cho cảnh Trả lời; cảnh thứ 3 trở đi vẫn "Thiếu hình".
- Hỏi: **"Chữ và con số trên thẻ có đúng với câu trích bên dưới không?"** Đúng thì bấm **Dùng thẻ chữ này**.
- Muốn sửa chữ: sửa ô **Chữ trên thẻ (tối đa 8 từ)**, **Lưu**, **Dựng lại video**, rồi bấm xác nhận lại. Chữ có con số không có trong câu trích thì máy tự dùng lời đọc thay.
- Không muốn thẻ: bấm **Không dùng thẻ chữ** (có hộp hỏi lại). Cảnh quay về "Thiếu hình" và video không Duyệt được tới khi có hình khác. Chưa có nút bật lại thẻ.

### Series (nhiều video nối nhau)

- Video thuộc series có cảnh **Hẹn tập sau** (vd "Next time: …") ở cuối. Chọn series bằng cột `series` của tab Travel: điền mã, vd `pho-north-south` cho câu phở Bắc/Nam. Để trống = video lẻ.
- Chỉ dùng series khi **video tập sau đã có lịch làm**. Đừng đăng video hẹn một tập chưa có.
- Tạo series mới (lời hẹn, câu mở đầu): nhờ người phụ trách kỹ thuật thêm file trong `content/travel/series/`.
- Tab Travel cũ chưa có cột `series` vẫn chạy bình thường. Muốn dùng series thì thêm cột tên `series` ở cuối hàng tiêu đề.

### Quy trình 1 video mỗi ngày

1. Chọn câu của ngày theo "Lịch tuần đầu" bên dưới. Máy lấy **hàng đầu tiên có `status` trống**, nên kéo hàng câu đó lên ngay dưới hàng tiêu đề (hoặc điền `status` cho các hàng đứng trước nó).
2. Chạy `.venv/bin/python demo.py --travel --sheet`, chờ máy dừng.
3. Mở Studio, xác nhận từng hình / thẻ chữ.
4. **Đọc đối chiếu lời với câu trích** (mục trên).
5. Làm checklist "Trước khi bấm Duyệt", rồi **Duyệt & lưu**, đăng như hướng dẫn cuối mục này.
6. Máy báo lỗi giọng đọc (edge-tts chập chờn, `NoAudioReceived` hoặc hết giờ chờ): chờ vài phút rồi chạy lại lệnh, không tốn tiền.

### Cho máy tự làm mỗi sáng (không bắt buộc)

Máy tự làm **1 video du lịch lúc 07:00** mỗi ngày, tới **Chờ duyệt** rồi dừng. Máy **không** tự duyệt, không tải Drive, không gửi TikTok.

- Bật (làm một lần, nhờ người phụ trách kỹ thuật nếu ngại gõ lệnh): `.venv/bin/python scripts/travel_daily.py --install`. Tắt: thay `--install` bằng `--uninstall`. Xem trước hôm nay máy sẽ làm câu nào mà chưa làm thật: `--dry-run`.
- Máy lấy câu hỏi đầu tiên còn trống `status` trong tab Travel, như khi chạy tay.
- Đang có từ **2 video du lịch Chờ duyệt** trở lên thì hôm đó máy không làm thêm, chỉ hiện thông báo góc màn hình. Duyệt bớt thì hôm sau máy làm tiếp.
- Tab **Lich dang** (cùng file Google Sheet): dòng có ngày đăng là hôm nay thì máy hiện thông báo "Hôm nay đăng: <giờ> <câu hỏi>". Làm xong video cho một câu có trong tab này, máy ghi tên thư mục vào cột `video_folder` và đổi `status` thành `made`.
- Lúc 07:00 máy đang ngủ thì làm khi máy thức dậy. Nhật ký ở `storage/studio-logs/travel-daily-*.log`.

### Lịch tuần đầu

| Ngày | Câu hỏi (cột `question`) | Ghi chú |
|---|---|---|
| 1 | What's inside a Vietnamese banh mi? | Đọc kỹ nhân bánh, máy từng bịa "sốt vang / beef" |
| 2 | What is bun cha? | Máy từng bịa "meatballs" |
| 3 | What should I wear to temples in Vietnam? | |
| 4 | What's the difference between Northern and Southern pho? | Series `pho-north-south`. Lời hẹn tập sau nói tới video chưa có: xoá cột `series` hoặc đợi có video tập sau. Máy từng bịa "mint" |
| 5 | Is it easy to find vegetarian food in Vietnam? | |
| 6 | How do you say hello and thank you in Vietnamese? | Nghe kỹ "xin chào", "cảm ơn"; cách đọc đang chờ chốt |
| 7 | Do you tip in Vietnam? | Chưa chạy thử. Lỗi hoặc thiếu nguồn thì làm câu dự phòng: **How do you call a waiter in Vietnam?** |

Không làm trong tuần đầu: câu ăn hàng rong (đã bỏ), câu "cheers" (máy viết chưa ổn định).

### Hình từng cảnh: tải ảnh AI và xác nhận hình

Video du lịch chỉ **Duyệt** được khi bạn đã xem và xác nhận **từng hình**. Máy chỉ tìm theo tên món, nên vẫn có thể lấy nhầm ảnh: ly cà phê thay cho bánh mì, ảnh lộ tên quán.

**Nhãn trên Studio:**

| Nhãn | Nghĩa | Việc cần làm |
|---|---|---|
| **Cần ảnh** | Còn cảnh "Thiếu hình" | Tải ảnh AI (bước A), ảnh bạn tự chụp (bước A2) hoặc đổi **Chủ đề hình** |
| **Cần xem hình** | Đủ hình, nhưng còn cảnh bạn chưa xác nhận | Xem từng hình (bước B) |
| **Chờ duyệt đăng** | Đã xác nhận hết | Kiểm checklist bên dưới rồi Duyệt |

**A. Tải ảnh AI cho cảnh thiếu hình** (miễn phí, làm bằng Gemini app):
1. Ở cảnh có chip **Thiếu hình**, bấm **Chép gợi ý tạo ảnh AI**.
2. Mở gemini.google.com, dán gợi ý, chờ ảnh, tải ảnh về máy.
3. Quay lại Studio, ở **đúng cảnh đó** bấm **Thêm ảnh cho cảnh này** → **Ảnh AI** và chọn ảnh vừa tải.
4. Làm đủ mọi cảnh thiếu, rồi mới bấm **Dựng lại video**, chỉ bấm **một lần**.
- Chỉ tải ảnh bạn tự tạo bằng Gemini. Không tải ảnh lấy trên mạng (bản quyền).
- Mỗi video tối đa **4 ảnh AI**.
- Có cảnh không cho tải ảnh AI (nút **Ảnh AI** bị mờ, có ghi lý do). Đó là cảnh có Chủ đề hình là địa danh, quán, người hoặc giấy tờ (vd "Ha Noi"). Dùng **ảnh bạn tự chụp** (bước A2), hoặc sửa ô **Chủ đề hình** thành tên món bằng tiếng Anh (vd `pho`), bấm **Lưu**, rồi **Dựng lại video**.
- Tải nhầm ảnh: bấm **Bỏ ảnh này**.

**Chọn loại hình theo cảnh:**

| Cảnh nói về | Nên dùng |
|---|---|
| Giấy tờ: visa, hộ chiếu, vé, tờ khai | **Thẻ chữ** máy tự làm. Hoặc ảnh bạn tự chụp, nhưng phải che hết số giấy tờ, tên, ảnh mặt trước khi tải |
| Địa danh, sân bay, đường phố, quán | **Ảnh bạn tự chụp**, hoặc hình máy tự tìm. Không dùng được ảnh AI |
| Món ăn, đồ vật | Hình máy tự tìm, **ảnh bạn tự chụp**, hoặc ảnh AI |

**A2. Thêm ảnh bạn tự chụp** (miễn phí, cảnh nào cũng được trừ cảnh cuối):
1. Ở cảnh cần ảnh, trong khối **Ảnh của cảnh**, bấm **Thêm ảnh cho cảnh này** → **Ảnh tôi tự chụp**.
2. Đọc và tick ô **"Tôi tự chụp ảnh này (không lấy trên mạng, không lấy của người khác)…"**.
3. Trả lời câu **"Ảnh có số giấy tờ, tên người, mặt người nhìn rõ, tên quán hay số điện thoại không?"**. Chọn **Không có** thì nút **Chọn ảnh từ máy** mới bấm được. Có thì che hoặc cắt phần đó trên điện thoại trước rồi tải lại.
4. Chọn ảnh (JPG, PNG, WEBP hoặc HEIC, tối đa 15 MB). Máy tự xoay đúng chiều, xoá vị trí GPS trong ảnh và thu nhỏ ảnh.
5. Bấm **Dựng lại video**, rồi xem hình và bấm **Dùng hình này** (bước B).
- Cảnh visa, hộ chiếu hiện khung đỏ nhắc che thông tin cá nhân: đọc kỹ trước khi tải.
- Ảnh nhỏ hoặc chụp ngang: máy báo vàng vì ảnh sẽ bị cắt nhiều trong khung dọc. Nên chụp dọc.
- Không giới hạn số ảnh tự chụp. Từ ảnh thứ 5 máy nhắc nhẹ: video nhiều ảnh tĩnh dễ bị lướt qua.
- **Thay ảnh**: bấm **Thay ảnh** (máy hỏi lại), làm lại các bước trên; phải bấm **Dùng hình này** lại sau khi dựng.
- **Bỏ ảnh này**: máy nói trước cảnh sẽ quay về gì (hình tự tìm, thẻ chữ, hoặc Thiếu hình), rồi bấm **Dựng lại video**.
- Mỗi cảnh chỉ một ảnh bạn tải lên: tải ảnh AI thì ảnh tự chụp của cảnh đó bị xoá, và ngược lại.
- Video có ảnh tự chụp: khi đăng, **dán dòng "Some photos taken by the creator." vào cuối caption** (có sẵn trong `post.txt`, mục "GHI CÔNG ẢNH", và Studio nhắc).
- Video du lịch bản cũ (chưa có ô Chủ đề hình) không nhận ảnh tự chụp: tạo lại từ Sheet.
- Báo lỗi "ảnh tự chụp đã bị đổi ngoài Studio": ở cảnh đó bấm **Thay ảnh** và tải lại ảnh (hoặc **Bỏ ảnh này**), rồi **Dựng lại video**. Đừng sửa file ảnh trực tiếp trong thư mục video.

**B. Xác nhận từng hình** (mỗi cảnh, trừ cảnh cuối vì cảnh cuối dùng lại hình cảnh 1):
1. Nhìn hình lớn và dòng **"Hình phải cho thấy: …"** bên cạnh. Bấm vào hình để xem to.
2. Tự hỏi ba câu: **Món được nói tới có phải thứ chính trong hình không? Có tên quán, số điện thoại hay chữ lạ không? Có nhìn rõ mặt ai không?**
3. Hình ổn thì bấm **Dùng hình này**.
4. Hình sai thì bấm **Hình sai, đổi hình khác**. Máy lấy ảnh khác (miễn phí) và dựng lại cả video, mất vài phút; ảnh đã loại không bao giờ quay lại. Hết ảnh để đổi thì cảnh thành "Thiếu hình": làm như bước A.
- Ảnh AI và ảnh tự chụp của bạn cũng phải bấm **Dùng hình này**, vì AI có thể vẽ sai (vd phở Bắc lại có giá đỗ). Với ảnh tự chụp, Studio hỏi lại: ảnh có số giấy tờ, tên người, mặt nhìn rõ, tên quán hay số điện thoại không? Có thì bấm **Bỏ ảnh này**, che rồi tải lại.
- Ảnh vừa tải mà chưa **Dựng lại video** thì nút **Dùng hình này** bị khoá.
- Ảnh bạn tải lên không có nút **Hình sai, đổi hình khác**: sai thì bấm **Bỏ ảnh này** hoặc **Thay ảnh**.
- Hình đổi (đổi ảnh, tải ảnh mới, đổi Chủ đề hình) thì phải xác nhận lại cảnh đó.
- Không có cách xác nhận bằng lệnh Terminal: `--skip-approval` cũng không bỏ qua được bước này.
- Video du lịch tạo bằng bản cũ, trước khi có Chủ đề hình (vd video phở có cối xay gió), **không Duyệt được**, nút ghi "Chỉ xem lại". Muốn đăng thì tạo lại từ Sheet. Lưu ý: trong danh sách, video này vẫn mang nhãn "Chờ duyệt đăng" (lỗi hiển thị nhỏ, đã ghi lại).

### Cột `status` của tab Travel

| Giá trị | Nghĩa | Việc cần làm |
|---|---|---|
| trống | Cần làm | Chạy lệnh trên |
| `needs_images` | Có cảnh thiếu hình | Tải ảnh AI, ảnh tự chụp hoặc đổi Chủ đề hình trên Studio (mục trên) |
| `review` | Video đã dựng, chờ xem hình và duyệt | Xác nhận từng hình rồi Duyệt trên Studio |
| `needs_sources` | Không đủ nguồn để trả lời có căn cứ | Xem bên dưới |
| `done` | Đã duyệt và tải lên Drive | Không làm gì |
| `skip` | Bỏ qua | Không làm gì |

**Khi `needs_sources`:** đọc Terminal xem thiếu gì. Thêm một trang nguồn chính thức vào cột `source_urls` (mỗi link một dòng) hoặc điền cột `facts_manual` (xem dưới), rồi **xoá chữ `needs_sources`** trong cột `status` và chạy lại.

### Cột `facts_manual`: dán tay khi trang chặn tải tự động

Một số trang chính thức (ví dụ `travel.state.gov`) chặn máy tải. Bạn mở trang bằng trình duyệt, chép câu cần dùng. Mỗi dòng một dữ kiện, ba phần ngăn bằng dấu `|`:

```
claim | quote | url
```

Ví dụ một ô có hai dòng (bấm Alt+Enter, hoặc Ctrl+Enter trên Mac, để xuống dòng trong ô):

```
US citizens need a visa to enter Vietnam | U.S. citizens need a visa to enter Vietnam for any purpose. | https://travel.state.gov/content/travel/en/international-travel/International-Travel-Country-Information-Pages/Vietnam.html
E-visa is valid for up to 90 days | The e-visa is valid for up to 90 days. | https://travel.state.gov/content/travel/en/international-travel/International-Travel-Country-Information-Pages/Vietnam.html
```

- `claim`: ý ngắn bằng tiếng Anh.
- `quote`: **phải là nguyên văn một câu có trên trang**, chép từng chữ, không rút gọn, không dịch. Máy so với trang khi có thể; câu bịa hoặc sửa là sai nguồn.
- `url`: link `https` của trang chính thức, thuộc nguồn cho phép của điểm đến.
- Dòng thiếu phần hoặc `quote` quá ngắn sẽ bị bỏ, Terminal có báo.

**Video visa người Mỹ (hàng đầu tiên của `seed-questions.csv`):** hai trang vietnam.travel không có câu nào nói thẳng "người Mỹ cần visa". Làm như sau: mở trang Vietnam trên `travel.state.gov` bằng Chrome, tìm câu về visa, chép **nguyên văn** vào `facts_manual` theo dạng trên, rồi chạy lệnh tạo video. Thiếu bước này thì kết quả đúng là `needs_sources`.

### Máy soát lời với câu trích (nhãn "Cần xem lời")

Sau khi viết kịch bản và mỗi lần dựng có chữ đổi, máy nhờ AI (Groq, miễn phí) đọc lời cảnh trả lời và caption, so với câu trích. Máy **chỉ báo, không tự sửa**.

- Video có nhãn **"Cần xem lời"**: cạnh "Câu trích" có dòng cảnh báo (cụm từ + lý do). Nút **Duyệt** bị chặn tới khi bạn xử lý từng cảnh báo:
  - Lời sai: sửa lời (hoặc caption), bấm **Lưu**, rồi **Dựng lại video**. Sửa caption cũng phải dựng lại thì mới Duyệt được.
  - Đã đối chiếu, lời đúng với câu trích: bấm **Đúng rồi, giữ nguyên**. Nếu báo "Cảnh báo đã đổi, tải lại trang" thì tải lại trang và xem lại.
- Dòng **"Chưa soát được lời với câu trích"**: AI không trả lời được. Không chặn Duyệt, nhưng bạn phải tự đối chiếu, hoặc bấm **Dựng lại video** để máy soát lại.
- AI có thể **sót** (nhất là khi lời bỏ mất "often", "typically", "may") và có thể báo nhầm. Không có cảnh báo không có nghĩa là lời đúng: vẫn làm bước (c) bên dưới.

### Checklist trên Studio trước khi bấm Duyệt

Video du lịch **chưa kiểm hết thì chưa Duyệt**. Trên Studio xem mục **Dữ kiện và nguồn** và **Hình và bản quyền**.

- [ ] **(a) Nguồn:** bấm từng link nguồn, so câu trích với trang thật. Đặc biệt kỹ với **visa, phí, sức khoẻ, luật**.
- [ ] **(b) Ngày kiểm:** "kiểm ngày" không quá 30 ngày, không có nhãn **"Quá 30 ngày"**.
- [ ] **(c) Con số và tên món:** mọi con số, tên món, nguyên liệu trong lời đọc, phụ đề, thẻ chữ và caption đều có trong câu trích (mục "Đọc đối chiếu" ở trên). Từ rào đón của câu trích ("often", "may", "up to") còn giữ. Không còn cảnh báo **"Cần xem lời"**.
- [ ] **(d) Hình và bản quyền:** đã bấm **Dùng hình này** (hoặc **Dùng thẻ chữ này**) cho mọi cảnh (mục "Hình từng cảnh"); credits đủ tác giả và giấy phép; **xem video** để chắc hình đúng món, đúng địa điểm.
- [ ] **(e) Nghe tên Việt:** Studio liệt kê các từ máy đọc theo cách riêng (vd `Pho → fuh`). Nghe đúng các cảnh đó: chữ Pho phải nghe giống "phở". Nghe cả Hội An, Huế… Nếu sai, gửi người phụ trách kỹ thuật tên từ và tên video. Người đó sẽ thêm cách đọc đúng vào `content/travel/destinations/vn.json`, mục `pronunciations`.
- [ ] **(f) Caption:** không có hashtag bán hàng, không kêu gọi mua.
- [ ] **(g) Màn hình cuối:** có tên nguồn và dòng **"Info as of <tháng năm>"**. Video về visa, sức khoẻ, luật phải có dòng **"Check the official site before you go"**.

Nếu Studio hiện khung cảnh báo có dữ kiện bị ẩn: **Nhờ người phụ trách kỹ thuật kiểm tra, hoặc xoá trạng thái trong tab Travel và tạo lại video.** Đừng duyệt khi chưa kiểm lại nguồn.

Sửa chữ hoặc số thì bấm **Lưu**, rồi **Dựng lại video**, rồi mới **Duyệt & lưu**. Sau khi duyệt, đăng như mục 4 (bước 6, 7) nhưng **không gắn giỏ hàng** và vẫn bật nhãn "Nội dung do AI tạo" (bắt buộc: giọng máy, và ảnh AI nếu có; `post.txt` ghi rõ cảnh nào). Nếu video có ảnh CC BY / CC BY-SA, dán phần credits trong `post.txt` vào bình luận ghim.

### Giới hạn

- Dữ kiện dễ đổi (visa, phí, giá, luật) chỉ dùng được **30 ngày** kể từ ngày kiểm. Quá hạn thì Studio không cho Duyệt (xem mục 6).
- Chỉ dùng giọng edge-tts miễn phí, không tốn lượt Gemini. Chi phí thêm: $0.

---

## 4d. Video bài tập, mẹo, kiến thức tạo trên Studio (không bán hàng)

Dùng khi muốn làm một video lẻ (ví dụ "Bát Đoạn Cẩm cho dân văn phòng", một mẹo nhà bếp) mà không cần gõ lệnh. AI viết lời đọc từ **kịch bản sườn** của bạn; video **chỉ dùng ảnh**, không dùng clip động tác. Chuỗi bài tập hằng ngày theo giáo trình (mục 4b) vẫn làm như cũ.

1. Studio → **+ Tạo video mới** → ô **Bài tập, mẹo, kiến thức**.
2. Điền:
   - **Tên chủ đề** (bắt buộc).
   - **Người xem là ai** (không bắt buộc), ví dụ "dân văn phòng hay mỏi vai".
   - **Kịch bản sườn** (bắt buộc): **mỗi dòng là một cảnh**. Dòng đầu mở video, dòng cuối kết video. Viết ý, không cần viết lời đọc. Từ 2 đến 12 dòng; trang đếm "5 dòng = 5 cảnh".
   - **Điều cần tránh / lưu ý**: tên hoặc sườn có chữ "tập" thì ô này điền sẵn "Bài vận động nhẹ, không phải phương pháp chữa bệnh." (sửa được). Máy làm đúng lưu ý này khi viết lời.
   - **Ảnh minh hoạ** (không bắt buộc, tối đa 10). Không có ảnh thì video dùng nền trơn.
   - **Giọng đọc**: Tự chọn / Nam / Nữ; **Giọng miễn phí** (mặc định, không tốn lượt) hoặc **Giọng Gemini** (tốn 1 lượt mỗi cảnh).
3. Bấm **Viết kịch bản**, rồi làm **Bước 3b** (soạn bố cục, dựng) và **Bước 5** (duyệt) như video sản phẩm.

Khác video sản phẩm: không có cảnh "bấm giỏ hàng", không có giá, `post.txt` không có bước gắn sản phẩm, không xuất CapCut. Khi đăng **không** gắn sản phẩm. Vẫn bật nhãn **"Nội dung do AI tạo"**.

Video du lịch tạo được trên Studio bằng ô **Du lịch Việt Nam** (xem mục 4c, "Tạo video").

---

## 4e. Video thơ Đường – Tống (không bán hàng)

Video giải nghĩa một bài thơ: bàn tay viết chữ và vẽ trên nền giấy, giọng nam miền Bắc (edge-tts, miễn phí, không tốn lượt Gemini). Danh sách bài thơ do người phụ trách kỹ thuật soạn sẵn trong `content/poetry/poems.json`, máy không tự viết nội dung.

Chạy trong cửa sổ Terminal thứ hai, ở thư mục dự án:
```bash
.venv/bin/python poetry.py --list                    # xem các bài và bài nào đã có video
.venv/bin/python poetry.py --next                    # làm bài đầu tiên chưa có video
.venv/bin/python poetry.py --poem <mã bài>           # làm một bài cụ thể (mã lấy từ --list)
.venv/bin/python poetry.py --poem <mã bài> --force   # làm lại bài đã có video
.venv/bin/python poetry.py --drive                   # tải mọi video thơ lên Google Drive (thư mục sport/)
```

- Video nằm ở `~/Documents/tiktok_video/sport/<ngày giờ>_tho-<mã bài>/` (có `video.mp4`, `post.txt`). Trên Studio, video thơ mang nhãn **Chỉ xem**: xem và xoá được, không có nút Duyệt, nên tự xem kỹ trước khi đăng.
- `--drive` không xoá bản trên máy; video đã có trên Drive thì bỏ qua.
- Đăng như video bài tập: **không** gắn sản phẩm, bật nhãn **"Nội dung do AI tạo"**, caption lấy trong `post.txt`.

---

## 4f. Người dẫn AI trong video (không bắt buộc)

Người dẫn là một nhân vật do AI tạo, hiện trong video sản phẩm, chủ đề hoặc du lịch. Có hai kiểu:

| Kiểu trên Studio | Trông thế nào | Tốn tiền? |
|---|---|---|
| **Ô góc (ảnh tĩnh, miễn phí)** | Ảnh tròn nhỏ của nhân vật ở góc màn hình | Không |
| **Xen kẽ (người dẫn nói)** | Người dẫn mấp máy môi theo lời đọc, toàn màn hình ở đầu video và vài đoạn đầu chương, chia đôi màn hình ở cảnh 2 | Có, trả cho Hedra (dịch vụ làm môi khớp tiếng), chỉ khi bạn bấm nút và xác nhận |

Hiện tại **chưa nạp tiền Hedra** nên kiểu Xen kẽ chưa tạo được người dẫn nói, video tự dùng ô góc. Dùng ô góc thì không tốn gì.

### Chuẩn bị (làm một lần)

1. Chép ảnh nhân vật vào thư mục `~/Documents/tiktok_video/_nguoi_dan/<mã nhân vật>/`, **giữ nguyên tên file**, không sửa ảnh:

| Mã nhân vật | Dùng cho | Ảnh |
|---|---|---|
| `chang-trai-san-pham` | Video sản phẩm giọng nam | `IMG_6594.png`, `IMG_6600.png`, `IMG_6606.png` |
| `co-trung-nien` | Video bài tập, mẹo, kiến thức (giọng nữ) | `IMG_6593.png`, `IMG_6602.png`, `IMG_6607.png` |
| `co-gai-du-lich` | Video du lịch giọng nữ | `IMG_6595.png`, `IMG_6605.png` |
| `chu-khi-cong` | Video bài tập hằng ngày (chưa bật được trên Studio) | `IMG_6604.png`, `IMG_6608.png` |

2. Mở một video trên Studio, xem khung **Người dẫn AI**: chọn nhân vật thì phải thấy ảnh nhỏ. Thấy *"Máy chưa có ảnh của nhân vật này (hoặc ảnh đã bị đổi)"* thì ảnh chép sai chỗ, sai tên, hoặc đã bị sửa.

Muốn thêm nhân vật mới: nhờ người phụ trách kỹ thuật dùng lệnh `/nguoi-dan them`.

### Bật người dẫn cho một video

1. Studio → mở video → khung **Người dẫn AI**.
2. **Nhân vật**: chọn trong danh sách (chỉ hiện nhân vật hợp loại video). Chọn **Không dùng người dẫn** để tắt.
3. Bấm một ảnh nhỏ để chọn ảnh, rồi chọn **Kiểu**: **Ô góc (ảnh tĩnh, miễn phí)** hoặc **Xen kẽ (người dẫn nói)**.
4. Bấm **Dựng lại video**. Bước này không tốn tiền.

Thông báo có thể gặp:

| Thông báo | Nghĩa và cách làm |
|---|---|
| *Giọng đọc của video là giọng nam, còn nhân vật này là nữ…* (hoặc ngược lại) | Người dẫn sẽ không hiện. Chọn nhân vật khác hoặc tắt. Máy không tự đổi giọng. Video du lịch mặc định giọng nam nên cô gái du lịch thường không hiện |
| *Chưa xác định được giọng đọc của video này là nam hay nữ…* | Người dẫn có thể không hiện. Chọn Ô góc rồi Dựng lại để xem thử |
| *Chưa dùng được người dẫn nói, video dùng ô góc.* | Máy chưa cài Hedra (bình thường lúc này). Video dùng ô góc, miễn phí |
| *Đang dùng ô góc vì chưa tạo người dẫn nói.* (cạnh nút Duyệt) | Bạn chọn Xen kẽ nhưng chưa tạo người dẫn nói. Duyệt được, video có ô góc |
| *Người dẫn đang nói như đã trải nghiệm hoặc khuyên mua…* (kèm số cảnh và câu) | Người dẫn AI không được nói "mình đã dùng", "mình hay bị", "mình khuyên bạn mua", "I visited"… Sửa các câu được nêu, bấm **Lưu**, **Dựng lại video**. Chưa sửa thì không Duyệt được |

### Duyệt video có người dẫn

Ở thanh Duyệt có ô **Đã bật nhãn Nội dung do AI tạo khi đăng**. Phải tick ô này thì nút Duyệt mới bấm được. Khi đăng trên điện thoại, **bắt buộc** bật nhãn **"Nội dung do AI tạo"** (trong Cài đặt khác). `post.txt` cũng có dòng nhắc này.

### Tạo người dẫn nói (tốn tiền, chỉ khi đã nạp ví Hedra)

Chỉ dùng được sau khi người phụ trách kỹ thuật đã cài Hedra (xem mục dưới). Mỗi video khoảng $0,50 (giá theo trang bên thứ ba, chưa kiểm), trần mặc định $10 mỗi tháng.

1. Chọn nhân vật, kiểu **Xen kẽ (người dẫn nói)**, bấm **Dựng lại video** trước.
2. Bấm **Tạo người dẫn nói (≈ $x)**. Máy ước lại giá rồi hiện hộp *"Sẽ trừ khoảng $x từ ví Hedra, còn $y trong tháng. Không hoàn tiền nếu lỗi giữa chừng. Có thể đợi tới 15 phút…"*.
3. Bấm **Tạo** nếu đồng ý (**Huỷ** thì không tốn gì). Trên đầu trang hiện *"Đang tạo người dẫn nói… Đã xong k/n đoạn"*. Xong thì máy tự dựng lại video và báo *"Đã tạo xong người dẫn nói và dựng lại video"*.
4. Xem lại video, rồi Duyệt như bình thường.

| Thông báo | Cách làm |
|---|---|
| *Có câu vừa sửa chưa đọc lại. Bấm Dựng lại video trước…* | Bấm **Dựng lại video**, rồi bấm Tạo người dẫn nói lại. Chưa tốn tiền |
| *Giá đã đổi so với số bạn đã xác nhận…* | Chưa tốn tiền. Bấm Tạo người dẫn nói lại để xem giá mới |
| *Đã tạo người dẫn nói (đã tính tiền) nhưng chưa dựng lại được video…* | Bấm **Dựng lại video**. Không bị tính tiền lại |
| *Chưa tạo xong người dẫn nói. Đoạn đã tạo được vẫn giữ lại…* hoặc quá giờ | Bấm Tạo lần nữa: các đoạn đã trả tiền không bị tính lại |
| *Tháng này không đủ ngân sách để tạo thêm (cần ≈ $x, còn $y).* | Chưa tốn tiền, video vẫn dùng ô góc. Muốn tăng trần thì hỏi người phụ trách kỹ thuật |
| *Không còn đoạn nào cần tạo thêm…* | Video đã đủ người dẫn nói, không cần làm gì |

Sửa chữ trên video rồi dựng lại không tốn tiền. Sửa **lời đọc** của cảnh có người dẫn thì đoạn đó phải tạo lại (nút hiện số $ chỉ cho đoạn đó).

### Video bài tập

Video bài tập vẫn là **Chỉ xem** trên Studio, chưa có khung Người dẫn AI. Muốn có người dẫn cho bài tập thì nhờ người phụ trách kỹ thuật.

### Dành cho người phụ trách kỹ thuật: cài Hedra trên máy nhà (khi người dùng đồng ý chi tiền)

Máy cloud không gọi được Hedra; làm trên máy nhà.

1. Người dùng nạp ví Hedra, đọc điều khoản dùng thương mại (DR-0025 § 12 Q-10), chốt trần tháng (Q-4).
2. Trong `.env`: `PRESENTER_LIPSYNC=hedra`, `HEDRA_API_KEY=<khoá>`, `PRESENTER_BUDGET_USD=<trần>`. Không đặt `PRESENTER_LIPSYNC=fake` trên máy thật (đó là chế độ test, ra clip màu).
3. **Dev-0** (≤ 1 giờ, ≤ $1): kiểm header (`HEDRA_AUTH_SCHEME`), model có khung dọc 9:16 (`PRESENTER_LIPSYNC_MODEL`), tên trường input (`HEDRA_INPUT_JSON`), giá mỗi giây (`HEDRA_PRICE_PER_S_USD`), số giây tối thiểu mỗi job (`HEDRA_MIN_BILLED_S`), thời gian chờ, job lỗi có bị trừ tiền không. Các biến này đang để mặc định chờ kiểm trong `.env.example`. Ghi số đo vào DR-0025 § 13.
4. Xem giá một video ($0, không tải gì lên): `.venv/bin/python demo.py --presenter-lipsync <thư mục video> --estimate`.
5. **E-7**: tạo người dẫn nói cho 1 video sản phẩm giọng nam (nhân vật `chang-trai-san-pham`) bằng nút trên Studio hoặc `.venv/bin/python demo.py --presenter-lipsync <thư mục video>`. Kiểm: môi khớp tiếng từ giây đầu, mặt rõ, chữ không che miệng, số $ trong `~/Documents/tiktok_video/_nguoi_dan/_spend.json` gần số ước. Lệch khung mặt thì sửa `crop`/`portrait`/`mouth` trong `content/presenters/<mã>.json` (skill `/nguoi-dan`).
6. Khởi động lại Studio sau khi sửa `.env`.

---

## 5. Lịch gợi ý

| Khi nào | Việc |
|---|---|
| Mỗi ngày | 1–2 video sản phẩm: bước 3 → 7 |
| Mỗi ngày | 1 video bài tập (mục 4b); làm sẵn clip Gemini cho bài hôm sau |
| Mỗi ngày | Ghi kết quả các video đăng 2 ngày trước (bước 8) |
| Đầu tuần | Chọn 5–10 sản phẩm mới (bước 1–2) |
| Cuối tuần | Xem nhật ký: sản phẩm, kiểu hook nào nhiều đơn thì làm thêm |

---

## 6. Gặp lỗi thì làm gì

| Hiện tượng | Cách xử lý |
|---|---|
| Trang web báo *"local … service is not running"* | Máy chủ chưa bật hoặc đã tắt: làm lại mục 3. Nếu máy chủ vẫn chạy: bấm biểu tượng bên trái thanh địa chỉ Chrome, cho phép truy cập mạng cục bộ, tải lại trang |
| Danh sách video trống | Chưa có video nào được tạo: làm bước 3 |
| Studio báo *Không kết nối được máy chủ Studio* | Cửa sổ Terminal của máy chủ đã bị đóng: bấm đúp lại `scripts/mo-studio.command` (mục 3) |
| Studio báo *TikTok tạm chặn đọc tự động từ link này* | Tự điền **Tên sản phẩm**, **Giá sản phẩm hiện trên video (đồng)** và bấm **+ Tải ảnh lên** ở 3 ô Ảnh sản phẩm ngay bên dưới rồi bấm **Viết kịch bản** như bình thường |
| Studio báo *Giá đang dưới 1.000đ* | Kiểm tra lại xem có gõ thiếu 3 số 0 không (ví dụ gõ `189.000` thay vì `189`), hoặc nhập `0` nếu muốn ẩn giá trên video |
| Studio báo *Dòng 1 là dòng tiêu đề cột* | Nhìn cột số thứ tự bên trái bảng tính Google Sheet và chọn từ **dòng số 2** trở đi |
| Studio báo *Đang có một việc khác chạy (…)* | Đang viết kịch bản, dựng, duyệt hoặc AI viết lại một video khác (tên việc ghi trong ngoặc). Đợi xong rồi bấm lại |
| Studio báo *Video đang soạn bố cục. Hãy bấm Dựng video theo bố cục này trước* | Bạn đang ở bước soạn bố cục nên chưa dựng lại / duyệt / xuất CapCut / tải ảnh được. Bấm **Dựng video theo bố cục này** (hoặc **Bỏ các chỗ vừa sửa** nếu còn nút này) |
| Studio báo *Chưa dựng được: …* (kèm số cảnh) | Bố cục chưa hợp lệ, ví dụ cảnh chưa có lời đọc. Sửa đúng cảnh được nêu rồi bấm lại |
| Studio báo *AI đang bận hoặc trả lời lỗi, kịch bản chưa đổi* | AI viết lại không thành công, kịch bản giữ nguyên. Thử lại sau ít phút |
| Studio báo *Đọc giọng bị lỗi, chưa đổi gì* | Hết lượt Gemini hoặc mạng lỗi; video và giọng cũ giữ nguyên. Thử lại sau, hoặc bấm **Dùng giọng miễn phí cho cả video** (giọng mọi cảnh sẽ đổi) |
| Studio báo *Lần dựng trước bị ngắt giữa chừng* | Máy chủ bị tắt khi đang dựng. Bấm **Dựng video theo bố cục này** để máy làm tiếp, rồi mới sửa bố cục |
| Không còn nút **Bỏ các chỗ vừa sửa** | Bạn đã bấm dựng một lần nên máy đã sắp lại file theo bố cục mới, không quay về video cũ được nữa. Bấm **Dựng video theo bố cục này** |
| Nút **Duyệt & lưu** bị mờ | Đọc dòng chữ cạnh nút: có thay đổi chưa lưu, video chưa dựng lại, hoặc còn thiếu ảnh nhân vật |
| Studio báo *Không đọc lại được câu đã sửa bằng giọng Gemini* | Hết 10 lượt Gemini trong ngày. Bấm **Đọc lại toàn bộ bằng giọng miễn phí**, hoặc để mai |
| Studio báo *Dựng lại video bị lỗi* | Bấm **Xem chi tiết kỹ thuật**, chụp màn hình gửi người phụ trách kỹ thuật. Thư mục video không mất gì |
| Video du lịch: Studio báo *Con số trong video chưa khớp nguồn, nên chưa dựng lại* (kèm tên cảnh) | Con số trong lời đọc, phụ đề, chữ trên màn hình hoặc caption không có trong mục **Dữ kiện**. Sửa đúng con số ở cảnh và ô được nêu cho khớp Dữ kiện, bấm **Lưu**, rồi **Dựng lại video**. Không cần Terminal. Video và giọng cũ vẫn giữ nguyên |
| Video du lịch: Studio báo *Chưa duyệt được: có dữ kiện dễ đổi … đã kiểm quá 30 ngày* | Mở Terminal, **chép nguyên lệnh trong khung** (đã có sẵn `cd` vào thư mục dự án), dán vào, nhấn Enter, đợi khoảng 1 phút. Sau đó quay lại Studio bấm **Duyệt** lần nữa. Dữ kiện dán tay (`facts_manual`) hoặc từ trang chặn tải không tự làm mới được: mở trang chính thức, kiểm lại bằng mắt, rồi dùng lệnh thứ hai trong khung, có thêm `--confirm <mã dữ kiện>`. Dữ kiện nào có câu trích đã biến mất khỏi trang sẽ bị bỏ, video có thể chuyển sang `needs_sources` |
| Video du lịch: Studio báo lỗi đọc lại giọng (mã 3) | Mạng hoặc giọng edge-tts tạm lỗi. Đợi một lúc, bấm **Dựng lại video** lần nữa. Audio cũ không bị đổi |
| Video du lịch: Studio báo *Chưa duyệt được: kiểm tra dữ kiện không đạt* | Có câu hoặc con số không khớp Dữ kiện (Studio nêu cảnh và con số). Sửa câu hoặc số được nêu, bấm **Lưu**, **Dựng lại video**, rồi bấm **Duyệt** lại |
| Video du lịch: Duyệt xong mà Studio báo lỗi tải lên Drive (mã 7, có dòng `[DRIVE_FAILED]`) | Video vẫn còn trên máy và Sheet **chưa** chuyển sang `done`. Kiểm tra mạng và đăng nhập Drive (mục 2), rồi bấm **Duyệt** lại. Tải lại cùng tên thì Drive thay file cũ, không tạo bản trùng |
| Video du lịch: hàng Sheet ra `needs_sources` | Xem mục 4c, "Khi `needs_sources`" |
| Bấm Send báo *Connect your TikTok account first* | Đăng nhập lại (bước 6.3) |
| Báo lỗi có chữ `spam_risk_too_many_pending_share` | Đã có 5 video chờ đăng: đăng hết trên điện thoại, hoặc chờ sang ngày hôm sau |
| Terminal báo `TikTok returned no product data` | TikTok tạm chặn việc đọc tự động. Chờ một lúc rồi chạy lại, hoặc tự điền các ô còn trống |
| Terminal báo `row 1 is missing columns` | Dòng 1 của sheet Tiktok bị sửa tên cột: đặt lại đúng 10 tên cột tiếng Anh |
| Terminal báo `PERMISSION_DENIED` hoặc `403` khi đọc sheet | Sheet chưa chia sẻ quyền Editor cho `sheet-bot@omni-affiliate.iam.gserviceaccount.com` |
| Terminal báo `GROQ_API_KEY not set` | File `.env` thiếu key: nhờ người phụ trách kỹ thuật |
| Không thấy thông báo trên điện thoại | Kiểm tra đúng tài khoản TikTok, vuốt xuống tải lại Hộp thư, chờ vài phút |
| Không thấy mục **Sản phẩm** khi đăng | Sản phẩm chưa có trong showcase, hoặc người bán chưa mở hoa hồng: làm lại bước 1.3 hoặc chọn sản phẩm khác |
| Lỗi khác | Chụp màn hình Terminal và trang web, gửi người phụ trách kỹ thuật |

---

## 7. Những điều không được làm

- Không đăng video thiếu nhãn **"Nội dung do AI tạo"**.
- Không dùng hình người nổi tiếng, nhân vật phim, nhạc có bản quyền.
- Không nói sản phẩm chữa bệnh, hay hứa kết quả không có thật.
- Không chia sẻ file `.env`, Client secret, mật khẩu TikTok.
- Không gửi quá 5 video chờ đăng trong 24 giờ.
- Video du lịch: không sửa con số cho khớp trí nhớ. Con số chỉ đúng khi có trong mục **Dữ kiện** và trên trang nguồn.
- Video du lịch: không sửa ngày `checked_on` trong `facts.json` để tắt thông báo "Quá 30 ngày". Phải làm mới hoặc `--confirm` sau khi đã kiểm lại trang chính thức.
- Video du lịch: không dùng clip ngoài Pixabay, Pexels, Wikimedia. Ảnh tự tải lên chỉ được là ảnh bạn tự tạo bằng Gemini.
- Video du lịch: không bấm **Dùng hình này** khi chưa nhìn kỹ hình.
- Video du lịch: không gắn giỏ hàng / sản phẩm.
