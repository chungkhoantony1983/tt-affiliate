#!/bin/bash
# Double-click in Finder: upload every Tang/Song poetry video to Google Drive (video_output/sport/<folder>/).
# Videos already on Drive are skipped. Local files are kept.
cd "$(dirname "$0")/.." || exit 1
echo "Đang tải video thơ Đường – Tống lên Google Drive… (giữ cửa sổ này mở)"
.venv/bin/python poetry.py --drive
echo
echo "Xong."
read -r -p "Nhấn Enter để đóng."
