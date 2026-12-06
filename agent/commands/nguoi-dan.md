---
description: Thêm nhân vật người dẫn (ảnh AI ở góc video, kiểu Kallaway), bật người dẫn cho một video, kiểm khung hình và vùng an toàn, dùng lip-sync khi có. BẢN NHÁP theo DR-0024, chưa dùng được
argument-hint: them <ảnh…> | bat <thư mục video> <id> | kiem <thư mục video>
---

Mã nạp: nguoi-dan/0

> **BẢN NHÁP — chờ DR duyệt, lệnh chưa tồn tại.** Mọi tên file, cờ, biến môi trường, nút Studio dưới đây lấy từ
> DR-0024 và `docs/specs/architecture/capabilities/presenter-overlay.md`. BA đối chiếu lại với code thật và bỏ dòng
> này khi DR-0024 xong.

Đầu vào: $ARGUMENTS

Luật luôn giữ: người dẫn AI không nói "tôi đã dùng / đã đi" (C-0024-1); không thêm lượt TTS (C-0024-2); một nhân vật
một gương mặt (C-0024-3); không commit ảnh người (C-0024-4); người dẫn lỗi thì video vẫn dựng (C-0024-5).

## 1. Thêm nhân vật mới (`them`)

1. **Chọn ảnh**: 1–3 ảnh của **cùng một gương mặt**, nhìn thẳng hoặc hơi nghiêng, mặt chiếm đủ lớn, nền không rối.
   Ảnh tạo trong Gemini app ($0). Không dùng người nổi tiếng hay người thật không đồng ý. Không chắc hai ảnh cùng một
   người thì **hỏi người dùng**, không tự gộp.
2. **Chép ảnh** vào `PRESENTER_DIR/<id>/` (mặc định `VIDEO_ROOT/_nguoi_dan/<id>/`, ngoài repo). Không chép vào repo.
3. **Cắt khung**: chọn hình vuông quanh đầu–vai (ảnh đứng toàn thân thì cắt từ ngực lên), mặt ở khoảng 1/3 trên.
   Ghi `[x0, y0, x1, y1]` theo pixel ảnh gốc. Xem thử bằng Pillow: cắt, thu về 300 px, cắt tròn, nhìn mặt có rõ không.
4. **Tính `sha256`** từng ảnh (`shasum -a 256 <ảnh>`).
5. **Viết** `content/presenters/<id>.json` theo lược đồ trong spec (`gender`, `applies_to`, `images`, `positions`…).
   `gender` phải khớp giọng sẽ dùng (bảng DR-0024 § 2.1). Chỉ commit JSON.
6. Chạy `.venv/bin/python scripts/selfcheck_presenter.py` → OK.

## 2. Bật người dẫn cho một video (`bat`)

- **Người vận hành**: Studio → mở video → ô "Người dẫn" → chọn nhân vật, ảnh, vị trí (Tự động) → Lưu → "Dựng lại video".
  Không tốn lượt giọng. Studio báo "lệch giọng" thì chọn nhân vật khác hoặc tắt.
- **Agent**: `PUT /api/studio/videos/<thư mục>` (header `X-Studio: 1`) với `{"presenter": {"id": "<id>", "image": 0,
  "position": "auto", "on": true}}`, rồi `POST /videos/<thư mục>/render`. Thử trước trên bản sao bằng `/sandbox-render`.
- Mặc định cho video mới: `PRESENTER_AUTO=1` trong `.env` (mặc định `0`).

## 3. Kiểm (`kiem`)

1. Dựng trên bản sao: `/sandbox-render <thư mục>`.
2. Log: không có `[PRESENTER_SKIPPED]`; mỗi `[PRESENTER_HIDDEN] scene=N` là một cảnh không có ô (ghi lý do vào báo cáo).
3. Khung hình: `.venv/bin/python scripts/review_frames.py <thư mục>` → xem ô có che hook, giá, phụ đề, CTA, nguồn,
   nhãn "AI-generated image", khung góc quay bài tập không; ô có nằm ngoài cột nút bên phải và thanh tab trên không.
4. Lời: không câu nào kiểu "tôi đã dùng / đã đi / I tried / I visited" (`[PRESENTER_CLAIM]`).
5. `post.txt` sau khi duyệt có dòng bật nhãn "Nội dung do AI tạo" cho người dẫn.

## 4. Lip-sync (GĐ2, chỉ khi người dùng đã duyệt chi phí)

- Chỉ chạy trên máy nhà. Đặt `PRESENTER_LIPSYNC=<provider>` và `PRESENTER_BUDGET_USD` trong `.env`; không bao giờ tự bật.
- Kiểm trang giá chính thức trước (giá trong DR-0024 § 1.1 là của bên thứ ba).
- Test bằng provider giả: dựng lại lần 2 phải lấy từ cache (0 lần gọi). Lỗi/hết tiền → log `[LIPSYNC_FALLBACK]`,
  video vẫn có người dẫn ảnh tĩnh.
