#!/bin/bash
# Double-click in Finder: make every Tang/Song poetry video again with the current settings (DR-0021).
# Old folders stay; delete them in Studio if you no longer need them.
cd "$(dirname "$0")/.." || exit 1
echo "Đang làm lại toàn bộ video thơ Đường – Tống… (giữ cửa sổ này mở)"
.venv/bin/python poetry.py --intro
.venv/bin/python poetry.py --extra tho-va-tu
.venv/bin/python poetry.py --all --force
echo
echo "Xong. Mở Studio và tải lại trang để xem video."
read -r -p "Nhấn Enter để đóng."
