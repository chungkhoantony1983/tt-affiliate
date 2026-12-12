#!/bin/bash
# Double-click in Finder: start the local service (if it is not running) and open the Studio page.
# Keep this Terminal window open while using Studio or app.html; close it to stop the service.
cd "$(dirname "$0")/.." || exit 1
PORT="${STUDIO_PORT:-8000}"
URL="http://127.0.0.1:$PORT/studio"
HEALTH="http://127.0.0.1:$PORT/health"

if curl -fs -o /dev/null --max-time 2 "$HEALTH"; then
  HEAD_COMMIT=$(git rev-parse HEAD 2>/dev/null)
  RUN_COMMIT=$(curl -fs --max-time 2 "$HEALTH" | sed -n 's/.*"commit":"\([0-9a-f]*\)".*/\1/p')
  if [ -z "$HEAD_COMMIT" ] || [ "$HEAD_COMMIT" = "$RUN_COMMIT" ]; then
    echo "Studio đang chạy sẵn, mở trình duyệt…"
    open "$URL"
    exit 0
  fi
  echo "Studio đang chạy bản cũ, đang khởi động lại…"
  # Stop only our own uvicorn (creator_main) listening on this port.
  for pid in $(lsof -ti "tcp:$PORT" -sTCP:LISTEN); do
    if ps -o command= -p "$pid" | grep -q "creator_main"; then kill "$pid"; fi
  done
  for _ in $(seq 1 10); do
    curl -fs -o /dev/null --max-time 1 "$HEALTH" || break
    sleep 1
  done
  if curl -fs -o /dev/null --max-time 1 "$HEALTH"; then
    echo "Không dừng được Studio cũ trên cổng $PORT. Đóng cửa sổ Terminal đang chạy Studio rồi thử lại."
    read -r -p "Nhấn Enter để đóng."
    exit 1
  fi
fi

if [ ! -x .venv/bin/uvicorn ]; then
  echo "Chưa cài đặt. Mở Terminal trong thư mục dự án và chạy:"
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements-demo.txt"
  read -r -p "Nhấn Enter để đóng."
  exit 1
fi

echo "Đang bật Studio… (giữ cửa sổ này mở, đóng cửa sổ là tắt Studio)"
( for _ in $(seq 1 30); do
    if curl -fs -o /dev/null --max-time 1 "$HEALTH"; then open "$URL"; break; fi
    sleep 1
  done ) &
exec .venv/bin/uvicorn --app-dir backend app.creator_main:app --host 127.0.0.1 --port "$PORT"
