# DR-0036: Video bài tập dùng nhân vật nét mực trên cuộn giấy

| Trạng thái | Ngày | Đề xuất | Duyệt |
|------------|------|---------|-------|
| ✅ Áp dụng (2026-12-28) | 2026-12-28 | Người điều phối | Người dùng yêu cầu trực tiếp (#166) |

Issue: #166. Thay cách làm clip người thật bằng app Gemini của các video bài tập (DR-0005, DR-0006, DR-0009 vẫn đúng cho clip cũ).

## Bối cảnh

Người dùng đưa clip mẫu `scripts/video-exercise-sample.MP4`: hình người vẽ nét mực tập trên cuộn giấy cổ. Yêu cầu: các video thể dục như Bát Đoạn Cẩm làm theo dạng này, không cần người thật. Cách cũ phải tạo tay từng clip trong app Gemini, hết lượt nhanh và hay sai động tác.

## Quyết định

- `ink_figure.py` tự vẽ nhân vật: khung xương 3D, tay chân đặt theo các tư thế chốt trong `STEPS`, vẽ thành nét mực. Chỉ dùng `numpy` + Pillow, $0, 0 lượt Gemini cho phần hình.
- Tư thế chốt đi theo từng dòng `steps` đã duyệt trong giáo trình. **C-0036-1**: sửa `steps` của một động tác thì phải sửa `STEPS` tương ứng rồi chạy `scripts/selfcheck_ink_figure.py`.
- Chuỗi bài có trong `STEPS` dùng kiểu nét mực; `script.json → look = "ink"`. Chuỗi chưa có trong `STEPS` vẫn theo cách cũ.
- Phông (cuộn giấy, cành hoa, mặt trời, thuyền, cánh hoa rơi) do máy tự vẽ. **C-0036-2**: không lấy hình, nhạc, chữ của clip mẫu; clip mẫu có dấu của kênh khác và không commit.
- Chữ không che người: tên bài ở dải trên, bước tập nằm dưới chân nhân vật (clip mẫu để ô chữ che ống chân, không hợp để dạy động tác).
- Góc nghiêng / nhìn từ sau (`angles`) là hình nhỏ ở góc trên bên trái tờ giấy.
- Clip nét mực ở `storage/clips/<chuỗi>/ink/`, tự vẽ lại khi `ink_figure.py` đổi. Clip người thật cũ giữ nguyên, không bị ghi đè.

## Ngoài phạm vi

- Thái Cực Quyền 24 thức: giáo trình chưa soạn bước; khi soạn phải thêm `STEPS["tcq24"]`.
- Nhạc nền (chờ thư viện nhạc có giấy phép, #128).
