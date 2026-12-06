---
description: Phân tích cách dựng một clip TikTok mẫu (hook, nhịp cắt, chữ, chuyển cảnh, âm thanh, CTA) thành "hồ sơ edit", rồi đổi hồ sơ đó thành bố cục Studio, cấu hình bộ dựng và spec CapCut để làm video của mình theo cùng nhịp
argument-hint: <file .mp4 | link TikTok> [--name <tên>] [--for product|topic|travel] [--no-transcript]
---

Mã nạp: clip-mau/2

Skill này học **cấu trúc** của một clip mẫu, không sao chép clip. Người điều phối chạy được trực tiếp, `marketing` dùng ở chế độ 5. Nội dung skill chưa có trong ngữ cảnh thì đọc `.claude/commands/clip-mau.md` trước.

Đầu vào: $ARGUMENTS

## Luật cứng

- **Không dùng lại** hình, clip, nhạc, lời đọc, câu chữ trên màn hình hay giọng của clip mẫu. Chỉ lấy: thời lượng, nhịp cắt, vị trí/cỡ/kiểu hiện chữ, loại chuyển cảnh, cấu trúc lời (hook → thân → CTA), kiểu âm thanh. Hình và nhạc của mình vẫn theo luật cũ (ảnh sản phẩm của người vận hành, stock có giấy phép, DR-0002 / DR-0015).
- File mẫu và kết quả nằm ở `storage/reference-clips/<tên>/` (gitignored). Không commit, không tải lên Drive, không đưa vào thư mục video.
- Câu chữ trên màn hình đọc từ khung hình chỉ để mô tả kiểu (vd "câu hỏi 5–7 chữ, chữ hoa, nền vàng"); trong báo cáo trích tối đa một câu ngắn.
- Số liệu (giây, số cảnh) chỉ lấy từ `summary.json` / `shots.json`. Phần đọc bằng mắt từ khung hình ghi rõ là "nhìn khung hình", không đoán chỗ giữa hai khung.
- Không tự sửa code hay `video_motion.py`. Chênh lệch cần code mới thì đề xuất đi qua `/feature`.

## Bước 1. Lấy clip

- Người dùng gửi file `.mp4` (TikTok app → Chia sẻ → Lưu video): dùng thẳng đường dẫn.
- Chỉ có link: script tải bằng `yt-dlp` (cần cài trên máy nhà: `brew install yt-dlp`). Máy cloud không vào được TikTok; khi đó nói rõ và xin file `.mp4`.

## Bước 2. Đo bằng máy

```bash
PY=$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python
$PY scripts/reference_clip.py <file|link> --name <tên>          # 1 lượt Groq Whisper
$PY scripts/reference_clip.py <file|link> --name <tên> --no-transcript   # 0 lượt Groq
# --threshold 0.3: giảm (0.2) nếu clip toàn cắt nhẹ cùng bối cảnh, tăng (0.4) nếu nhiều chớp/zoom bị nhận nhầm là cắt
```

Ra `storage/reference-clips/<tên>/`: `summary.json`, `shots.json`, `shot_NN.jpg`, `hook_0.0…3.0.jpg`, `contact_sheet.jpg`, `grid_1s.jpg` (1 khung/giây), `loudness.json`, `transcript.json`, `meta.json` (khi tải từ link).

Kiểm nhanh: số shot quá ít so với cảm giác xem → xem `grid_1s.jpg` trước. Clip motion graphics (cùng nền, cùng bố cục, chỉ đổi tiêu đề/ảnh) thường chỉ ra vài "shot" ở ngưỡng 0,3: chạy lại `--threshold 0.08`, và đếm **nhịp** (lần đổi nội dung) từ `grid_1s.jpg`, ghi riêng với số chỗ cắt. Clip mẫu đầu tiên (2026-12-06): 4 shot ở 0,3, 8 ở 0,08, nhưng 12 nhịp nhìn bằng mắt.

## Bước 3. Xem khung hình và điền hồ sơ edit

Đọc bằng Read: `grid_1s.jpg`, `contact_sheet.jpg`, toàn bộ `hook_*.jpg`, rồi `shot_NN.jpg` nào cần xem kỹ. Ghi `storage/reference-clips/<tên>/edit-profile.json`:

```json
{
  "format": "listicle | cau-hoi-tra-loi | truoc-sau | review-san-pham | ke-chuyen | huong-dan",
  "duration_s": 0, "shots": 0, "shot_len_median_s": 0, "cuts_per_10s": 0,
  "hook": {"until_s": 0, "kind": "cau-hoi | con-so | ket-qua-truoc | phu-dinh | canh-la",
           "visual": "", "text_style": "", "first_words_at_s": 0, "cuts": 0},
  "beats": [{"from_s": 0, "to_s": 0, "role": "hook | bridge | point | proof | price | teaser | cta | outro",
             "shots": 0, "what": ""}],
  "text": {"captions": "cum-tu | ca-cau | khong", "caption_pos": "giua | duoi-1/3", "title_pos": "tren",
           "font": "", "case": "hoa | thuong", "colors": "", "box": "nen | vien | khong",
           "anim_in": "pop | fade | typewriter | khong", "max_words_on_screen": 0},
  "motion": {"camera": "zoom-in | zoom-out | pan | tinh | tay-cam", "transitions": ["cat-thang"],
             "speed_ramp": false, "broll_share": 0},
  "audio": {"voice": "nguoi-that | tts | khong", "voice_lang": "", "words_per_s": 0,
            "music": "nen-nho | trend-to | khong", "sfx": ["vut", "pop"], "cuts_on_beat": "co | khong | khong-ro"},
  "cta": {"at_s": 0, "kind": "gio-hang | follow | comment | phan-2", "on_screen": true},
  "notes": ""
}
```

