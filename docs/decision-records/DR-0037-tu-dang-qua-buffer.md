# DR-0037: Tự đăng video không bán hàng lên TikTok qua Buffer

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| 🟡 Chờ merge PR #168 và thử với Buffer thật | 2026-12-28 | Người điều phối | Người dùng chọn hướng này trong chat |

Issue: #169.

## Bối cảnh

TikTok từ chối app TT Affiliate: chỉ duyệt sản phẩm mở cho người dùng bên thứ ba. Người dùng muốn tự động đăng những nội dung có thể tự động, video bán hàng vẫn đăng tay.

## Quyết định

Dùng API của Buffer, vốn đã nối được với TikTok. Module `buffer_publish.py`, lệnh `demo.py --buffer DIR [--buffer-force]`, nút "Xếp lịch đăng qua Buffer" trên Studio. Giờ đăng lấy theo lịch đặt trong Buffer (`mode: addToQueue`).

| Trường hợp | Kết quả |
|---|---|
| Duyệt video du lịch / chủ đề / bài tập, `BUFFER_AUTO_POST=1` | Tự xếp lịch, rồi lên Drive như cũ |
| Như trên, `BUFFER_AUTO_POST` trống | Không gửi; có nút trên Studio khi thư mục còn trên máy |
| Video thơ (không có bước duyệt) | Chỉ gửi khi bấm nút |
| Video sản phẩm, thư mục không rõ loại | Không bao giờ gửi |
| Dùng `--skip-approval` (chủ đề, bài tập) | Không tự gửi |
| Buffer từ chối / lỗi mạng trước khi tạo bài | `[BUFFER_FAILED]`, vẫn duyệt, giữ thư mục để gửi lại |
| Mất kết nối đúng lúc tạo bài | `submitting`: không gửi lại cho tới khi người kiểm trong Buffer |
| Đã xếp lịch | Không gửi lần hai; `post.txt` ghi "đừng đăng tay" |

## Ràng buộc

- **C-0037-1**: chỉ gửi loại nhận biết chắc chắn là không bán hàng. Chưa thấy trường gắn sản phẩm TikTok Shop trong API Buffer.
- **C-0037-2**: luôn bật `isAiGenerated` (mọi video đều dùng giọng máy).
- **C-0037-3**: không tạo bài hai lần. Ghi `_buffer.json` trước khi gọi tạo bài.
- **C-0037-4**: Buffer không ghim được bình luận, nên ghi công ảnh CC và dòng ảnh tự chụp của video du lịch vào thẳng caption. Quá 2.200 ký tự thì báo đăng tay.
- **C-0037-5**: bản sao ngoài `VIDEO_ROOT` không bao giờ tự gửi.
- Video tối đa 100 MB (giới hạn một lần tải của Buffer), giữ tối đa 5 hashtag.

## Chi phí

Gói miễn phí: có API, 10 bài chờ mỗi kênh. 0 lượt Gemini/Groq.

## Kiểm chứng

- `scripts/selfcheck_buffer.py`: Buffer giả, chạy đủ các dòng ở bảng trên, gồm cả đường duyệt của du lịch và bài tập (phần kiểm hình, dựng được thay bằng hàm giả).
- **Chưa kiểm**: gọi Buffer thật. Cú pháp API lấy từ tài liệu developers.buffer.com ngày 2026-12-28. Buffer đăng lỗi vào giờ hẹn thì Studio chưa biết, phải xem trong Buffer.
