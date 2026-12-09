---
description: Thêm nhân vật người dẫn AI, bật người dẫn cho một video (xen kẽ có mấp máy môi qua Hedra, hoặc ô góc ảnh tĩnh miễn phí), tạo clip lip-sync có kiểm ngân sách, kiểm khung hình. BẢN NHÁP theo DR-0025, chưa dùng được
argument-hint: them <ảnh…> | bat <thư mục video> <id> [xen_ke|goc] | noi <thư mục video> | kiem <thư mục video>
---

Mã nạp: nguoi-dan/0

> **BẢN NHÁP — chờ DR duyệt, lệnh chưa tồn tại.** Mọi tên file, cờ, biến môi trường, nút Studio dưới đây lấy từ
> DR-0025 và `docs/specs/architecture/capabilities/presenter-overlay.md`. BA đối chiếu lại với code thật và bỏ dòng
> này khi DR-0025 xong.

Đầu vào: $ARGUMENTS

Luật luôn giữ: người dẫn AI không nói trải nghiệm, cảm nhận hay khuyên mua ở ngôi thứ nhất ("mình đã dùng", "mình hay bị",
"mình khuyên bạn mua", "I love", "I recommend"…; C-0025-1); không thêm lượt Gemini TTS (C-0025-2); một nhân vật
một gương mặt (C-0025-3); không commit ảnh người hay clip (C-0025-4); người dẫn lỗi thì video vẫn dựng (C-0025-5);
mặt to chỉ bằng clip lip-sync, không bằng ảnh tĩnh (C-0025-6); **không tự tiêu tiền**: chỉ gọi Hedra khi người dùng
bảo rõ cho video đó (C-0025-7); không in `HEDRA_API_KEY` hay URL kết quả (C-0025-9); mỗi job đã trả tiền nằm trong sổ chi,
không tạo lại (C-0025-10); video có người dẫn phải bật nhãn "Nội dung do AI tạo" khi đăng (C-0025-11).

## 1. Thêm nhân vật mới (`them`)

1. **Chọn ảnh**: 1–3 ảnh của **cùng một gương mặt**, nhìn thẳng, miệng khép tự nhiên, mặt đủ lớn, nền không rối.
   Ảnh tạo trong Gemini app ($0). Không dùng người nổi tiếng hay người thật không đồng ý. Không chắc hai ảnh cùng một
   người thì **hỏi người dùng**, không tự gộp.
2. **Chép ảnh** vào `PRESENTER_DIR/<id>/` (mặc định `VIDEO_ROOT/_nguoi_dan/<id>/`, ngoài repo).
3. **Ba khung** (pixel ảnh gốc): `crop` vuông đầu–vai (ô góc; ảnh toàn thân thì từ ngực lên); `portrait` 9:16 đầu–ngực,
   mặt ở khoảng giữa (gửi lip-sync, phủ toàn màn hình); `mouth` ô quanh miệng. Xem thử bằng Pillow: `portrait` thu về
   1080×1920, kiểm miệng không nằm dưới vùng chữ hook (y 120–~400) và phụ đề (y ≥ 1270; travel ≥ 1335); khi chia đôi,
   ô trên 1080×864 cắt từ khung này phải có mắt/trán ở y ≥ 240.
4. **Tính `sha256`** từng ảnh (`shasum -a 256 <ảnh>`).
5. **Viết** `content/presenters/<id>.json` theo lược đồ trong spec. `gender` phải khớp giọng (DR-0025 § 2.1). Chỉ commit JSON.
6. Chạy `.venv/bin/python scripts/selfcheck_presenter.py` → OK.

## 2. Bật người dẫn cho một video (`bat`)

- **Người vận hành**: Studio → mở video → ô "Người dẫn" → chọn nhân vật, ảnh, kiểu "Xen kẽ (người dẫn nói)" hoặc
  "Ô góc (ảnh tĩnh, miễn phí)" → Lưu → "Dựng lại video". Bước này không tốn tiền: kiểu Xen kẽ chưa có clip thì video
  tạm dùng ô góc (Studio ghi "Đang dùng ô góc vì chưa tạo người dẫn nói"). Studio báo "lệch giọng" thì chọn nhân vật
  khác hoặc tắt. Khi Duyệt phải tick "Đã bật nhãn Nội dung do AI tạo khi đăng".
- **Agent**: `PUT /api/studio/videos/<thư mục>` (header `X-Studio: 1`) với `{"presenter": {"id": "<id>", "image": 0,
  "layout": "xen_ke", "position": "auto", "on": true}}`, rồi `POST /videos/<thư mục>/render`. Thử trước trên bản sao
  bằng `/sandbox-render`.
- Mặc định cho video mới: `PRESENTER_AUTO=1` trong `.env` (mặc định `0`).

## 3. Tạo người dẫn nói (`noi`, tốn tiền)

Chỉ chạy trên máy nhà (cloud không gọi được `api.hedra.com`), chỉ khi người dùng bảo rõ cho video này.

1. `.env` có `PRESENTER_LIPSYNC=hedra`, `HEDRA_API_KEY`, `PRESENTER_LIPSYNC_MODEL`, `PRESENTER_BUDGET_USD`.
2. Xem giá trước ($0, không tải ảnh/audio lên): `.venv/bin/python demo.py --presenter-lipsync <thư mục> --estimate` →
   báo người dùng số $, ngân sách còn lại trong tháng, "không hoàn tiền nếu lỗi giữa chừng, có thể đợi tới 10 phút";
   chờ người dùng đồng ý.
3. Chạy: `.venv/bin/python demo.py --presenter-lipsync <thư mục>` (hoặc Studio nút "Tạo người dẫn nói (≈ $x)").
   Lệnh tự dừng nếu vượt ngân sách (`[LIPSYNC_FALLBACK] budget`), rồi dựng lại video. Thoát **13** = còn câu vừa sửa
   chưa đọc lại: dựng lại video (`--render-only`) trước rồi chạy lại. Lệnh bị ngắt giữa chừng: chạy lại, job cũ được tải
   về theo `job_id` (trong 48 giờ), không trả tiền lần nữa.
4. Dựng lại sau khi sửa chữ không tốn tiền (cache). Sửa lời cảnh nào thì chỉ đoạn của cảnh đó cần tạo lại.
5. Sổ chi: `PRESENTER_DIR/_spend.json` (`pending` = đã trả, chưa tải về).

## 4. Kiểm (`kiem`)

1. Dựng trên bản sao: `/sandbox-render <thư mục>` (không gọi Hedra; dùng cache có sẵn).
2. Log: không `[PRESENTER_SKIPPED]`; mỗi `[LIPSYNC_FALLBACK] …` và `[PRESENTER_HIDDEN] scene=N` ghi lý do vào báo cáo.
3. Khung hình: `.venv/bin/python scripts/review_frames.py <thư mục>` → hook có mặt toàn màn hình, cảnh 2 chia đôi
   (mặt ở trên, minh hoạ thu vào nửa dưới; bài tập không chia đôi), đầu chương rải đều đúng bảng trong spec; chữ không che miệng; cảnh CTA không có mặt; môi khớp tiếng (`/audio-check`).
4. Lời: không câu ngôi thứ nhất nói trải nghiệm / cảm nhận / khuyên mua (`[PRESENTER_CLAIM]`).
5. `post.txt` sau khi duyệt có dòng bật nhãn "Nội dung do AI tạo" cho người dẫn.