- `beats`: chia theo lời (`transcript.json → segments`) và theo shot; mỗi beat nói vai trò, không chép lời.
- `cuts_on_beat`: chỉ ghi `co` khi các mốc cắt trùng đỉnh trong `loudness.json` (±0,1 s) ở phần lớn shot; còn lại `khong-ro`.

## Bước 4. Đổi hồ sơ thành công thức của mình

Ghi `storage/reference-clips/<tên>/cong-thuc.md` gồm 3 phần, chọn theo `--for` (bỏ trống: hỏi người dùng hoặc đoán từ nội dung clip, nói rõ là đoán).

### 4a. Bố cục cảnh cho Studio (Soạn bố cục, DR-0014)

Một dòng mỗi beat → một cảnh: `role`, thời lượng mục tiêu (giây), `brief` 1 câu tiếng Việt mô tả cảnh **của mình** (vd "Ảnh sản phẩm cận cảnh, chữ hỏi 6 chữ ở trên"). Ràng buộc:

| `--for` | Khung | Luật phải giữ |
|---------|-------|---------------|
| `product` | hook → point… → price (nếu có giá) → cta | `layout_rules.py`; không bịa thông số/trải nghiệm; CTA giỏ hàng làm tay |
| `topic` | 2–12 cảnh, cảnh cuối `outro` | không giỏ hàng/giá, giọng mặc định edge |
| `travel` | `format: "story"`: hook → bridge → answer (a/b) → teaser → outro | bridge/teaser không mang dữ kiện; mọi câu answer có nguồn (DR-0015) |

Người vận hành nhập bố cục này trên Studio ("+ Tạo video mới" → sửa cảnh trong "Đang soạn bố cục"), hoặc dán `brief` vào ô ghi chú.

### 4b. So với bộ dựng hiện tại (`video_motion.py`, DR-0016)

Bảng 3 cột: thông số của mẫu, mặc định của mình, đề xuất. Giá trị mặc định đọc từ code tại thời điểm chạy (`grep -n "SHOT_MAX_F\|HOOK_F\|XFADE\|OVERLAP_F" video_motion.py`), không chép từ skill này.

| Mẫu | Hằng số / cờ của mình |
|-----|-----------------------|
| `shot_len_median_s` | `SHOT_MAX_F / FPS` (độ dài tối đa một cú máy) |
| `hook.cuts`, `first_cut_s` | `HOOK_F` (cú máy đầu đổi lúc ~1,5 s) |
| `transitions` (cắt thẳng hay hoà tan) | `XFADE` |
| `sfx` có "vút" | `VIDEO_SFX=1` |
| `text.captions` cụm từ | phụ đề cụm của bộ dựng chuyển động (`VIDEO_MOTION=1`) |
| `motion.speed_ramp`, chữ bật theo nhịp nhạc, nhạc trend | chưa có: làm trong CapCut (4c) hoặc đề xuất `/feature` |

Chỉ đề xuất đổi khi chênh lệch rõ (vd mẫu cắt mỗi 1,2 s, mình 3,5 s). Ghi rõ đổi hằng số ảnh hưởng mọi video, nên cần DR nếu muốn thành mặc định.

### 4c. Spec CapCut (`tools/capcut-mcp`, DR-0013)

Video sản phẩm cần chỉnh tay thêm (nhạc trend, chữ bật theo nhịp): ghi `capcut-spec.json` theo schema `build_video` (xem docstring `build_video` trong `tools/capcut-mcp/capcut_mcp/server.py`): mỗi beat một hoặc nhiều scene với `duration` lấy từ `shots.json`, `motion`, `transition`, `texts[].position/size/text_in` theo `edit-profile.json → text`, `role` để `looks.py` chọn hiệu ứng. Để trống `media`, `music`, `voiceover` và chữ thật (ghi `<...>`): người vận hành điền bằng tài liệu của mình. Video travel và topic không xuất CapCut.

## Bước 5. Báo cáo

Trả lời người dùng (tiếng Việt, ngắn): 5–8 dòng điều đáng học nhất của mẫu (có số giây), bảng bố cục 4a, 1–3 đề xuất 4b, đường dẫn `cong-thuc.md` và `capcut-spec.json`. Hỏi người dùng muốn áp dụng thế nào: tạo video mới trên Studio theo bố cục này, chỉnh trong CapCut, hay mở `/feature` để đổi mặc định bộ dựng.

## Dùng theo vai trò

| Vai trò | Dùng thế nào |
|---------|--------------|
| Người điều phối | Chạy cả 5 bước khi người dùng gửi clip mẫu |
| `marketing` | Chế độ 5: bước 3–5; khi `/video-review` có hồ sơ mẫu, so video của mình với `edit-profile.json` |
| `ba` | Lấy 4b làm đầu vào DR khi người dùng muốn đổi mặc định bộ dựng |
