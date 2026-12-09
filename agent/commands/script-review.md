---
description: Review kịch bản một thư mục video bằng agent (DR-0024), chỉ gắn cờ
---

Mã nạp: script-review/1

Chạy review cho thư mục `$ARGUMENTS` (đường dẫn thư mục video) rồi đọc kết quả:

```bash
PY=$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python
SCRIPT_REVIEW_AGENT=${SCRIPT_REVIEW_AGENT:-claude} $PY demo.py --review "$ARGUMENTS"
cat "$ARGUMENTS/_script_review.json"
```

Chỉ gắn cờ: không sửa `script.json`, không chặn dựng (C-0024-1). Báo người dùng các cảnh `flag` / `images=missing` kèm `problems`.
