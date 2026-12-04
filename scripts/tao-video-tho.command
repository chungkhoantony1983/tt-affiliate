#!/bin/bash
# Double-click in Finder: make every Tang/Song poetry video that has no video yet (DR-0021).
# Needs internet for the edge-tts voice. Videos go to VIDEO_ROOT/sport and show up in Studio.
cd "$(dirname "$0")/.." || exit 1
echo "Đang tạo video thơ Đường – Tống… (giữ cửa sổ này mở)"
.venv/bin/python poetry.py --intro
.venv/bin/python poetry.py --extra tho-va-tu
.venv/bin/python poetry.py --all
echo
echo "Xong. Mở Studio (scripts/mo-studio.command) và tải lại trang để xem video."
read -r -p "Nhấn Enter để đóng."
