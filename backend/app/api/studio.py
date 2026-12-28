"""
Studio API — review and edit rendered videos from the local web page /studio (DR-0001).

Rule C-0001-2: every video operation lives in demo.py. This module only reads/writes
script.json, product.json and uploaded images, and runs demo.py in a subprocess:
  demo.py --render-only DIR [--revoice-all edge|gemini]
  demo.py --approve DIR
  demo.py --tts-status          (Gemini TTS quota estimate; this module never reads the ledger, C-0012-4)

Rule C-0001-3: write endpoints require the X-Studio header, which is not allowed by CORS,
so other web pages cannot call them from the browser.
"""
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from app.api import studio_travel
from app.core.config import settings

router = APIRouter(prefix="/api/studio", tags=["studio"])

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
DEMO = REPO_ROOT / "demo.py"
import script_review  # noqa: E402  (root module, stdlib only: DR-0024 agent review, flags only)
import layout_rules  # noqa: E402  (root module, stdlib only; shared with demo.py, DR-0014)
import buffer_publish  # noqa: E402  (root module: Buffer state of a folder, DR-0037; sending runs in demo.py)
import video_paths  # noqa: E402  (root module: where video folders live, issue #51)
import video_motion  # noqa: E402  (root module, stdlib only: probe_clip reads one frame, C-0020-5)
import presenter  # noqa: E402  (root module, DR-0025: JSON of the AI presenters; never calls the paid API from here)
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
PIL_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "MPO": ".jpg", "WEBP": ".webp"}
MAX_UPLOAD = 15 * 1024 * 1024
MAX_CLIP_UPLOAD = 1024 * 1024 * 1024   # streamed to disk; HDR or heavier than MAX_UPLOAD -> converted (issue #160)
CLIP_KEEP_S = 20   # a converted clip keeps its first seconds only: a scene never needs more
HEIC_BRANDS = (b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1")
MAX_IMAGE_SIDE = 8000
MAX_PRODUCT_IMAGES = 10  # same as demo.MAX_PRODUCT_IMAGES (DR-0013 Q-5; was 3)
SERVED_FILE = re.compile(r"^(canh_\d+|anh_sp_\d+|img_\d+)\.(png|jpg|jpeg|webp)$|^canh_\d+\.(mp4|mov)$|"
                         r"^tu_quay_([1-9]|10)\.(jpg|png|webp|mp4|mov)$")
SCENE_CLIP_FILE = re.compile(r"^canh_\d+\.(mp4|mov)$")
SCENE_CLIP_EXTS = (".mp4", ".mov")  # same as demo.CLIP_EXTS (DR-0016)
CLIP_MAGIC = (b"ftyp", b"moov", b"wide", b"mdat", b"free")  # bytes 4..8 of an MP4/MOV file
SCENE_GAP_S = 0.25  # demo.GAP: silence after each spoken line, part of the scene
SCENE_END_HOLD_S = 0.8  # demo.END_HOLD: extra hold on the last scene
STUDIO_JOB_TIMEOUT_S = 1200  # C-0020-4
CANCEL_GRACE_S = 10  # DR-0027 C-0027-2: SIGTERM, then SIGKILL after this many seconds
CLIP_BAD = "Chỉ nhận clip MP4 hoặc MOV. Hãy tải lại file gốc từ Gemini."
CLIP_BROKEN = "Clip này không mở được (file hỏng hoặc không phải video). Hãy tải lại file gốc từ Gemini."
CLIP_TOO_SHORT = (
    "Clip quá ngắn (cần dài ít nhất "
    + f"{video_motion.MIN_CLIP_S:.1f}".replace(".", ",")
    + " giây). Hãy tải clip dài khoảng 8 giây."
)
CLIP_TOO_BIG = "Clip nặng quá 1 GB. Hãy cắt ngắn clip trên điện thoại rồi tải lại."
IMAGE_TOO_BIG = "Ảnh quá lớn (tối đa 15 MB). Hãy chụp lại hoặc chia sẻ ảnh nhỏ hơn."
CARD_FILE = re.compile(r"^_the_\d{1,3}\.png$")  # travel text cards (DR-0017)
OWN_FILE = studio_travel.OWN_FILE   # DR-0019: tu_chup_N, served only for travel folders
CLIP_FILE = re.compile(r"^clip_\d+\.mp4$")  # travel stock clips, previewed in the scene's 9:16 frame (DR-0015)
STAGING_FILE = re.compile(r"^anh_sp_([1-9]|10)\.(png|jpg|jpeg|webp)$")  # 1..MAX_PRODUCT_IMAGES
OWN_STAGING_FILE = layout_rules.OWN_FILE_RE   # DR-0029: n = 1..10, fixed by n
OWN_STAGING_EXTS = (".jpg", ".png", ".webp", ".mp4", ".mov")
OWN_LABELS = layout_rules.OWN_LABELS
OWN_NOTE_MAX = layout_rules.OWN_NOTE_MAX
OWN_ACK_TEXT = {"self_shot": "Hình/clip này do tôi tự quay", "self_bought": "Tôi tự bỏ tiền mua hàng này",
                "no_private_info": "Hình/clip không lộ thông tin riêng (tên, số điện thoại, địa chỉ, mặt người)"}
OWN_BAD = "Chỉ nhận ảnh JPG, PNG, WEBP, HEIC hoặc clip MP4, MOV. Hãy chọn file khác."
LOCAL_HOSTS = {"127.0.0.1", "localhost"}

# demo.py exit codes (EXIT_REVOICE_FAILED, EXIT_NOT_READY; travel: 5 wrong number, 6 stale facts)
ERROR_KINDS = {3: "revoice", 4: "not_ready", 5: "fact_check", 6: "facts_stale", 7: "drive_failed",
               9: "layout_not_ready", 12: "rewrite_failed", 13: "unvoiced",
               14: "lipsync_rebuild", 15: "price_changed", 16: "buffer_failed"}   # 14/15: --presenter-lipsync (DR-0025)
JOB_NAMES = {"create": "viết kịch bản", "render": "dựng lại video", "approve": "duyệt video",
             "capcut": "xuất CapCut", "rewrite": "AI viết lại", "continue": "dựng video theo bố cục",
             "presenter_lipsync": "tạo người dẫn nói", "buffer": "gửi sang Buffer"}
CANCEL_NO_JOB = "Không có việc nào đang chạy"
CANCEL_APPROVE = "Đang duyệt và tải lên Drive, không dừng giữa chừng được"
BACKUP = "script.before-layout.json"   # written by "Sửa bố cục", removed by demo.py --continue (C-0014-10)
LOCK_REASONS = {"product": "Cảnh này cố định vì video sản phẩm phải kết bằng lời kêu gọi mua",
                "topic": "Cảnh này cố định vì video luôn kết bằng lời chào kênh"}
STAGED_MSG = "Video đang soạn bố cục. Hãy bấm Dựng video theo bố cục này trước."


def _validate_price(price: Optional[int]) -> Optional[int]:
    """Rule C-0007-2: only 0 (hide price) or integer >= 1000 VND is valid; reject < 0 and 1..999."""
    if price is None:
        return None
    if price < 0:
        raise HTTPException(status_code=400, detail="Giá không được âm")
    if 0 < price < 1000:
        raise HTTPException(
            status_code=400,
            detail="Giá đang dưới 1.000đ. Kiểm tra lại xem bạn có gõ thiếu 3 số 0 (ví dụ 189.000) không, hoặc nhập 0 nếu muốn ẩn giá.",
        )
    return int(price)


# ---------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------

def _storage_root() -> Path:
    storage = Path(settings.STORAGE_PATH)
    return storage if storage.is_absolute() else REPO_ROOT / storage


def _logs_root() -> Path:
    # Outside the video folders: approving uploads the whole folder to Drive and may delete it.
    return _storage_root() / "studio-logs"


def _staging_root() -> Path:
    return _logs_root() / "staging"


def _slots_meta_path() -> Path:
    return _staging_root() / "slots.json"


def _read_slots_meta() -> dict:
    data = _read_json(_slots_meta_path())
    return {
        "preview": list(data.get("preview") or []),
        "overrides": dict(data.get("overrides") or {}),
    }


def _write_slots_meta(meta: dict) -> None:
    _staging_root().mkdir(parents=True, exist_ok=True)
    _write_json(_slots_meta_path(), meta)


def _clear_staging() -> None:
    root = _staging_root()
    if not root.is_dir():
        return
    for f in root.iterdir():
        if f.is_file():
            f.unlink(missing_ok=True)


def _studio_csv_path() -> str:
    env_csv = (os.environ.get("STUDIO_CSV_PATH") or "").strip()
    if env_csv:
        return env_csv
    default_storage = (REPO_ROOT / "storage").resolve()
    if _storage_root().resolve() != default_storage:
        tmp_csv = _logs_root() / "products.csv"
        if not tmp_csv.is_file() and (REPO_ROOT / "products.csv").is_file():
            _logs_root().mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO_ROOT / "products.csv", tmp_csv)
        if tmp_csv.is_file():
            return str(tmp_csv)
    if (REPO_ROOT / "products.csv").is_file():
        return str(REPO_ROOT / "products.csv")
    return ""


def _open_sheet(tab: str = "Tiktok"):
    import product_sources

    sheet_ref = (os.environ.get("SPREADSHEET_ID") or settings.SPREADSHEET_ID or "").strip()
    creds_path = Path(settings.GOOGLE_APPLICATION_CREDENTIALS or "google-credentials.json")
    if not creds_path.is_absolute():
        creds_path = REPO_ROOT / creds_path
    csv_path = _studio_csv_path() if not (sheet_ref and creds_path.is_file()) else ""
    try:
        return product_sources.open_product_sheet(
            sheet_ref=sheet_ref,
            tab=tab,
            credentials=str(creds_path),
            csv_path=csv_path,
        )
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Chưa kết nối được Google Sheet. Bạn hãy kiểm tra cài đặt hoặc chuyển sang mục Dán link TikTok Shop.",
        )


def _folders() -> List[Path]:
    # every kind folder (product/ sport/ travel/) plus the old storage/videos/ (issue #51);
    # a folder still in the layout step has no video.mp4 yet (DR-0014)
    return [p for p in video_paths.video_dirs()
            if (p / "video.mp4").is_file() or _read_json(p / "script.json").get("stage")]


def _folder_or_404(name: str) -> Path:
    for folder in _folders():
        if folder.name == name:
            return folder
    raise HTTPException(status_code=404, detail="Không tìm thấy video này")


def _failed_folders() -> List[Path]:
    """DR-0027: a create that died leaves a folder with no video.mp4 and no stage. Listed so it can be seen and
    deleted, nothing more (C-0027-3: not part of _folders(), so every other endpoint still answers 404)."""
    shown = {p.name for p in _folders()}
    out = []
    for p in video_paths.video_dirs():
        if p.name in shown or p.name.startswith("_"):
            continue
        # D-14: a folder anything is still writing (this job, travel_daily, poetry, a CLI run) is not "failed" yet
        if time.time() - _newest_mtime(p) < STUDIO_JOB_TIMEOUT_S:
            continue
        out.append(p)
    return out


def _newest_mtime(folder: Path) -> float:
    """Latest change of the folder or anything inside it (also _work/)."""
    newest = 0.0
    for root, dirs, files in os.walk(folder):
        for n in [root] + [os.path.join(root, f) for f in files + dirs]:
            try:
                newest = max(newest, os.lstat(n).st_mtime)
            except OSError:
                pass
    return newest


def _folder_or_failed_or_404(name: str) -> Path:
    for folder in _folders() + _failed_folders():
        if folder.name == name:
            return folder
    raise HTTPException(status_code=404, detail="Không tìm thấy video này")


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _editable(folder: Path) -> bool:
    """Folders made by demo.py. Exercise videos made outside the repo (no product.json) are view-only."""
    script = _read_json(folder / "script.json")
    return ((folder / "product.json").is_file() or studio_travel.is_travel(folder)) and bool(script.get("segments"))


def _title(folder: Path, product: dict, script: dict) -> str:
    """Product name; for view-only folders the first caption line, else the folder name without its timestamp."""
    if product.get("name"):
        return str(product["name"])
    if studio_travel.is_travel(folder):
        question = str(_read_json(folder / "topic.json").get("question") or "").strip()
        if question:
            return question[:80]
    caption = str(script.get("caption") or "").strip().splitlines()   # str(): a hand-edited non-string must not 500 the list
    if caption:
        return caption[0][:60]
    return re.sub(r"^\d{8}_\d{6}_", "", folder.name).replace("-", " ").replace("_", " ") or folder.name


def _label(folder: Path) -> str:
    if not _editable(folder):
        return "view_only"
    if _read_json(folder / "script.json").get("stage"):
        return "layout"
    if (folder / "prompts.txt").is_file():
        return "needs_images"
    if (folder / "post.txt").is_file():
        return "drive_failed" if (folder / "_drive_failed").is_file() else "approved"
    if studio_travel.is_travel(folder):   # DR-0015: every picture needs a person's yes before approval
        script = _read_json(folder / "script.json")
        if not studio_travel.has_checked_pictures(script):   # same rule that locks Duyệt in studio.html
            return "legacy"
        if studio_travel.has_checked_pictures(script) and studio_travel.unconfirmed(folder, script):
            return "needs_check"
        if studio_travel.claim_flags(script):
            return "needs_words"
    return "review"


def _scene_image(folder: Path, index: int, seg: Optional[dict] = None) -> Optional[str]:
    """canh_{index+1}. In the layout step the position is not the file's owner: the scene's audio_path
    says which canh_N it owns (C-0014-1), a scene without audio has no image yet."""
    if seg is not None:
        m = re.match(r"^audio_(\d+)\.mp3$", Path(seg.get("audio_path") or "").name)
        if not m:
            return None
        index = int(m.group(1))
    for ext in IMAGE_EXTS:
        if (folder / f"canh_{index + 1}{ext}").is_file():
            return f"canh_{index + 1}{ext}"
    return None


def _image_prompts(folder: Path) -> dict:
    """Scene number → prompt text to paste into the Gemini app, read from prompts.txt."""
    path = folder / "prompts.txt"
    if not path.is_file():
        return {}
    prompts, scene, body = {}, None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^CẢNH (\d+) —", line)
        if m:
            scene, body = int(m.group(1)), []
        elif scene is not None and line.startswith("="):
            prompts[scene] = "\n".join(body).strip()
            scene = None
        elif scene is not None and not line.startswith("-" * 10):
            body.append(line)
    if scene is not None:
        prompts[scene] = "\n".join(body).strip()
    return prompts


def _file_url(folder: Path, name: str) -> str:
    stamp = int((folder / name).stat().st_mtime)
    return f"/api/studio/videos/{folder.name}/files/{name}?v={stamp}"


def _product_images(folder: Path, product: dict) -> list:
    items = []
    for k, src in enumerate((product.get("images") or [])[:MAX_PRODUCT_IMAGES]):
        local = src if SERVED_FILE.match(src or "") and (folder / src).is_file() else None
        cached = f"img_{k}.jpg" if (folder / f"img_{k}.jpg").is_file() else None
        if local:
            url = _file_url(folder, local)
        elif src.startswith(("http://", "https://")):
            url = _file_url(folder, cached) if cached else src
        else:
            url = None  # a path elsewhere on this computer
        items.append({"slot": k, "url": url, "uploaded": bool(local)})
    return items


def _voice_engine(script: dict) -> tuple:
    """(engine, known). Folders made before DR-0001 have no tts_provider: guess like demo.tts_provider()."""
    if script.get("tts_provider"):
        return script["tts_provider"], True
    guess = (settings.TTS_PROVIDER or ("gemini" if settings.GEMINI_API_KEY else "edge")).strip().lower()
    return guess, False


def _voice(script: dict) -> dict:
    """Which voice the video has, read from the first segment's tts_model / tts_fallback (written by
    demo.generate_voiceovers) and tts_provider. No quota rule lives here.
    voice_role: "main" | "backup" | "free" | None (older folders with nothing recorded)."""
    segments = [s for s in (script.get("segments") or []) if isinstance(s, dict)]
    first = next((s for s in segments if "tts_model" in s), segments[0] if segments else {})   # as demo.py does
    if "tts_model" in first:
        model, reason = first.get("tts_model"), first.get("tts_fallback")
        role = "free" if not model else "backup" if reason else "main"
    else:
        model, reason = None, None
        role = {"gemini": "main", "edge": "free"}.get(script.get("tts_provider"))
    return {"voice_role": role, "voice_reason": reason, "voice_model": model, "voice_calls": len(segments)}


# ---------------------------------------------------------------------------
# Guards
# ---------------------------------------------------------------------------

def require_studio(request: Request, x_studio: Optional[str] = Header(None)) -> None:
    """CSRF + DNS-rebinding guard for write endpoints."""
    # Remote host (DR-0031): HostGate in creator_main already checked identity, Origin and Fetch-Metadata.
    remote = (settings.STUDIO_REMOTE_HOST or "").strip().lower()
    if x_studio != "1" or request.url.hostname not in LOCAL_HOSTS | ({remote} if remote else set()):
        raise HTTPException(status_code=403, detail="Chỉ trang Studio trên máy này được sửa video")


def _editable_or_409(folder: Path) -> None:
    if not _editable(folder):
        raise HTTPException(status_code=409, detail="Video này chỉ xem được, không sửa được trên Studio")


def _not_staged_or_409(folder: Path) -> None:
    """C-0014-9: while the layout step is open, files follow the old layout; only the layout screen may act."""
    if _read_json(folder / "script.json").get("stage"):
        raise HTTPException(status_code=409, detail=STAGED_MSG)


# ---------------------------------------------------------------------------
# Background job (one at a time)
# ---------------------------------------------------------------------------

_job_lock = threading.Lock()
_job: dict = {}
_proc: Optional[subprocess.Popen] = None
_lockfile_lock = threading.RLock()   # job.pid: read-judge-remove and write never interleave (R-2)


def _lock_path() -> Path:
    return _logs_root() / "job.pid"


def _pid_is_demo(pid: int) -> bool:
    """Alive and its command line contains demo.py (a reused pid of another program is not our job, R-1)."""
    try:
        out = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "demo.py" in out and "<defunct>" not in out


def _write_lock(proc: subprocess.Popen, action: str, folder: str, log_path: Path) -> None:
    with _lockfile_lock:
        _logs_root().mkdir(parents=True, exist_ok=True)
        _write_json(_lock_path(), {"version": 1, "pid": proc.pid, "pgid": proc.pid, "action": action,
                                   "folder": folder, "log": str(log_path), "started_at": _job["started_at"]})


def _drop_lock(pid: Optional[int] = None) -> None:
    with _lockfile_lock:
        cur = _read_json(_lock_path())
        if pid is None or (isinstance(cur, dict) and cur.get("pid") == pid):
            _lock_path().unlink(missing_ok=True)


def _read_lock() -> dict:
    """The job in job.pid when it still runs, else {} (dead / reused / broken lock is removed). A job that
    outlived its Studio and passed the 20 minutes is killed here (C-0020-4)."""
    with _lockfile_lock:
        data = _read_json(_lock_path())
        data = data if isinstance(data, dict) else {}
        pid = data.get("pid")
        if not (isinstance(pid, int) and pid > 1 and data.get("pgid") == pid   # never signal a group that is not the job's

                and isinstance(data.get("started_at"), (int, float)) and isinstance(data.get("log"), str)
                and _pid_is_demo(pid)):
            _lock_path().unlink(missing_ok=True)
            return {}
        if time.time() - data["started_at"] > STUDIO_JOB_TIMEOUT_S:
            try:
                with open(data["log"], "a", encoding="utf-8") as log:
                    log.write("\n[JOB_TIMEOUT] Việc này chạy quá 20 phút nên đã tự dừng. Hãy bấm làm lại.\n")
                os.killpg(data["pgid"], signal.SIGKILL)
            except (OSError, ProcessLookupError, PermissionError):
                pass
            _lock_path().unlink(missing_ok=True)
            return {}
        return data


def _live_job() -> dict:
    """The running job: our own child, else one left by an earlier Studio process (job.pid). {} when none."""
    if _proc is not None and _proc.poll() is None:
        pid = getattr(_proc, "pid", None)
        return {**_job, "pid": pid, "pgid": pid}
    return _read_lock()


def _job_running() -> bool:
    return bool(_live_job())


def _no_job_or_409() -> None:
    job = _live_job()
    if job:
        what = JOB_NAMES.get(job.get("action", ""), "")
        raise HTTPException(status_code=409,
                            detail=f"Đang có một việc khác chạy{f' ({what})' if what else ''}. Đợi xong rồi thử lại sau ít phút.")


# DR-0024: the agent review runs beside the job slot (C-0024-5): one process, its own lock, killed when too slow.
_review_lock = threading.Lock()
_review_proc: Optional[subprocess.Popen] = None


def _start_review(folder: Path) -> bool:
    """Start `demo.py --review`. Returns False when review is off (nothing is created) or one already runs."""
    global _review_proc
    if not script_review.agent_name():
        return False
    with _review_lock:
        if _review_proc is not None and _review_proc.poll() is None:
            if not (folder / script_review.RESULT).is_file():   # D-11: the second one is skipped, not queued
                script_review._write(folder / script_review.RESULT, {
                    "version": 1, "status": "skipped", "reason": "busy", "scenes": [], "at": script_review._now(),
                    "layout_hash": layout_rules.layout_hash(_read_json(folder / "script.json").get("segments"))})
            return False
        _logs_root().mkdir(parents=True, exist_ok=True)
        with open(_logs_root() / f"{folder.name}.review.log", "w", encoding="utf-8") as log:
            _review_proc = subprocess.Popen([sys.executable, str(DEMO), "--review", str(folder)], cwd=str(REPO_ROOT),
                                            stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                                            env={**script_review.safe_env(), "PYTHONIOENCODING": "utf-8"})   # C-0024-2: no API keys
        proc = _review_proc

    def _guard() -> None:   # demo.py has its own timeout; this only covers a hung demo.py itself
        try:
            proc.wait(timeout=script_review.timeout_s() + 30)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
    threading.Thread(target=_guard, daemon=True).start()
    return True


def _review_after(action: str, folder: str, log_path: Path) -> None:
    """After a successful create / rewrite: review the new script (never raises, never blocks the job)."""
    try:
        if action == "create":
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            folder = next((l.split("Studio folder:", 1)[1].strip() for l in reversed(lines) if "Studio folder:" in l), "")
        path = next((f for f in _folders() if f.name == folder), None) if folder else None
        if path and (_read_json(path / "script.json").get("stage") == "script_review" or studio_travel.is_travel(path)):
            _start_review(path)
    except Exception:   # a review problem must not touch the job
        pass


def _watch(proc: subprocess.Popen, log_path: Path, action: str = "", folder: str = "") -> None:
    """C-0020-4: a demo.py run that hangs is killed so the next job can start. Drops job.pid when it ends."""
    try:
        proc.wait(timeout=STUDIO_JOB_TIMEOUT_S)
        _drop_lock(proc.pid)
        if proc.returncode == 0 and action in ("create", "rewrite"):
            _review_after(action, folder, log_path)
    except subprocess.TimeoutExpired:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write("\n[JOB_TIMEOUT] Việc này chạy quá 20 phút nên đã tự dừng. Hãy bấm làm lại.\n")
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
        proc.wait()
        _drop_lock(proc.pid)


def _start_job(action: str, folder: Path, args: list, before=None) -> dict:
    """before(): writes/validation that must happen under the same lock as the job start (C-0014-14)."""
    global _proc
    with _job_lock:
        _no_job_or_409()
        if before:
            before()
        _logs_root().mkdir(parents=True, exist_ok=True)
        log_path = _logs_root() / f"{folder.name}.log"
        log = open(log_path, "w", encoding="utf-8")
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
        try:
            _proc = subprocess.Popen([sys.executable, str(DEMO), *args, str(folder)],
                                     cwd=str(REPO_ROOT), stdout=log, stderr=subprocess.STDOUT, env=env,
                                     start_new_session=True)
        finally:
            log.close()  # the child keeps its own handle
        _job.clear()
        _job.update(action=action, folder=folder.name, log=str(log_path), started_at=time.time())
        _write_lock(_proc, action, folder.name, log_path)
        threading.Thread(target=_watch, args=(_proc, log_path, action, folder.name), daemon=True).start()
        return job_status()


def _start_create_job(spec: Optional[dict], args: Optional[list] = None) -> dict:
    """spec → demo.py --create-json; args (travel) → demo.py <args> as given."""
    global _proc
    with _job_lock:
        _no_job_or_409()
        _logs_root().mkdir(parents=True, exist_ok=True)
        if args is None:
            spec_path = _logs_root() / "create-input.json"
            _write_json(spec_path, spec)
            args = ["--create-json", str(spec_path)]
        log_path = _logs_root() / "create.log"
        log = open(log_path, "w", encoding="utf-8")
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8",
               "STUDIO_STAGING_DIR": str(_staging_root())}
        try:
            _proc = subprocess.Popen(
                [sys.executable, str(DEMO), *args],
                cwd=str(REPO_ROOT),
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
            )
        finally:
            log.close()
        _job.clear()
        _job.update(action="create", folder="", log=str(log_path), started_at=time.time())
        _write_lock(_proc, "create", "", log_path)
        threading.Thread(target=_watch, args=(_proc, log_path, "create"), daemon=True).start()
        return job_status()


def _log_lines(path: str, n: int = 40) -> list:
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return [line for line in lines if line.strip()][-n:]


@router.get("/job")
def job_status():
    live = _live_job()
    src = _job or live   # after a Studio restart only job.pid knows the job
    if not src:
        return {"state": "idle"}
    lines = _log_lines(src["log"], n=80)
    folder = src["folder"]
    if src["action"] in ("create", "continue"):   # both print "Studio folder: <name>"
        found = next(
            (line.split("Studio folder:", 1)[1].strip() for line in reversed(lines) if "Studio folder:" in line),
            None,
        )
        if found:
            folder = found
            src["folder"] = found
    status = {"action": src["action"], "folder": folder, "log": lines[-15:]}
    if src["action"] == "presenter_lipsync":   # DR-0025 Q-15: "[LIPSYNC_PROGRESS] k/n" printed by demo.py
        hit = next((re.fullmatch(r"\[LIPSYNC_PROGRESS\]\s*(\d+)/(\d+)", l.strip()) for l in reversed(lines)
                    if l.strip().startswith("[LIPSYNC_PROGRESS]")), None)
        status["progress"] = {"done": int(hit.group(1)), "total": int(hit.group(2))} if hit else None
    if live:
        return {**status, "state": "running"}
    code = _proc.returncode if _proc else -1
    if code == 0 and not src.get("cancelled"):
        drive = next((line.split("Drive:", 1)[1].strip() for line in lines if "Drive: https://" in line), None)
        fc = [l.strip() for l in lines if l.strip().startswith("[FACT_CHECK] ")]   # log[-15:] may have lost them
        lip = [l.strip() for l in lines if l.strip().startswith("[LIPSYNC_FALLBACK] ")] if src["action"] == "presenter_lipsync" else []
        done = {**status, "state": "done", "drive_link": drive, "notices": (fc + lip + [l.strip() for l in lines
                                         if l.strip().startswith(("[ARCHIVE_FAILED] ", "[BUFFER_QUEUED] ", "[BUFFER_FAILED] "))])[-8:],
                "folder_kept": bool(folder and video_paths.find(folder))}
        if src["action"] == "presenter_lipsync":   # DR-0025 Q-11: only "rebuilt" means video.mp4 is the new one
            done["rebuilt"] = any(l.strip().startswith("[LIPSYNC_REBUILT]") for l in lines)
        return done
    prefixes = ["[FACT_CHECK] ", "[FACTS_STALE] ", "[DRIVE_FAILED] ", "[ARCHIVE_FAILED] ", "[JOB_TIMEOUT] ", "[JOB_CANCELLED] ", "[LIPSYNC_FALLBACK] ", "[BUFFER_QUEUED] ", "[BUFFER_FAILED] "] + (["❌ "] if code == 9 else [])
    notices = [l.strip() for l in lines if l.strip().startswith(tuple(prefixes))]
    kind = "cancelled" if src.get("cancelled") else ERROR_KINDS.get(code, "failed")
    return {**status, "state": "error", "error_kind": kind,
            "notices": notices[-8:], "repo_root": str(REPO_ROOT)}


@router.post("/job/cancel", dependencies=[Depends(require_studio)])
def cancel_job():
    """DR-0027: stop the running job (SIGTERM to its group, SIGKILL after CANCEL_GRACE_S). Files are left as they are."""
    with _job_lock:   # held until the group is gone (up to ~15 s) on purpose: a child ffmpeg may still be writing files
        job = _live_job()
        if not job:
            raise HTTPException(status_code=409, detail=CANCEL_NO_JOB)
        if job.get("action") == "approve":   # a cut Drive upload leaves a half folder there (Q-1)
            raise HTTPException(status_code=409, detail=CANCEL_APPROVE)
        pgid = job["pgid"]
        try:
            os.killpg(pgid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):   # it just finished by itself: report what really happened
            _drop_lock(job["pid"])
            return job_status()
        if not _job:   # orphan after a restart: make GET /job say "cancelled"
            _job.update(action=job["action"], folder=job["folder"], log=job["log"], started_at=job["started_at"])
        _job["cancelled"] = True
        with open(job["log"], "a", encoding="utf-8") as log:
            log.write("\n[JOB_CANCELLED] Bạn đã dừng việc này. Phần đã làm được vẫn giữ lại.\n")
        deadline = time.time() + CANCEL_GRACE_S
        while True:
            try:
                os.killpg(pgid, 0)   # only asks "still there?"
            except (ProcessLookupError, PermissionError):
                break
            if time.time() > deadline:
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                break
            time.sleep(0.1)
        if _proc is not None and _proc.pid == pgid:
            try:
                _proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        _drop_lock(job["pid"])
        return job_status()


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

@router.get("/voice-quota")
def voice_quota():
    """Gemini TTS quota estimate from `demo.py --tts-status` (reads the local ledger, no Gemini call).
    Read-only, works while a job runs. Any failure → {"available": false}, never a 500."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        done = subprocess.run([sys.executable, str(DEMO), "--tts-status"], cwd=str(REPO_ROOT), env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=15)
        lines = [line for line in done.stdout.splitlines() if line.strip()]
        data = json.loads(lines[-1]) if done.returncode == 0 and lines else None
    except (OSError, ValueError, subprocess.SubprocessError):
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        return {"available": False}
    return {**data, "available": True}


def _list_kind(label: str, folder: Path, product: dict) -> str:
    """DR-0030 (read-only, for the list filter): product | topic | travel | other (exercise, poetry, view-only)."""
    if label == "view_only":
        return "other"
    return _kind_of(folder, product)


@router.get("/videos")
def list_videos():
    items = []
    for folder in _folders():
        product = _read_json(folder / "product.json")
        script = _read_json(folder / "script.json")
        label = _label(folder)
        items.append({
            "folder": folder.name,
            "title": _title(folder, product, script),
            "label": label,
            "kind": _list_kind(label, folder, product),
            "updated": int(((folder / "video.mp4") if (folder / "video.mp4").is_file()
                            else (folder / "script.json")).stat().st_mtime),
            "voice_role": _voice(script)["voice_role"],
            "has_video": (folder / "video.mp4").is_file(),
        })
    for folder in _failed_folders():
        items.append({"folder": folder.name, "title": _title(folder, {}, {}), "label": "create_failed",
                      "updated": int(folder.stat().st_mtime), "voice_role": None, "has_video": False, "kind": "other"})
    real = {i["folder"] for i in items if i["label"] != "create_failed"}
    items = [i for i in items if i["label"] != "create_failed" or not video_paths.find_archived(i["folder"])]
    for rec in video_paths.archived_dirs():   # DR-0026: a real folder wins on the same name, a failed-create one does not
        if rec.name not in real:
            info = _archived_info(rec)
            items.append({"folder": rec.name, "title": info["title"], "label": "archived",
                          "updated": int((rec / "approved.json").stat().st_mtime),
                          "voice_role": "", "has_video": False, "kind": _archived_kind(rec)})
    return {"videos": items, "drive": bool(settings.DRIVE_FOLDER_ID)}


def _archived_kind(rec: Path) -> str:
    """DR-0030: list filter kind of an approved record. approved.json 'kind' is product | travel | sport (topic, exercise, poetry)."""
    meta, product = _read_json(rec / "approved.json"), _read_json(rec / "product.json")
    meta = meta if isinstance(meta, dict) else {}
    if isinstance(product, dict) and product.get("kind") == "topic":
        return "topic"
    k = str(meta.get("kind") or "")
    return k if k in ("product", "travel") else "other"


def _archived_info(rec: Path) -> dict:
    """Read-only view of an approved record (DR-0026); tolerant of a broken approved.json / missing script.json."""
    def obj(name):
        d = _read_json(rec / name)
        return d if isinstance(d, dict) else {}
    meta, script, product = obj("approved.json"), obj("script.json"), obj("product.json")
    tags = script.get("hashtags")
    hashtags = " ".join(str(t) for t in tags) if isinstance(tags, list) else ""
    caption = str(script.get("caption") or "").strip()
    segs = script.get("segments")
    link = str(meta.get("drive_link") or "")
    return {
        "title": _title(rec, product, script), "caption": caption, "hashtags": hashtags,
        "post_text": f"{caption} {hashtags}".strip(),
        "drive_link": link if link.startswith("https://drive.google.com/") else None,
        "approved_at": str(meta.get("approved_at") or "") or None,
        "lines": [str(s.get("line") or "") for s in segs if isinstance(s, dict)] if isinstance(segs, list) else [],
        "product_url": next((u for u in [str(product.get("product_url") or "").strip()]
                             if u.lower().startswith(("http://", "https://"))), None),
    }


def _kind_of(path: Path, product: dict) -> str:
    return "travel" if studio_travel.is_travel(path) else "topic" if product.get("kind") == "topic" else "product"


def _scene_state(path: Path, seg: dict, kind: str, last: bool) -> dict:
    """Layout-step fields of one scene (DR-0014 4.2). Nothing here writes."""
    has_audio = bool(re.match(r"^audio_\d+\.mp3$", Path(seg.get("audio_path") or "").name)
                     and (path / Path(seg["audio_path"]).name).is_file())
    line = seg.get("line", "")
    locked = last and kind in LOCK_REASONS and seg.get("kind") == layout_rules.LOCKED_LAST[kind]
    return {"sid": seg.get("sid"), "brief": seg.get("brief", ""), "image_slot": seg.get("image_slot"),
            "has_audio": has_audio,
            "needs_voice": (not has_audio) or norm_line(line) != norm_line(seg.get("audio_line") or line),
            "locked": locked, "locked_reason": LOCK_REASONS[kind] if locked else ""}


def _scene_seconds(seg: dict, last: bool) -> Optional[float]:
    """Total duration of a scene (voice + GAP + END_HOLD on the last scene), or None when unvoiced."""
    dur = float(seg.get("duration") or 0)
    return dur + SCENE_GAP_S + (SCENE_END_HOLD_S if last else 0.0) if dur > 0 else None


# One normaliser for Studio and demo.py (layout_rules, DR-0014 A2)
norm_line = layout_rules.norm_line


def _own_media_detail(path: Path, product: dict) -> list:
    out, valid = [], layout_rules.valid_own_media(product.get("own_media"), path)
    for e in layout_rules.own_entries(product.get("own_media")):
        ok = e["n"] in valid
        out.append({"n": e["n"], "label": e["label"], "label_text": OWN_LABELS[e["label"]], "note": e["note"],
                    "type": e["type"], "available": ok, "url": _file_url(path, e["file"]) if ok else None})
    return out


def _own_scene_state(segments: list, own_list: list, raw: list) -> None:
    """DR-0029 4.1 / C-0029-6: what each scene shows and at most one warning line per scene (never blocks)."""
    by_n = {m["n"]: m for m in own_list}
    for s, seg in zip(segments, raw):
        n = seg.get("own_media")
        n = n if isinstance(n, int) and by_n.get(n, {}).get("available") else None
        if s["kind"] not in ("product", "story"):   # the cta never takes an own picture
            pic, warn = None, ""
        elif s.get("has_clip"):
            pic = "clip"
            warn = (f"Cảnh này đang dùng clip tải sau khi dựng, không dùng hình tự quay {n}." if n
                    else "Cảnh này đang dùng clip tải sau khi dựng, không phải hình tự quay.")
        elif s["kind"] == "story" and s.get("image_url"):   # a character picture: demo._scene_plan puts it first
            pic = "character"
            warn = f"Cảnh này đang dùng ảnh nhân vật đã tải, không dùng hình tự quay {n}." if n else ""
        elif n:
            pic, warn = "own", ""
        else:
            pic = "link"
            warn = ("Cảnh này chưa có hình riêng. Chọn hình tự quay, hoặc tải ảnh nhân vật sau khi dựng."
                    if s["kind"] == "story" else
                    "Cảnh mở đầu đang dùng ảnh từ link. Nên chọn hình bạn cầm hoặc dùng hàng để người xem tin hơn."
                    if s["index"] == 0 else "Cảnh này đang dùng ảnh từ link, không phải hàng bạn đã mua.")
        s.update(own_media=n, own_media_label=by_n[n]["label_text"] if n else "", picture=pic, own_media_warning=warn)


@router.get("/videos/{folder}")
def video_detail(folder: str):
    real = _folders()
    failed = [f for f in _failed_folders() if f not in real]
    rec = video_paths.find_archived(folder)   # DR-0026
    if rec is not None and not any(f.name == folder for f in real):   # record beats a failed-create folder of the same name
        info = _archived_info(rec)
        return {"folder": rec.name, "label": "archived", "has_video": False, "video_url": None, "stage": None,
                "drive": bool(settings.DRIVE_FOLDER_ID), "voice_role": "",
                "buffer": buffer_publish.public_view(rec), **info}
    path = next((f for f in real + failed if f.name == folder), None)
    if path is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy video này")
    if path not in real:
        return {"folder": path.name, "title": _title(path, {}, {}), "label": "create_failed", "stage": None,
                "has_video": False, "video_url": None, "caption": "", "hashtags": "", "post_text": ""}
    script = _read_json(path / "script.json")
    product = _read_json(path / "product.json")
    hashtags = " ".join(str(t) for t in script.get("hashtags") or [])
    caption = str(script.get("caption") or "").strip()
    has_video = (path / "video.mp4").is_file()
    detail = {
        "folder": path.name,
        "title": _title(path, product, script),
        "label": _label(path),
        "stage": script.get("stage"),
        "has_video": has_video,
        "can_cancel_layout": bool(script.get("stage")) and (path / BACKUP).is_file(),
        "interrupted": (path / "_rename_plan.json").is_file(),   # an earlier --continue was cut short
        "video_url": (f"/api/studio/videos/{path.name}/video?v={int((path / 'video.mp4').stat().st_mtime)}"
                      if has_video else None),
        "caption": caption,
        "hashtags": hashtags,
        "post_text": f"{caption} {hashtags}".strip(),
        "drive": bool(settings.DRIVE_FOLDER_ID),
        "buffer": buffer_publish.public_view(path),   # DR-0037
        # --keep-local: the record exists next to the real folder (DR-0026)
        "drive_link": _archived_info(rec)["drive_link"] if rec else None,
        # shown as a link so the operator can open the shop page and copy images (http/https only)
        "product_url": next((u for u in [str(product.get("product_url") or "").strip()]
                             if u.lower().startswith(("http://", "https://"))), None),
        **_voice(script),  # also for view-only folders (exercise videos)
    }
    if detail["label"] == "view_only":
        return detail

    engine, known = _voice_engine(script)
    kind = _kind_of(path, product)
    staged = bool(script.get("stage"))
    if staged and not script.get("tts_provider") and product.get("voice") in ("edge", "gemini"):
        engine, known = product["voice"], True   # not voiced yet: the engine the operator picked
    prompts = _image_prompts(path)
    segments = []
    any_clip = False
    n_segs = len(script["segments"])
    for i, seg in enumerate(script["segments"]):
        last = i == n_segs - 1
        image = (_scene_image(path, i, seg if staged else None)) if seg.get("kind") == "story" else None
        segments.append({
            **(_scene_state(path, seg, kind, last) if kind != "travel" else {}),
            "index": i,
            "kind": seg.get("kind", "product"),
            "speaker": seg.get("speaker", "narrator"),
            "line": seg.get("line", ""),
            "audio_line": seg.get("audio_line") or seg.get("line", ""),
            "text": seg.get("text", ""),
            "image_url": _file_url(path, image) if image else None,
            "image_prompt": prompts.get(i + 1, ""),
        })
        if kind != "travel":   # DR-0020: one clip per scene; travel has its own media (DR-0015)
            clip = _scene_clip(path, i)
            any_clip = any_clip or bool(clip)
            dur = _scene_seconds(seg, last)
            segments[-1].update(
                clip_name=clip, clip_url=_file_url(path, clip) if clip else None, has_clip=bool(clip),
                has_image=bool(segments[-1]["image_url"]), image_has_text=bool(seg.get("image_has_text")),
                clip_warning=seg.get("clip_warning"),
                scene_duration=round(dur, 1) if dur is not None else None)
    own_list = _own_media_detail(path, product) if kind == "product" else []
    if own_list:
        _own_scene_state(segments, own_list, script["segments"])
    result = {
        **detail,
        "kind": kind,
        "own_media": own_list,   # DR-0029: [] for videos without "Hàng tôi đã mua"
        "own_first_missing": bool(own_list) and bool(segments) and segments[0].get("picture") in ("link", "clip"),   # C-0029-6
        "hook": script.get("hook", ""),
        "price": int(product.get("price") or 0),
        "style": script.get("style", ""),
        "segments": segments,
        "product_images": _product_images(path, product),
        "voice_engine": engine,
        "voice_engine_known": known,
        "needs_render": bool(script.get("needs_render")),
        "capcut": _read_json(path / "capcut.json") or None,  # DR-0013
        # DR-0020: demo.py marks a motion build (DR-0016); older videos look different after "Dựng lại"
        "is_legacy_render": has_video and not script.get("motion_rendered"),
        "has_ai_content": any_clip or engine == "gemini" or any(s.get("image_url") for s in segments),
    }
    result["presenter"] = _presenter_detail(script, kind, _edge_voices(path, kind))   # DR-0025
    result["review"] = script_review.public_view(path, script["segments"])   # DR-0024, None = never reviewed
    result["review_on"] = bool(script_review.agent_name())
    if studio_travel.is_travel(path):
        result.update(studio_travel.travel_detail(path, script))
        for s in result["segments"]:
            own = ai = None
            if s["kind"] not in studio_travel.END_KINDS and s["subject"] is not None:
                own, ai = studio_travel.own_file(path, s["index"]), _scene_image(path, s["index"])
            upload = own or ai
            shown = s.pop("media_file")
            built = str((studio_travel.scene_media(script, script["segments"][s["index"]]) or {}).get("file") or "")
            name = upload or shown
            s["uploaded"] = bool(upload)
            s["upload_kind"] = "own" if own else "ai" if ai else None
            s["upload_pending"] = bool(upload) and built != upload   # uploaded, not yet in the video
            s["own_warning"] = studio_travel.own_warning(path, own)
            s["image_url"] = _file_url(path, name) if name and (path / name).is_file() else None
            s["media_type"] = "video" if name.endswith(".mp4") else "image"
    return result


@router.get("/videos/{folder}/video")
def video_file(folder: str):
    if not (_folder_or_404(folder) / "video.mp4").is_file():
        raise HTTPException(status_code=404, detail="Chưa dựng video")
    return FileResponse(_folder_or_404(folder) / "video.mp4", media_type="video/mp4",
                        headers={"Cache-Control": "no-store"})


@router.get("/videos/{folder}/files/{name}")
def folder_file(folder: str, name: str):
    path = _folder_or_404(folder)
    allowed = SERVED_FILE.match(name) or ((CLIP_FILE.match(name) or CARD_FILE.match(name) or OWN_FILE.match(name))
                                          and studio_travel.is_travel(path))
    if not allowed or not (path / name).is_file():
        raise HTTPException(status_code=404, detail="Không có ảnh này")
    cache = "private, max-age=86400" if SCENE_CLIP_FILE.match(name) else "no-store"
    return FileResponse(path / name, headers={"Cache-Control": cache})


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

class SegmentEdit(BaseModel):
    line: str
    text: str = ""
    image_has_text: Optional[bool] = None  # DR-0020: the scene's picture/clip already shows words → no subtitle
    subs: Optional[Dict[str, str]] = None  # travel only: {language code: subtitle}
    subject: Optional[List[str]] = Field(None, max_length=10)  # travel only: what the scene's picture shows (DR-0015)
    card_text: Optional[str] = Field(None, max_length=120)  # travel only: words on a text card (DR-0017)


class PresenterEdit(BaseModel):
    """DR-0025 Q-15: script.json -> presenter. on=false turns the presenter off (keeps the other fields)."""
    id: Optional[str] = Field(None, max_length=64)
    image: int = 0
    layout: str = "xen_ke"
    position: str = "auto"
    on: bool = True


class VideoEdit(BaseModel):
    presenter: Optional[PresenterEdit] = None
    caption: Optional[str] = None
    hashtags: Optional[str] = None
    hook: Optional[str] = None
    price: Optional[int] = None
    segments: Optional[List[SegmentEdit]] = None


def _clean_hashtags(raw: str) -> list:
    tags = []
    for word in re.split(r"[\s,]+", raw or ""):
        word = word.strip().lstrip("#")
        if word:
            tags.append("#" + word)
    return list(dict.fromkeys(tags))


@router.put("/videos/{folder}", dependencies=[Depends(require_studio)])
def save_video(folder: str, edit: VideoEdit):
    with _job_lock:
        _no_job_or_409()
        return _save_video(folder, edit)


def _save_video(folder: str, edit: VideoEdit):
    path = _folder_or_404(folder)
    _editable_or_409(path)
    _not_staged_or_409(path)
    script = _read_json(path / "script.json")
    product = _read_json(path / "product.json")
    travel = studio_travel.is_travel(path)
    needs_render = False

    if travel and edit.caption is not None:
        studio_travel.check_chars(edit.caption, "Lời giới thiệu")
    if edit.caption is not None:
        if travel and edit.caption.strip() != (script.get("caption") or "").strip():
            script.pop("caption_check", None)
            needs_render = True   # approval waits for the build that reads the new words again
        script["caption"] = edit.caption.strip()
    if edit.hashtags is not None:
        script["hashtags"] = _clean_hashtags(edit.hashtags)
    if edit.hook is not None and not travel and edit.hook.strip() != (script.get("hook") or ""):
        script["hook"] = edit.hook.strip()
        needs_render = True
    if edit.price is not None and not travel:
        _validate_price(edit.price)
        if edit.price != int(product.get("price") or 0):
            product["price"] = edit.price
            needs_render = True
    if edit.segments is not None and travel:
        if studio_travel.apply_travel_edit(script, _read_json(path / "topic.json"), edit.segments):
            needs_render = True
    elif edit.segments is not None:
        segments = script["segments"]
        if len(edit.segments) != len(segments):
            raise HTTPException(status_code=400, detail="Số cảnh không khớp, hãy tải lại trang")
        for i, (seg, new) in enumerate(zip(segments, edit.segments)):
            line = re.sub(r"\s+", " ", new.line).strip()
            if not line:
                raise HTTPException(status_code=400, detail=f"Cảnh {i + 1}: lời đọc không được để trống")
            if len(line) > 300:
                raise HTTPException(status_code=400, detail=f"Cảnh {i + 1}: lời đọc quá dài")
            text = new.text.strip()
            if line != seg.get("line") or text != (seg.get("text") or ""):
                seg.setdefault("audio_line", seg.get("line", ""))  # folders made before DR-0001
                seg["line"], seg["text"] = line, text
                needs_render = True
            if new.image_has_text is not None and new.image_has_text != bool(seg.get("image_has_text")):
                seg["image_has_text"] = new.image_has_text
                needs_render = True

    if edit.presenter is not None and _apply_presenter(script, edit.presenter, _kind_of(path, product)):
        needs_render = True

    if needs_render:
        script["needs_render"] = True
    _write_json(path / "script.json", script)
    if not travel:
        _write_json(path / "product.json", product)
    return video_detail(folder)


def _is_heic(head: bytes) -> bool:
    return head[4:8] == b"ftyp" and head[8:12] in HEIC_BRANDS


def _heic_to_jpeg(data: bytes) -> bytes:
    """iPhone photo -> JPEG with macOS `sips` (Pillow cannot read HEIC). Unchanged when sips is missing or fails:
    _sniff_image then says how to export a JPG. EXIF/GPS stay in the result: the caller must clean it."""
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d) / "a.heic", Path(d) / "a.jpg"
        src.write_bytes(data)
        try:
            r = subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", "-s", "formatOptions", "95", "-Z",
                                str(OWN_PHOTO_SIDE), str(src), "--out", str(out)], capture_output=True, timeout=60)
        except (subprocess.TimeoutExpired, OSError):
            return data
        return out.read_bytes() if r.returncode == 0 and out.is_file() else data


def _sniff_image(data: bytes) -> str:
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as im:
            fmt, side = im.format, max(im.size)
            im.verify()
    except Exception:
        fmt = None
    if fmt not in PIL_FORMATS:
        if _is_heic(data):
            raise HTTPException(status_code=400, detail="Máy chưa đọc được ảnh HEIC của iPhone. Trên iPhone vào Cài đặt "
                                "→ Camera → Định dạng → chọn Tương thích nhất, hoặc chia sẻ ảnh dưới dạng JPG rồi tải lại. "
                                "Nếu dùng máy khác, mở ảnh rồi lưu lại dưới dạng JPG.")
        raise HTTPException(status_code=400, detail="Chỉ nhận ảnh PNG, JPG hoặc WEBP")
    if side > MAX_IMAGE_SIDE:   # a small file can still decode to gigabytes of pixels in the render
        raise HTTPException(status_code=400, detail=f"Ảnh quá lớn (cạnh dài tối đa {MAX_IMAGE_SIDE} điểm ảnh)")
    return PIL_FORMATS[fmt]


def _replace_image(folder: Path, stem: str, ext: str, data: bytes) -> str:
    """Write the new file first (temp name + os.replace), then drop the other extensions: an interrupted
    upload never leaves a half-written picture. The "_" prefix keeps a leftover temp file out of Drive."""
    tmp = folder / f"_tmp_{stem}{ext}"
    try:
        with tmp.open("wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, folder / f"{stem}{ext}")
    finally:
        tmp.unlink(missing_ok=True)
    for old in IMAGE_EXTS:
        if old != ext:
            (folder / f"{stem}{old}").unlink(missing_ok=True)
    return f"{stem}{ext}"


OWN_PHOTO_SIDE = 2160   # the video is 1080x1920: a longer side is wasted pixels (and memory) for a phone photo


def _clean_own_photo(data: bytes) -> tuple:
    """DR-0019 / C-0019-6: rotate by EXIF Orientation, shrink to OWN_PHOTO_SIDE, then re-save with an empty info
    dict, so no EXIF, GPS, XMP or camera name stays in the file (the ICC profile is kept so colours do not shift).
    Returns (ext, bytes); format is kept (jpg / png / webp). Blocking: call it from a worker thread."""
    from PIL import Image, ImageOps

    if _is_heic(data):
        data = _heic_to_jpeg(data)
    ext = _sniff_image(data)
    try:
        with Image.open(io.BytesIO(data)) as im:
            src_mode = im.mode
            icc = im.info.get("icc_profile") if src_mode in ("RGB", "RGBA", "L", "LA", "P") else None
            if ext == ".jpg":
                im.draft("RGB", (OWN_PHOTO_SIDE, OWN_PHOTO_SIDE))   # the decoder shrinks by 2/4/8 while reading
            im.load()
            im = ImageOps.exif_transpose(im)
            im.thumbnail((OWN_PHOTO_SIDE, OWN_PHOTO_SIDE), Image.LANCZOS)   # shrinks only, in place
            if im.mode not in ("RGB", "RGBA", "L"):
                im = im.convert("RGBA" if "transparency" in im.info or im.mode in ("LA", "PA") else "RGB")
            if ext == ".jpg" and im.mode != "RGB":
                im = im.convert("RGB")
            im.info = {}   # drop exif / xmp / comments carried by the decoder
            out = io.BytesIO()
            kw = {"icc_profile": icc} if icc else {}
            if ext == ".jpg":
                im.save(out, "JPEG", quality=95, optimize=True, **kw)
            elif ext == ".webp":
                im.save(out, "WEBP", quality=95, **kw)
            else:
                im.save(out, "PNG", **kw)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Không đọc được ảnh này. Thử chụp hoặc lưu lại dưới dạng JPG.")
    return ext, out.getvalue()


@router.post("/videos/{folder}/image", dependencies=[Depends(require_studio)])
async def upload_image(folder: str, target: str, index: int, request: Request, rights: int = 0, private_info: int = -1):
    """Raw image bytes in the body. target=scene: index = scene (segment) index, saved as canh_{index+1}.
    target=product: index = product image slot 0-9, saved as anh_sp_{index+1} and set in product.json."""
    if int(request.headers.get("content-length") or 0) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="Ảnh quá lớn (tối đa 15 MB)")
    data = await request.body()   # no await while the lock is held
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="Ảnh quá lớn (tối đa 15 MB)")
    def work():   # decoding a photo blocks: keep it off the event loop so the service stays responsive
        with _job_lock:
            _no_job_or_409()
            return _upload_image(folder, target, index, data, rights, private_info)
    return await run_in_threadpool(work)


def _upload_image(folder: str, target: str, index: int, data: bytes, rights: int = 0, private_info: int = -1):
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if _is_heic(data):   # scene pictures are saved as sent: convert and drop the iPhone's GPS first
        _, data = _clean_own_photo(data)
    travel = studio_travel.is_travel(path)
    if travel and target not in ("scene", "own_photo"):
        raise HTTPException(status_code=400, detail="Video du lịch chỉ nhận ảnh cho từng cảnh")
    if target == "own_photo" and not travel:
        raise HTTPException(status_code=400, detail="Chỉ video du lịch nhận ảnh bạn tự chụp")
    script = _read_json(path / "script.json")
    staged = bool(script.get("stage"))
    if staged and target == "scene":   # canh_N still follows the old order (C-0014-9)
        raise HTTPException(status_code=409,
                            detail="Hãy dựng video theo bố cục mới trước, rồi tải ảnh nhân vật")
    if staged and target == "product" and (path / BACKUP).is_file():
        # "Bỏ các chỗ vừa sửa" only restores script.json, so a new photo would stay on the old video
        raise HTTPException(status_code=409, detail="Đang sửa bố cục video đã dựng nên chưa thêm ảnh được. "
                            "Hãy dựng video theo bố cục mới trước, rồi tải ảnh.")

    if travel and target == "own_photo":   # DR-0019: any scene but the last, never counted in the AI limit
        segments = script["segments"]
        if not 0 <= index < len(segments):
            raise HTTPException(status_code=400, detail="Số cảnh không hợp lệ")
        if segments[index].get("kind") in studio_travel.END_KINDS:
            raise HTTPException(status_code=400, detail="Cảnh cuối dùng lại hình của cảnh 1 nên không nhận ảnh riêng.")
        if not studio_travel.has_checked_pictures(script):   # travel.py ignores own_photo without subjects
            raise HTTPException(status_code=400, detail="Video cũ chưa có Chủ đề hình, chưa nhận ảnh riêng. "
                                "Tạo lại video từ Sheet.")
        if rights != 1:
            raise HTTPException(status_code=400, detail="Hãy xác nhận ảnh do bạn tự chụp (không lấy trên mạng, "
                                "không lấy của người khác) trước khi tải.")
        if private_info == 1:
            raise HTTPException(status_code=400, detail="Che hoặc cắt phần đó trên điện thoại rồi tải lại.")
        if private_info != 0:
            raise HTTPException(status_code=400, detail="Hãy trả lời câu hỏi về số giấy tờ, tên người, mặt người "
                                "trước khi tải ảnh.")
        ext, clean = _clean_own_photo(data)   # nothing on disk changes when this raises
        name = _replace_image(path, f"tu_chup_{index + 1}", ext, clean)
        for old in IMAGE_EXTS:   # C-0019-4: one uploaded picture per scene
            (path / f"canh_{index + 1}{old}").unlink(missing_ok=True)
        segments[index]["own_photo"] = {"file": name, "sha256": hashlib.sha256(clean).hexdigest(),
                                        "at": datetime.now().isoformat(timespec="seconds"), "private_info": False}
    elif travel:   # DR-0015: early answer only, travel.py re-checks on every build (C-0015-5)
        segments = script["segments"]
        if not 0 <= index < len(segments):
            raise HTTPException(status_code=400, detail="Số cảnh không hợp lệ")
        if segments[index].get("kind") in studio_travel.END_KINDS or segments[index].get("ai_ok") is not True:
            own_ok = segments[index].get("kind") not in studio_travel.END_KINDS
            raise HTTPException(status_code=400, detail="Cảnh này không dùng ảnh AI được (địa danh, giấy tờ thật, "
                                "chủ đề không cho phép, hoặc cảnh cuối). Nếu vừa đổi Chủ đề hình, hãy Dựng lại video "
                                "trước." + (" Cảnh này vẫn nhận ảnh bạn tự chụp." if own_ok else ""))
        others = sum(1 for i, s in enumerate(segments)
                     if i != index and s.get("kind") not in studio_travel.END_KINDS and _scene_image(path, i))
        if others >= studio_travel.MAX_AI_IMAGES:
            raise HTTPException(status_code=400, detail=f"Mỗi video tối đa {studio_travel.MAX_AI_IMAGES} ảnh AI. "
                                "Bấm \"Bỏ ảnh này\" ở một cảnh khác trước.")
        _replace_image(path, f"canh_{index + 1}", _sniff_image(data), data)
        for old in studio_travel.OWN_EXTS:   # C-0019-4, both directions
            (path / f"tu_chup_{index + 1}{old}").unlink(missing_ok=True)
        segments[index].pop("own_photo", None)
    elif target == "scene":
        segments = script["segments"]
        if not 0 <= index < len(segments) or segments[index].get("kind") != "story":
            raise HTTPException(status_code=400, detail="Cảnh này không dùng ảnh nhân vật")
        _replace_image(path, f"canh_{index + 1}", _sniff_image(data), data)
    elif target == "product":
        product = _read_json(path / "product.json")
        images = list(product.get("images") or [])
        if not 0 <= index <= min(len(images), MAX_PRODUCT_IMAGES - 1):
            raise HTTPException(status_code=400, detail="Vị trí ảnh sản phẩm không hợp lệ")
        ext, data = _clean_own_photo(data)   # C-0029-1
        name = _replace_image(path, f"anh_sp_{index + 1}", ext, data)
        if index == len(images):
            images.append(name)
        else:
            images[index] = name
        product["images"] = images
        _write_json(path / "product.json", product)
    else:
        raise HTTPException(status_code=400, detail="target phải là scene, own_photo hoặc product")

    if target == "scene":   # a new picture: the old "has text" tick no longer applies (C-0020-2)
        script["segments"][index].pop("image_has_text", None)
    if not staged:   # in the layout step every change is rendered by --continue anyway
        script["needs_render"] = True
        _write_json(path / "script.json", script)
    return video_detail(folder)


@router.delete("/videos/{folder}/image", dependencies=[Depends(require_studio)])
def delete_image(folder: str, target: str, index: int):
    """DR-0015 / DR-0019, travel only: drop the operator's picture of one scene (target=scene: AI image canh_N,
    target=own_photo: tu_chup_N); the next build searches stock again."""
    with _job_lock:
        _no_job_or_409()
        path = _folder_or_404(folder)
        _editable_or_409(path)
        if not studio_travel.is_travel(path) or target not in ("scene", "own_photo"):
            raise HTTPException(status_code=400, detail="Chỉ bỏ được ảnh cảnh của video du lịch")
        script = _read_json(path / "script.json")
        if not 0 <= index < len(script["segments"]):
            raise HTTPException(status_code=400, detail="Số cảnh không hợp lệ")
        seg = script["segments"][index]
        if target == "own_photo":   # idempotent: a file without the field (or the field without a file) still goes
            if not studio_travel.own_file(path, index) and "own_photo" not in seg:
                raise HTTPException(status_code=404, detail="Cảnh này chưa có ảnh tự chụp")
            for ext in studio_travel.OWN_EXTS:
                (path / f"tu_chup_{index + 1}{ext}").unlink(missing_ok=True)
            seg.pop("own_photo", None)
        else:
            if not _scene_image(path, index):
                raise HTTPException(status_code=404, detail="Cảnh này chưa có ảnh tải lên")
            for ext in IMAGE_EXTS:
                (path / f"canh_{index + 1}{ext}").unlink(missing_ok=True)
        script["needs_render"] = True
        _write_json(path / "script.json", script)
        return video_detail(folder)


def _scene_clip(folder: Path, index: int) -> Optional[str]:
    return next((f"canh_{index + 1}{ext}" for ext in SCENE_CLIP_EXTS
                 if (folder / f"canh_{index + 1}{ext}").is_file()), None)


def _clip_scene_or_error(folder: str, index: int) -> tuple:
    """C-0020-1: the checks shared by upload and delete. Returns (folder path, script)."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if studio_travel.is_travel(path):
        raise HTTPException(status_code=400, detail="Video du lịch không dùng clip tự tải ở đây")
    script = _read_json(path / "script.json")
    if script.get("stage"):   # canh_N still follows the old order (C-0014-9)
        raise HTTPException(status_code=409, detail="Hãy dựng video theo bố cục mới trước, rồi tải clip")
    if not 0 <= index < len(script.get("segments") or []):
        raise HTTPException(status_code=400, detail="Số cảnh không hợp lệ")
    return path, script


def _num(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def _clip_note(index: int, secs: float, seg: dict, last: bool = False) -> str:
    """What video_motion will do with the clip, in one sentence for the operator (DR-0020 § 2.1)."""
    scene = _scene_seconds(seg, last)
    head = f"Đã lưu clip cảnh {index + 1} ({_num(secs)} giây). "
    if scene is None:
        body = ""
    elif secs >= scene:
        body = f"Cảnh dài {_num(scene)} giây nên video dùng {_num(scene)} giây đầu của clip. "
    elif secs * video_motion.MAX_SLOWDOWN >= scene:
        body = f"Clip ngắn hơn cảnh ({_num(scene)} giây) nên video chiếu clip chậm lại một chút cho vừa. "
    else:
        body = (f"Clip ngắn hơn cảnh ({_num(scene)} giây) nên video chiếu clip chậm lại rồi nối thêm "
                f"{_num(scene - secs * video_motion.MAX_SLOWDOWN)} giây hình tĩnh. ")
    return head + body + "Bấm 'Dựng lại video' để áp dụng."


@router.post("/videos/{folder}/clip", dependencies=[Depends(require_studio)])
async def upload_clip(folder: str, index: int, request: Request):
    """DR-0020: raw MP4/MOV bytes in the body, saved as canh_{index+1}.mp4|.mov; the scene picture stays
    as the fallback. The clip is read once here (one frame) so a broken file is refused right away."""
    _no_job_or_409()
    src = await _save_upload(request)
    try:
        return await run_in_threadpool(_upload_clip, folder, index, src)   # reading/converting may take a while
    finally:
        src.unlink(missing_ok=True)


async def _save_upload(request: Request) -> Path:
    """Stream the body to a temp file, so a long iPhone clip never sits in memory. The caller deletes the file."""
    root = _staging_root()
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / f"_tmp_{os.urandom(4).hex()}"
    size, head = 0, b""
    try:
        with tmp.open("wb") as f:
            async for chunk in request.stream():   # no await while the lock is held
                size += len(chunk)
                if len(head) < 12:
                    head = (head + chunk)[:12]
                if size > (MAX_CLIP_UPLOAD if _is_clip(head) else MAX_UPLOAD):
                    raise HTTPException(status_code=413, detail=CLIP_TOO_BIG if _is_clip(head) else IMAGE_TOO_BIG)
                f.write(chunk)
    except BaseException:   # also a phone that disconnects half-way
        tmp.unlink(missing_ok=True)
        raise
    return tmp


def _head(path: Path) -> bytes:
    with path.open("rb") as f:
        return f.read(12)


def _is_clip(head: bytes) -> bool:
    return len(head) >= 12 and head[4:8] in CLIP_MAGIC and not _is_heic(head)


def _is_hdr(ffmpeg: str, path: Path) -> bool:
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True, text=True,
                           errors="replace", timeout=30)
    except (subprocess.TimeoutExpired, OSError):
        return False
    return bool(re.search(r"Video:.*(smpte2084|arib-std-b67)", r.stderr))


def _clean_clip(src: Path, folder: Path) -> tuple:
    """(new temp file in `folder`, seconds, note). GPS/device metadata and chapters are dropped (issue #146,
    C-0029-1). HDR or heavy clips become H.264 SDR of at most CLIP_KEEP_S seconds (issue #160); the others are
    stream-copied, rotation matrix kept. Blocking: call it from a worker thread, outside the job lock."""
    import imageio_ffmpeg

    ffmpeg, head, note = imageio_ffmpeg.get_ffmpeg_exe(), _head(src), ""
    try:
        secs, mark = video_motion.probe_clip(ffmpeg, src)
    except video_motion.ClipError as e:
        raise HTTPException(status_code=400, detail=CLIP_TOO_SHORT if str(e).startswith("clip is only ")
                            else CLIP_BROKEN) from None
    hdr = _is_hdr(ffmpeg, src)
    if hdr or src.stat().st_size > MAX_UPLOAD:
        ext, chain = ".mp4", []
        if not mark:   # `mark`: a 720x1280 Gemini clip keeps its size, the renderer finds the logo by it
            chain.append("scale=1080:1920:force_original_aspect_ratio=increase:force_divisible_by=2")
        if hdr:
            chain.append("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,"
                         "zscale=t=bt709:m=bt709:r=tv")
        args = ["-t", str(CLIP_KEEP_S), "-i", str(src), "-vf", ",".join(chain + ["format=yuv420p"]), "-fpsmax", "30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-movflags", "+faststart"]
        if secs > CLIP_KEEP_S:
            note = f"Clip dài {_num(secs)} giây, máy chỉ giữ {CLIP_KEEP_S} giây đầu."
            secs = float(CLIP_KEEP_S)
    else:
        ext = ".mov" if head[4:8] in (b"moov", b"wide") or head[8:12] == b"qt  " else ".mp4"
        args = ["-i", str(src), "-c", "copy"]
    out = folder / f"_clip_tmp_{os.urandom(4).hex()}{ext}"   # "_" prefix: never uploaded to Drive
    try:
        r = subprocess.run([ffmpeg, "-y", "-v", "error", *args, "-map", "0:v:0", "-map_metadata", "-1",
                            "-map_chapters", "-1", "-f", ext[1:], str(out)], capture_output=True, timeout=300)
        ok = r.returncode == 0 and out.is_file()
    except (subprocess.TimeoutExpired, OSError):
        ok = False
    if not ok:
        out.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=CLIP_BROKEN)
    return out, secs, note


def _upload_clip(folder: str, index: int, src: Path) -> dict:
    _no_job_or_409()
    if not _is_clip(_head(src)):
        raise HTTPException(status_code=400, detail=CLIP_BAD)
    path, _ = _clip_scene_or_error(folder, index)
    tmp, secs, note = _clean_clip(src, path)
    ext = tmp.suffix
    try:
        with _job_lock:
            _no_job_or_409()
            path, script = _clip_scene_or_error(folder, index)   # may have changed while reading the clip
            for old in SCENE_CLIP_EXTS:
                (path / f"canh_{index + 1}{old}").unlink(missing_ok=True)
            os.replace(tmp, path / f"canh_{index + 1}{ext}")
            seg = script["segments"][index]
            seg.pop("image_has_text", None)   # C-0020-2
            seg.pop("clip_warning", None)
            script["needs_render"] = True
            _write_json(path / "script.json", script)
            return {**video_detail(folder),
                    "clip_note": (note + " " if note else "")
                    + _clip_note(index, secs, seg, last=index == len(script["segments"]) - 1)}
    finally:
        tmp.unlink(missing_ok=True)


@router.delete("/videos/{folder}/clip", dependencies=[Depends(require_studio)])
def delete_clip(folder: str, index: int):
    """DR-0020: remove the scene clip only; canh_{index+1} pictures are never touched (C-0020-3)."""
    with _job_lock:
        _no_job_or_409()
        path, script = _clip_scene_or_error(folder, index)
        if not _scene_clip(path, index):
            raise HTTPException(status_code=404, detail="Cảnh này chưa có clip")
        for ext in SCENE_CLIP_EXTS:
            (path / f"canh_{index + 1}{ext}").unlink(missing_ok=True)
        seg = script["segments"][index]
        seg.pop("image_has_text", None)
        seg.pop("clip_warning", None)
        script["needs_render"] = True
        _write_json(path / "script.json", script)
        return video_detail(folder)


class VisualCheck(BaseModel):
    index: int
    action: str = Field(max_length=10)   # "ok" | "reject"
    file: str = Field(max_length=80)     # what the page is showing (from image_url): name and ?v= stamp
    seen: int


@router.post("/videos/{folder}/visual", dependencies=[Depends(require_studio)])
def check_visual(folder: str, req: VisualCheck):
    """DR-0015 § 4.9, travel only. "ok": record that a person accepted the scene's current picture (the hash is
    computed here, never taken from the browser). "reject": remember the stock as wrong and re-render, which picks
    the next candidate in demo.py (C-0001-2: nothing is downloaded and media[] is not written here)."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if not studio_travel.is_travel(path) or req.action not in ("ok", "reject"):
        raise HTTPException(status_code=400, detail="Chỉ xem hình được cho video du lịch")

    def scene() -> tuple:   # called under the job lock
        _not_staged_or_409(path)
        script = _read_json(path / "script.json")
        segments = script.get("segments") or []
        if not studio_travel.has_checked_pictures(script):
            raise HTTPException(status_code=400, detail="Video tạo bằng bản cũ, không xác nhận hình được")
        if not 0 <= req.index < len(segments) or segments[req.index].get("kind") in studio_travel.END_KINDS:
            raise HTTPException(status_code=400, detail="Cảnh này không có nút xem hình")
        seg = segments[req.index]
        media = studio_travel.scene_media(script, seg)
        name = str((media or {}).get("file") or "")
        if (script.get("needs_render") or not (path / "video.mp4").is_file() or not media
                or not studio_travel.SCENE_MEDIA.match(name) or not (path / name).is_file()):
            raise HTTPException(status_code=409, detail="Hãy bấm Dựng lại video trước, rồi xem hình")
        if req.file != name or req.seen != int((path / name).stat().st_mtime):   # e.g. an older second tab
            raise HTTPException(status_code=409, detail="Hình đã đổi, tải lại trang")
        return script, seg, media, name

    if req.action == "ok":
        with _job_lock:
            _no_job_or_409()
            script, seg, _media, name = scene()
            seg["visual_ok"] = {"file": name, "sha256": studio_travel.file_sha256(path / name),
                                "at": datetime.now().isoformat(timespec="seconds")}
            _write_json(path / "script.json", script)
            return video_detail(folder)

    def reject() -> None:
        script, seg, media, _name = scene()
        if media.get("provider") in studio_travel.UPLOAD_PROVIDERS:   # DR-0019: an uploaded picture is removed, never "rejected"
            raise HTTPException(status_code=400, detail="Ảnh bạn tải lên thì bấm Bỏ ảnh này")
        if media.get("provider") == "card":   # DR-0017: the scene goes back to "no picture"
            j = studio_travel.owner_of(script["segments"], req.index)
            (seg if j is None else script["segments"][j])["no_card"] = True
            script["needs_render"] = True
            _write_json(path / "script.json", script)
            return
        entry = [str(media.get("provider")), str(media.get("id"))]
        rejected = script.get("rejected_media") if isinstance(script.get("rejected_media"), list) else []
        if (entry[0] not in studio_travel.PROVIDER_HOSTS or not studio_travel.REJECT_ID.match(entry[1])
                or len(rejected) >= studio_travel.MAX_REJECTED):
            raise HTTPException(status_code=400, detail="Không đổi được hình này")
        script["rejected_media"] = rejected + [entry]   # only ever grows (C-0015-14)
        script["needs_render"] = True
        _write_json(path / "script.json", script)

    return _start_job("render", path, ["--render-only"], reject)


class ClaimKeep(BaseModel):
    index: int                          # scene index, -1 = the post caption
    seen: str = Field(max_length=64)    # hash of the warning on the operator's screen


@router.post("/videos/{folder}/claim", dependencies=[Depends(require_studio)])
def keep_claim(folder: str, req: ClaimKeep):
    """DR-0017 addendum, travel only: a person read the warning next to the quote and keeps the words as they are."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if not studio_travel.is_travel(path):
        raise HTTPException(status_code=400, detail="Chỉ video du lịch có soát lời")
    with _job_lock:
        _no_job_or_409()
        _not_staged_or_409(path)
        script = _read_json(path / "script.json")
        segments = script.get("segments") or []
        if req.index == -1:
            record = script.get("caption_check")
        else:
            record = segments[req.index].get("claim_check") if 0 <= req.index < len(segments) else None
        if not isinstance(record, dict) or record.get("status") not in ("flag", "unchecked") or record.get("hash") != req.seen:
            raise HTTPException(status_code=409, detail="Cảnh báo đã đổi, tải lại trang")
        record["status"] = "kept"
        record["at"] = datetime.now().isoformat(timespec="seconds")
        _write_json(path / "script.json", script)
        return video_detail(folder)


# ---------------------------------------------------------------------------
# AI presenter (DR-0025, capability presenter-overlay). Studio only reads the character JSON, edits
# script.json -> presenter and runs `demo.py --presenter-lipsync` in a subprocess (C-0001-2). The paid call
# happens only in that subprocess, after the operator confirmed the price (C-0025-7).
# ---------------------------------------------------------------------------

PRESENTER_KINDS = ("product", "topic", "travel")
PRESENTER_ENV = ("PRESENTER_DIR", "PRESENTER_CONTENT_DIR", "VIDEO_ROOT", "PRESENTER_LIPSYNC_MODEL", "PRESENTER_LIPSYNC_RES")
PRESENTER_PREVIEW_PX = 160
ESTIMATE_TIMEOUT_S = 30   # DR-0025 Q-12: same as the --review guard idea, its own process and lock
ESTIMATE_MSG = {
    "off": "Chưa dùng được người dẫn nói, video dùng ô góc.",
    "nothing": "Không còn đoạn nào cần tạo thêm, video đã có đủ người dẫn nói.",
    "ledger": "Sổ chi của người dẫn bị lỗi nên chưa tạo được. Hãy báo Dev.",
}
_estimate_lock = threading.Lock()
_presenter_cache: dict = {}   # (path, mtime_ns, size, sha) -> bool / preview bytes


def _pres_env() -> dict:
    """os.environ first, then the repo .env (Studio does not load .env into its own environment)."""
    return {k: script_review._env(k) for k in PRESENTER_ENV}


def _lipsync_available() -> bool:
    mode = script_review._env("PRESENTER_LIPSYNC", "none").lower()
    return mode == "fake" or (mode == "hedra" and bool(script_review._env("HEDRA_API_KEY")))


def _presenter_file(pres: dict, index: int) -> Optional[Path]:
    """The hash-checked original image of a character, or None. Never leaves PRESENTER_DIR/<id>/."""
    try:
        base = (presenter.presenter_dir(_pres_env()) / pres["id"]).resolve()
        img = pres["images"][index]
        path = (base / img["file"]).resolve()
        if path.parent != base or not path.is_file():
            return None
        st = path.stat()
        key = (str(path), st.st_mtime_ns, st.st_size, img["sha256"])
        if key not in _presenter_cache:
            _presenter_cache[key] = presenter.sha256_file(path) == img["sha256"]
        return path if _presenter_cache[key] else None
    except (OSError, IndexError, KeyError, TypeError):
        return None


def _presenter_choice(pres: dict) -> dict:
    return {"id": pres["id"], "name": pres.get("name") or pres["id"], "role": pres.get("role") or "",
            "gender": pres["gender"], "age_group": pres.get("age_group") or "", "applies_to": pres["applies_to"],
            "default_image": pres.get("default_image", 0),
            "images": [{"index": i, "ok": bool(_presenter_file(pres, i)),
                        "preview_url": f"/api/studio/presenters/{pres['id']}/image/{i}"}
                       for i in range(len(pres["images"]))]}


@router.get("/presenters")
def list_presenters(kind: str = ""):
    """Characters from content/presenters/*.json (read only), filtered by video kind. Images are cropped previews."""
    if kind and kind not in PRESENTER_KINDS:
        raise HTTPException(status_code=400, detail="Loại video không đúng")
    return {"lipsync_available": _lipsync_available(),
            "presenters": [_presenter_choice(p) for p in presenter.list_presenters(kind, _pres_env())]}


@router.get("/presenters/{pid}/image/{index}")
def presenter_image(pid: str, index: int):
    """Small square preview of the head-and-shoulders crop. The id is validated by presenter.load_presenter
    (a file name, no path), the image file by its JSON name rule + sha256 + must sit directly in PRESENTER_DIR/<id>/."""
    pres, _bad = presenter.load_presenter(pid, _pres_env())
    if not pres or not 0 <= index < len(pres["images"]):
        raise HTTPException(status_code=404, detail="Không có ảnh này")
    path = _presenter_file(pres, index)
    if path is None:
        raise HTTPException(status_code=404, detail="Không có ảnh này")
    key = ("preview", str(path), path.stat().st_mtime_ns, tuple(pres["images"][index]["crop"]))
    data = _presenter_cache.get(key)
    if data is None:
        try:
            from PIL import Image
            with Image.open(path) as im:
                w, h = im.size
                x0, y0, x1, y1 = (int(v) for v in pres["images"][index]["crop"])
                if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
                    raise ValueError("crop")
                face = im.convert("RGB").crop((x0, y0, x1, y1)).resize((PRESENTER_PREVIEW_PX,) * 2)
            buf = io.BytesIO()
            face.save(buf, format="JPEG", quality=82)
            data = _presenter_cache[key] = buf.getvalue()
        except (ImportError, OSError, ValueError):
            raise HTTPException(status_code=404, detail="Không có ảnh này")
    return Response(content=data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=300"})


def _apply_presenter(script: dict, edit: "PresenterEdit", kind: str) -> bool:
    """Validate and store script.json -> presenter. True when the stored setting changed (needs a rebuild)."""
    old = script.get("presenter") if isinstance(script.get("presenter"), dict) else None
    if not edit.on:
        if old is None or not old.get("on"):
            return False
        script["presenter"] = {**old, "on": False}
        return True
    if kind not in PRESENTER_KINDS:
        raise HTTPException(status_code=400, detail="Loại video này chưa có người dẫn")
    pres, _bad = presenter.load_presenter(edit.id, _pres_env())
    if not pres:
        raise HTTPException(status_code=400, detail="Không có nhân vật này")
    if kind not in pres["applies_to"]:
        raise HTTPException(status_code=400, detail="Nhân vật này không dùng cho loại video này")
    if not 0 <= edit.image < len(pres["images"]):
        raise HTTPException(status_code=400, detail="Ảnh nhân vật không đúng")
    if edit.layout not in presenter.LAYOUTS:
        raise HTTPException(status_code=400, detail="Kiểu người dẫn không đúng")
    if edit.position != "auto" and edit.position not in presenter.POSITIONS:
        raise HTTPException(status_code=400, detail="Vị trí ô góc không đúng")
    new = {"id": pres["id"], "image": edit.image, "layout": edit.layout, "position": edit.position, "on": True}
    if old == new:
        return False
    script["presenter"] = new
    script.pop("presenter_estimate", None)   # the old price belongs to the old setting
    return True


def _edge_voices(path: Path, kind: str):
    """travel: {gender: edge voice name} from the folder's profile snapshot (script.json stores the voice NAME)."""
    if kind != "travel":
        return None
    voices = ((((_read_json(path / "topic.json").get("profile_snapshot") or {}).get("audience") or {})
               .get("voices") or {}).get("edge") or {})
    return {g: v.get("voice") for g, v in voices.items() if isinstance(v, dict)}


def _presenter_detail(script: dict, kind: str, edge_voices=None) -> dict:
    """Everything the "Người dẫn AI" card needs, read-only. Absent presenter = {"setting": None, "on": False}."""
    setting = script.get("presenter") if isinstance(script.get("presenter"), dict) else None
    on = bool(setting and setting.get("on"))
    out = {"supported": kind in PRESENTER_KINDS, "setting": setting, "on": on, "lipsync_available": _lipsync_available(),
           "voice_mismatch": False, "voice_unknown": False, "missing": 0, "total": 0, "fallback_goc": False,
           "estimate": None,
           "claims": [], "name": ""}
    if not on:
        return out
    pres, _bad = presenter.load_presenter(setting.get("id"), _pres_env())
    out["name"] = (pres or {}).get("name") or str(setting.get("id") or "")
    if pres:
        mine = presenter.voice_gender(kind, script, edge_voices)
        out["voice_mismatch"] = bool(mine and mine != pres["gender"])
        out["voice_unknown"] = mine is None   # the renderer then skips the presenter too ([PRESENTER_SKIPPED] voice_unknown)
    claims = script.get("presenter_claims")
    out["claims"] = [{"scene": int(c.get("scene", 0)) + 1, "sentence": str(c.get("sentence") or "")[:160]}
                     for c in claims if isinstance(c, dict) and isinstance(c.get("scene"), int)] if isinstance(claims, list) else []
    cur_keys = None
    if (setting.get("layout") == "xen_ke" and not out["voice_mismatch"] and not out["voice_unknown"]
            and not script.get("needs_render")):
        pieces = [p for p in script.get("presenter_pieces") or [] if isinstance(p, dict)]
        env = _pres_env()
        missing = [p for p in pieces if not p.get("key") or not presenter.cache_path(str(p["key"]), env).is_file()]
        out["total"], out["missing"] = len(pieces), len(missing)
        hook = next((p for p in pieces if p.get("scene") == 0), None)
        # DR-0025 Q-13: no hook clip (or nothing planned yet) = the whole video falls back to the corner circle
        out["fallback_goc"] = hook is None or hook in missing
        cur_keys = sorted(str(p["key"]) for p in missing if p.get("key"))
    est = script.get("presenter_estimate")   # Q-12: the record demo.py printed {keys, usd, at}; current while the missing keys match
    if cur_keys is not None and isinstance(est, dict) and est.get("keys") == cur_keys:
        out["estimate"] = {k: est.get(k) for k in ("usd", "remaining_usd", "need", "at")}
    return out


def _presenter_ready_or_409(path: Path, script: dict) -> None:
    """Shared by the estimate and the paid job."""
    setting = script.get("presenter")
    if not (isinstance(setting, dict) and setting.get("on") and setting.get("layout") == "xen_ke"):
        raise HTTPException(status_code=409, detail="Hãy chọn nhân vật và kiểu Xen kẽ (người dẫn nói) trước, rồi bấm Lưu thay đổi.")
    if script.get("needs_render"):
        raise HTTPException(status_code=409, detail="Bạn đã sửa video, hãy bấm Dựng lại video trước khi tạo người dẫn nói.")
    if not _lipsync_available():
        raise HTTPException(status_code=409, detail=ESTIMATE_MSG["off"])


def _run_estimate(path: Path) -> dict:
    """`demo.py --presenter-lipsync DIR --estimate` ($0): stdout carries one JSON object (assumed fields: status,
    estimate_usd, remaining_usd, need, resume, seconds). Killed after ESTIMATE_TIMEOUT_S."""
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.Popen([sys.executable, str(DEMO), "--presenter-lipsync", str(path), "--estimate"],
                            cwd=str(REPO_ROOT), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
                            text=True, encoding="utf-8", errors="replace", start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=ESTIMATE_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
        proc.communicate()
        raise HTTPException(status_code=504, detail="Ước giá quá lâu (hơn 30 giây). Kiểm tra mạng rồi bấm lại.")
    if proc.returncode == 13:
        raise HTTPException(status_code=409, detail="Có câu vừa sửa chưa đọc lại, bấm Dựng lại video trước.")
    if proc.returncode == 9:
        raise HTTPException(status_code=409, detail=STAGED_MSG)
    data = None
    for line in reversed((out or "").splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                data = json.loads(line)
            except ValueError:
                data = None
            break
    if proc.returncode != 0 or not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="Chưa ước được giá. Thử lại sau ít phút; lặp lại thì báo Dev.")
    return data


def _money(x) -> Optional[float]:
    try:
        return round(float(x), 2) if x is not None and float(x) == float(x) else None
    except (TypeError, ValueError):
        return None


@router.post("/videos/{folder}/presenter/estimate", dependencies=[Depends(require_studio)])
def presenter_estimate(folder: str):
    """Price of the missing lip-sync pieces, asked again every time the button is pressed. Runs beside the job
    slot (own lock, like --review): it never blocks and is never blocked by a render."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    script = _read_json(path / "script.json")
    _not_staged_or_409(path)
    _presenter_ready_or_409(path, script)
    live = _live_job()
    if live and live.get("folder") in ("", folder, None):   # a render / job of this folder may be writing audio + script.json
        raise HTTPException(status_code=409, detail="Video này đang được xử lý, đợi xong rồi bấm lại.")
    if not _estimate_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Đang ước giá, đợi vài giây rồi bấm lại.")
    try:
        data = _run_estimate(path)
    finally:
        _estimate_lock.release()
    status = str(data.get("status") or "")
    if status == "needs_render":   # Gemini audio still to be cleaned: the price depends on a render that rewrites it
        raise HTTPException(status_code=409, detail="Hãy bấm Dựng lại video trước, rồi mới ước giá được.")
    est, left = _money(data.get("estimate_usd")), _money(data.get("remaining_usd"))
    res = {"state": status if status in ESTIMATE_MSG else "ready", "usd": est, "remaining_usd": left,
           "need": int(data.get("need") or 0), "resume": int(data.get("resume") or 0),
           "seconds": _money(data.get("seconds")), "message": ESTIMATE_MSG.get(status, "")}
    if status == "budget":
        res["state"] = "budget"
        res["message"] = "Tháng này không đủ ngân sách để tạo thêm" + (
            f" (cần ≈ ${est:.2f}, còn ${left:.2f})." if est is not None and left is not None else ".")
    elif status not in ESTIMATE_MSG and status != "estimate":
        res["state"] = "off"
        res["message"] = ESTIMATE_MSG["off"]
    record = data.get("record")
    if res["state"] == "ready" and isinstance(record, dict) and isinstance(record.get("keys"), list):
        with _job_lock:   # do not rewrite script.json while a job may be writing it
            if not _live_job():
                fresh = _read_json(path / "script.json")
                if fresh.get("presenter") == script.get("presenter") and not fresh.get("needs_render"):
                    fresh["presenter_estimate"] = {"keys": sorted(str(k) for k in record["keys"]), "usd": est,
                                                   "remaining_usd": left, "need": res["need"],
                                                   "at": datetime.now().isoformat(timespec="seconds")}
                    _write_json(path / "script.json", fresh)
    return res


class PresenterLipsyncRequest(BaseModel):
    confirm: bool = False   # the operator saw "Sẽ trừ ≈ $x" and pressed [Tạo]
    usd: Optional[float] = Field(None, ge=0, le=1000)   # that $x: demo.py sends no job when the price grew > 20 % past it


@router.post("/videos/{folder}/presenter/lipsync", dependencies=[Depends(require_studio)])
def presenter_lipsync(folder: str, req: PresenterLipsyncRequest = PresenterLipsyncRequest()):
    """The only Studio route that can spend money: `demo.py --presenter-lipsync DIR` (one job at a time, <= 20 min;
    demo.py itself waits at most PRESENTER_LIPSYNC_TIMEOUT_S = 600 s)."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if not req.confirm or req.usd is None:
        raise HTTPException(status_code=400, detail="Cần bấm xác nhận số tiền đã hiện trước khi tạo người dẫn nói")

    def before() -> None:
        _not_staged_or_409(path)
        _presenter_ready_or_409(path, _read_json(path / "script.json"))
    return _start_job("presenter_lipsync", path, ["--max-usd", f"{req.usd:.4f}", "--presenter-lipsync"], before)


class RenderRequest(BaseModel):
    # Re-voice every line: "edge" = the free voice, "gemini" = Gemini (demo.py checks the quota first)
    revoice_all: Optional[str] = None


@router.post("/videos/{folder}/render", dependencies=[Depends(require_studio)])
def render(folder: str, req: RenderRequest = RenderRequest()):
    path = _folder_or_404(folder)
    _editable_or_409(path)
    args = ["--render-only"]
    if req.revoice_all:
        if req.revoice_all not in ("edge", "gemini"):
            raise HTTPException(status_code=400,
                                detail="Chỉ đọc lại toàn bộ được bằng giọng miễn phí hoặc giọng Gemini")
        args = ["--revoice-all", req.revoice_all, "--render-only"]
    return _start_job("render", path, args, lambda: _not_staged_or_409(path))


@router.post("/videos/{folder}/capcut", dependencies=[Depends(require_studio)])
def export_capcut(folder: str):
    """DR-0013: build a CapCut draft from the folder's existing files (no AI calls, C-0013-1)."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if not (path / "product.json").is_file() or _read_json(path / "product.json").get("kind") == "topic":   # C-0014-7
        raise HTTPException(status_code=409, detail="Chỉ xuất được video sản phẩm sang CapCut")
    if _read_json(path / "script.json").get("needs_render"):
        raise HTTPException(status_code=409, detail="Bạn đã sửa video, hãy bấm Dựng lại video trước khi xuất CapCut")
    return _start_job("capcut", path, ["--capcut"], lambda: _not_staged_or_409(path))


class ApproveRequest(BaseModel):
    ai_label_ack: bool = False   # C-0025-11: "Đã bật nhãn Nội dung do AI tạo khi đăng"


@router.post("/videos/{folder}/approve", dependencies=[Depends(require_studio)])
def approve(folder: str, req: ApproveRequest = ApproveRequest()):
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if _read_json(path / "script.json").get("needs_render"):
        raise HTTPException(status_code=409, detail="Bạn đã sửa video, hãy bấm Dựng lại video trước khi duyệt")
    script_now = _read_json(path / "script.json")
    if isinstance(script_now.get("presenter"), dict) and script_now["presenter"].get("on"):
        if script_now.get("presenter_claims"):   # written by demo.py at build time (DR-0025 Q-17)
            raise HTTPException(status_code=409, detail="Người dẫn đang nói như đã trải nghiệm hoặc khuyên mua. "
                                "Sửa lời các cảnh được đánh dấu rồi bấm Dựng lại video.")
        if not req.ai_label_ack:
            raise HTTPException(status_code=409, detail="Hãy tick \"Đã bật nhãn Nội dung do AI tạo khi đăng\" trước khi duyệt video có người dẫn AI.")
    if _label(path) == "needs_images":
        what = "hình" if studio_travel.is_travel(path) else "ảnh nhân vật"
        raise HTTPException(status_code=409, detail=f"Còn cảnh chưa có {what}, chưa duyệt được")
    if studio_travel.is_travel(path):
        script = _read_json(path / "script.json")
        if not studio_travel.has_checked_pictures(script):
            raise HTTPException(status_code=409, detail="Video này tạo bằng bản cũ, hình chưa được kiểm. "
                                "Tạo lại video từ Sheet.")
        unseen = studio_travel.unconfirmed(path, script)
        if unseen:
            raise HTTPException(status_code=409, detail=f"Còn cảnh {', '.join(map(str, unseen))} chưa xác nhận hình. "
                                "Xem từng hình rồi bấm Dùng hình này hoặc Hình sai, đổi hình khác.")
        if studio_travel.claim_flags(script):
            raise HTTPException(status_code=409, detail="Còn cảnh báo soát lời chưa xử lý"
                                + (" (video mở đầu bằng câu trả lời: máy chưa soát được cũng phải có người đọc đối chiếu câu trích). "
                                   if script.get("hook_style") == "answer_first" else ". ")
                                + "Sửa lời hoặc bấm Đúng rồi, giữ nguyên.")
    return _start_job("approve", path, ["--approve"], lambda: _not_staged_or_409(path))


class BufferRequest(BaseModel):
    force: bool = False   # send again after a try whose result is unknown (C-0037-3)


@router.post("/videos/{folder}/buffer", dependencies=[Depends(require_studio)])
def send_to_buffer(folder: str, req: BufferRequest = BufferRequest()):
    """DR-0037: queue an approved non-selling video on Buffer. View-only folders (exercise, poetry) are allowed."""
    path = _folder_or_404(folder)
    view = buffer_publish.public_view(path)
    if not view["eligible"]:
        raise HTTPException(status_code=409, detail="Video bán hàng phải đăng tay để gắn giỏ hàng.")
    if not view["configured"]:
        raise HTTPException(status_code=409, detail="Chưa nối Buffer. Đặt BUFFER_API_KEY trong file .env (xem hướng dẫn vận hành, mục 3c).")
    if not (path / "post.txt").is_file():
        raise HTTPException(status_code=409, detail="Hãy duyệt video trước khi gửi sang Buffer.")
    if view["state"] == "queued":
        raise HTTPException(status_code=409, detail="Video này đã có trong lịch đăng của Buffer.")
    if view["state"] == "submitting" and not req.force:
        raise HTTPException(status_code=409, detail="Lần gửi trước không rõ kết quả. Mở Buffer kiểm tra trước khi gửi lại.")
    return _start_job("buffer", path, (["--buffer-force"] if req.force else []) + ["--buffer"],
                      lambda: _not_staged_or_409(path))


@router.delete("/videos/{folder}", dependencies=[Depends(require_studio)])
def delete_video(folder: str):
    """Move a video folder to VIDEO_ROOT/_trash (recoverable; never deletes files or touches Drive/TikTok/Sheet)."""
    with _job_lock:
        _no_job_or_409()
        path = _folder_or_failed_or_404(folder)
        trash_dir = video_paths.video_root() / "_trash"
        try:
            trash_dir.mkdir(parents=True, exist_ok=True)
            dst = trash_dir / path.name
            if dst.exists() or dst.is_symlink():
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                dst = trash_dir / f"{path.name}_{stamp}"
                n = 1
                while dst.exists() or dst.is_symlink():
                    dst = trash_dir / f"{path.name}_{stamp}_{n}"
                    n += 1
            shutil.move(str(path), str(dst))
        except OSError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Không chuyển được video vào thư mục _trash ({e}). Thư mục video vẫn giữ nguyên.",
            )
        return {"ok": True, "trash": str(dst)}



# ---------------------------------------------------------------------------
# Layout step (DR-0014): edit the scene list before any voice or render
# ---------------------------------------------------------------------------

class SceneIn(BaseModel):
    # Loose caps stop oversized bodies; the exact limits (layout_rules) answer in Vietnamese (400)
    sid: Optional[str] = Field(None, max_length=12)
    kind: str = Field("", max_length=20)
    brief: str = Field("", max_length=600)
    line: str = Field("", max_length=1000)
    text: str = Field("", max_length=300)
    image_slot: Optional[int] = Field(None, ge=0, le=MAX_PRODUCT_IMAGES - 1)
    own_media: Optional[int] = Field(None, ge=1, le=MAX_PRODUCT_IMAGES)   # DR-0029: only read when the field is sent


class LayoutEdit(BaseModel):
    scenes: List[SceneIn] = Field(max_length=40)
    hook: Optional[str] = Field(None, max_length=300)
    caption: Optional[str] = Field(None, max_length=2200)
    hashtags: Optional[str] = Field(None, max_length=500)


def _layout_context(folder: str, need_stage: bool = True, allow_interrupted: bool = False):
    """(path, script, product) of a product/topic folder; 409 when it cannot be in / is not in the layout step."""
    path = _folder_or_404(folder)
    _editable_or_409(path)
    if (path / "_rename_plan.json").is_file() and not allow_interrupted:   # only --continue may finish it (C-0014-11)
        raise HTTPException(status_code=409, detail="Lần dựng trước bị ngắt giữa chừng. Chưa sửa bố cục được, "
                                                     "hãy bấm Dựng video theo bố cục này để làm tiếp.")
    if studio_travel.is_travel(path):
        raise HTTPException(status_code=409, detail="Video du lịch chưa sửa bố cục được trên Studio")
    script = _read_json(path / "script.json")
    if need_stage and script.get("stage") != "script_review":
        raise HTTPException(status_code=409, detail="Video này không ở bước soạn bố cục")
    return path, script, _read_json(path / "product.json")


def _write_layout(path: Path, edit: LayoutEdit, script: dict, product: dict) -> None:
    old = {s["sid"]: s for s in script["segments"] if layout_rules.valid_sid(s.get("sid"))}
    nxt = max(int(script.get("next_sid") or 0), 1 + max([int(k[1:]) for k in old] or [0]))
    seen, segments = set(), []
    own_ns = set(layout_rules.valid_own_media(product.get("own_media"), path))   # n present, file there, sha256 matches
    for i, new in enumerate(edit.scenes):
        sid = new.sid
        if sid:   # C-0014-12: only a sid that already exists here, once
            if not layout_rules.valid_sid(sid) or sid not in old or sid in seen:
                raise HTTPException(status_code=400, detail=f"Cảnh {i + 1} có mã không hợp lệ, hãy tải lại trang")
            seg = dict(old[sid])
        else:
            if nxt > 9999:
                raise HTTPException(status_code=400, detail="Không thêm được cảnh mới")
            sid, nxt = f"s{nxt}", nxt + 1
            seg = {"sid": sid, "kind": new.kind, "speaker": "narrator"}
        seen.add(sid)
        if seg.get("audio_path"):   # a scene that has a voice keeps the line it was voiced with
            seg.setdefault("audio_line", seg.get("line", ""))
        seg["line"], seg["text"], seg["brief"] = norm_line(new.line), new.text.strip(), new.brief.strip()
        if new.image_slot is None:
            seg.pop("image_slot", None)
        else:
            seg["image_slot"] = new.image_slot
        if "own_media" in new.model_fields_set:   # D-19: an older page that does not send it keeps the old pick
            if new.own_media is None:
                seg.pop("own_media", None)
            else:
                if new.own_media not in own_ns:
                    raise HTTPException(status_code=400, detail=f"Cảnh {i + 1}: hình tự quay {new.own_media} không có "
                                        "trong video này. Hãy chọn lại hình.")
                if seg.get("kind") not in ("product", "story"):   # demo.py ignores own_media on the cta
                    raise HTTPException(status_code=400, detail=f"Cảnh {i + 1} là cảnh kêu gọi mua "
                                        "nên dùng ảnh sản phẩm, không gán hình tự quay.")
                seg["own_media"] = new.own_media
        segments.append(seg)
    kind = "topic" if product.get("kind") == "topic" else "product"
    errors = layout_rules.check_layout(segments, kind, script.get("style") or "simple", product.get("price"))
    if errors:
        raise HTTPException(status_code=400, detail=" ".join(errors))
    if edit.hook is not None:
        script["hook"] = edit.hook.strip()
    if edit.caption is not None:
        script["caption"] = edit.caption.strip()
    if edit.hashtags is not None:
        script["hashtags"] = _clean_hashtags(edit.hashtags)
    script["segments"], script["next_sid"] = segments, nxt
    script.pop("rewrite_request", None)   # a failed --rewrite may leave it behind; no job runs now
    _write_json(path / "script.json", script)


@router.put("/videos/{folder}/layout", dependencies=[Depends(require_studio)])
def save_layout(folder: str, edit: LayoutEdit):
    with _job_lock:
        _no_job_or_409()
        path, script, product = _layout_context(folder)
        _write_layout(path, edit, script, product)
        return video_detail(folder)


@router.post("/videos/{folder}/layout/open", dependencies=[Depends(require_studio)])
def open_layout(folder: str):
    """Reopen the layout of a rendered, not yet approved video. Only JSON is written; the old video stays."""
    with _job_lock:
        _no_job_or_409()
        path, script, product = _layout_context(folder, need_stage=False)
        if script.get("stage"):
            raise HTTPException(status_code=409, detail="Video này đang soạn bố cục rồi")
        if (path / "post.txt").is_file():
            raise HTTPException(status_code=409, detail="Video đã duyệt, không sửa bố cục được")
        if not (path / "video.mp4").is_file():
            raise HTTPException(status_code=409, detail="Video này chưa dựng")
        shutil.copyfile(path / "script.json", path / (BACKUP + ".tmp"))
        (path / (BACKUP + ".tmp")).replace(path / BACKUP)
        segments = script["segments"]
        nxt = int(script.get("next_sid") or 0)
        for k in (int(s["sid"][1:]) for s in segments if layout_rules.valid_sid(s.get("sid"))):
            nxt = max(nxt, k)
        for seg in segments:   # folders made before DR-0014: ids by position, the machine hands them out
            if not layout_rules.valid_sid(seg.get("sid")):
                nxt += 1
                seg["sid"] = f"s{nxt}"
        script["next_sid"], script["stage"] = nxt + 1, "script_review"
        _write_json(path / "script.json", script)
        return video_detail(folder)


@router.post("/videos/{folder}/layout/cancel", dependencies=[Depends(require_studio)])
def cancel_layout(folder: str):
    with _job_lock:
        _no_job_or_409()
        path, _script, _product = _layout_context(folder)
        if not (path / BACKUP).is_file():   # --continue already removed it (C-0014-10)
            raise HTTPException(status_code=409, detail="Bố cục mới đã được dựng một phần, không quay về video cũ "
                                                         "được nữa. Hãy bấm Dựng video theo bố cục này.")
        (path / BACKUP).replace(path / "script.json")
        return video_detail(folder)


class RewriteRequest(BaseModel):
    scenes: Union[List[str], str] = Field(max_length=40)   # ["s2", ...] or "all"
    instruction: str = Field("", max_length=500)


@router.post("/videos/{folder}/rewrite", dependencies=[Depends(require_studio)])
def rewrite(folder: str, req: RewriteRequest):
    path, _script, _product = _layout_context(folder)

    def before() -> None:   # runs under the job lock
        _layout_context(folder)   # the folder may have changed since the check above (under the lock now)
        script = _read_json(path / "script.json")
        sids = [s.get("sid") for s in script.get("segments") or []]
        if req.scenes != "all" and (not isinstance(req.scenes, list) or not req.scenes
                                    or not all(layout_rules.valid_sid(x) and x in sids for x in req.scenes)):
            raise HTTPException(status_code=400, detail="Cảnh cần viết lại không hợp lệ, hãy tải lại trang")
        script["rewrite_request"] = {"scenes": req.scenes, "instruction": req.instruction.strip()}
        _write_json(path / "script.json", script)

    return _start_job("rewrite", path, ["--rewrite"], before)


@router.post("/videos/{folder}/review", dependencies=[Depends(require_studio)])
def run_review(folder: str):
    """DR-0024: "Review lại". Does not use the job slot, so it works while the operator edits the layout."""
    path = _folder_or_404(folder)
    _editable_or_409(path)   # view-only folders never spawn an agent
    if not _read_json(path / "script.json").get("segments"):
        raise HTTPException(status_code=404, detail="Video này chưa có kịch bản")
    if not script_review.agent_name():
        raise HTTPException(status_code=409, detail="Review kịch bản đang tắt (SCRIPT_REVIEW_AGENT trong .env)")
    started = _start_review(path)
    return {"started": started, "busy": not started}


class ContinueRequest(BaseModel):
    revoice_all: Optional[str] = None   # "edge" = read every scene again with the free voice


@router.post("/videos/{folder}/continue", dependencies=[Depends(require_studio)])
def continue_layout(folder: str, req: ContinueRequest = ContinueRequest()):
    if req.revoice_all not in (None, "", "edge"):
        raise HTTPException(status_code=400, detail="Chỉ đọc lại toàn bộ được bằng giọng miễn phí")
    path, _script, _product = _layout_context(folder, allow_interrupted=True)

    def before() -> None:   # fail fast with the same rules demo.py enforces
        script, product = _read_json(path / "script.json"), _read_json(path / "product.json")
        errors = layout_rules.check_layout(script.get("segments") or [], _kind_of(path, product),
                                           script.get("style") or "simple", product.get("price"), strict_lines=True)
        if errors:
            raise HTTPException(status_code=400, detail="Chưa dựng được: " + " ".join(errors))

    args = ["--revoice-all", "edge", "--continue"] if req.revoice_all else ["--continue"]
    return _start_job("continue", path, args, before)


# ---------------------------------------------------------------------------
# Create new video (DR-0007)
# ---------------------------------------------------------------------------

class PreviewRequest(BaseModel):
    source: str = "url"  # "url" | "sheet"
    product_url: Optional[str] = None
    sheet_row: Optional[int] = None
    tab: str = "Tiktok"


class OwnMediaIn(BaseModel):
    """DR-0029: client sends only n, label, note. Any other key (a `file` path, say) is ignored (C-0029-4)."""
    n: int = Field(ge=1, le=MAX_PRODUCT_IMAGES)
    label: str = Field("", max_length=30)
    note: str = Field("", max_length=400)


class OwnAck(BaseModel):
    self_shot: bool = False
    self_bought: bool = False
    no_private_info: bool = False


class CreateVideoRequest(BaseModel):
    kind: str = Field("product", max_length=20)   # "product" | "topic" (DR-0014)
    sheet_row: Optional[int] = None
    product_url: Optional[str] = Field(None, max_length=2000)
    name: Optional[str] = Field(None, max_length=300)
    price: Optional[int] = None
    images: Optional[List[str]] = Field(None, max_length=30)
    style: str = Field("simple", max_length=20)
    category: Optional[str] = Field(None, max_length=100)
    selling_points: Optional[str] = Field(None, max_length=3000)
    notes: Optional[str] = Field(None, max_length=2000)
    tab: str = Field("Tiktok", max_length=60)
    voice: Optional[str] = Field(None, max_length=10)  # DR-0013: None = default engine, "edge" = free voice (no Gemini)
    # topic videos (no selling): one outline line = one scene
    audience: Optional[str] = Field(None, max_length=200)
    outline: Optional[str] = Field(None, max_length=4000)
    voice_gender: Optional[str] = Field(None, max_length=10)   # auto | nam_bac | nu_nam
    concept: Optional[dict] = None   # DR-0022: hook concept picked in Studio (product only)
    own_media: Optional[List[OwnMediaIn]] = Field(None, max_length=MAX_PRODUCT_IMAGES)   # DR-0029 (product only)
    own_media_ack: Optional[OwnAck] = None


class SuggestRequest(BaseModel):
    name: str = Field("", max_length=300)
    price: Optional[int] = None
    category: Optional[str] = Field(None, max_length=100)
    selling_points: Optional[str] = Field(None, max_length=3000)
    notes: Optional[str] = Field(None, max_length=2000)
    kind: str = Field("product", max_length=20)   # DR-0023: "topic" also needs audience + outline
    audience: Optional[str] = Field(None, max_length=200)
    outline: Optional[str] = Field(None, max_length=4000)
    own_media: Optional[List[OwnMediaIn]] = Field(None, max_length=MAX_PRODUCT_IMAGES)   # DR-0029: labels + notes


@router.get("/sheet-rows")
def list_sheet_rows(tab: str = "Tiktok"):
    try:
        sheet = _open_sheet(tab)
    except HTTPException as e:
        return {"available": False, "rows": [], "message": e.detail}
    items = []
    for r in sheet.rows:
        name = (r.get("name") or "").strip()
        url = (r.get("product_url") or "").strip()
        if not name and not url:
            continue
        price = int(re.sub(r"[^\d]", "", r.get("price") or "0") or 0)
        status = (r.get("status") or "").strip()
        imgs = [x.strip() for x in (r.get("images") or "").split("|") if x.strip()]
        items.append({
            "row": int(r["_row"]),
            "name": name or url,
            "price": price,
            "product_url": url,
            "status": status,
            "has_video": status.lower() in ("done", "review", "needs_images"),
            "images_count": len(imgs),
        })
    return {"available": True, "rows": items}


def _travel_pending() -> list:
    """Pending questions of the Travel tab (empty status), as demo.py --travel --sheet sees them."""
    import product_sources

    sheet_ref = (os.environ.get("SPREADSHEET_ID") or settings.SPREADSHEET_ID or "").strip()
    creds = Path(settings.GOOGLE_APPLICATION_CREDENTIALS or "google-credentials.json")
    creds = creds if creds.is_absolute() else REPO_ROOT / creds
    if not sheet_ref or not creds.is_file():
        raise HTTPException(status_code=503, detail="Chưa nối Google Sheet (SPREADSHEET_ID / google-credentials.json).")
    try:
        sheet = product_sources.TravelSheet(sheet_ref, os.environ.get("TRAVEL_TAB", "Travel"), credentials=str(creds))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Không đọc được tab Travel: {e}")
    return sheet.pending()


class TravelCreateRequest(BaseModel):
    """Either a row of the Travel tab (#63) or a new question typed in the form (DR-0028)."""
    row: Optional[int] = Field(None, ge=2)
    question: str = ""
    pillar: str = ""
    source_urls: str = ""
    facts_manual: str = ""
    destination: str = ""
    audience: str = ""
    series: str = ""
    hook_style: str = ""
    notes: str = ""


@router.get("/travel-options")
def get_travel_options():
    return studio_travel.travel_options()


@router.get("/travel-rows")
def list_travel_rows():
    try:
        rows = _travel_pending()
    except HTTPException as e:
        return {"available": False, "rows": [], "message": e.detail}
    return {"available": True, "rows": [{"row": int(r["_row"]), "question": r["question"].strip(),
                                         "series": (r.get("series") or "").strip(),
                                         "hook_style": (r.get("hook_style") or "").strip().lower()} for r in rows]}


@router.post("/create-travel", dependencies=[Depends(require_studio)])
def create_travel(req: TravelCreateRequest):
    fields = {k: getattr(req, k) for k in TravelCreateRequest.model_fields if k != "row"}
    if req.row is None:
        row = studio_travel.check_create_input(fields)
        _no_job_or_409()   # before writing anything (C-0028-3); _start_create_job checks again under the lock
        path = studio_travel.write_create_csv(_logs_root(), row)
        try:
            return _start_create_job(None, ["--travel", "--csv", str(path)])
        except HTTPException:
            path.unlink(missing_ok=True)   # lost the race to another request: this file was never handed to a job
            raise
    if any(fields.values()):
        raise HTTPException(status_code=400, detail="Chỉ chọn một cách: nhập câu hỏi mới, hoặc chọn dòng trong tab Travel.")
    _no_job_or_409()
    if not any(int(r["_row"]) == req.row for r in _travel_pending()):
        raise HTTPException(status_code=400, detail=f"Dòng {req.row} không còn là câu hỏi chưa làm. Tải lại danh sách.")
    return _start_create_job(None, ["--travel", "--sheet", "--sheet-row", str(req.row)])


@router.post("/product-preview", dependencies=[Depends(require_studio)])
def product_preview(req: PreviewRequest):
    import product_sources

    with _job_lock:
        _no_job_or_409()
        _clear_staging()

    use_sheet = req.source == "sheet" or (req.sheet_row is not None and not (req.product_url or "").strip())
    if use_sheet:
        if req.sheet_row is None:
            raise HTTPException(
                status_code=400,
                detail="Hãy chọn một dòng hoặc nhập số dòng trên Google Sheet (bắt đầu từ dòng 2).",
            )
        if req.sheet_row == 1:
            raise HTTPException(
                status_code=400,
                detail="Dòng 1 là dòng tiêu đề cột. Hãy chọn từ dòng số 2 trở đi.",
            )
        if req.sheet_row < 1:
            raise HTTPException(
                status_code=400,
                detail="Số dòng không hợp lệ. Hãy chọn từ dòng số 2 trở đi.",
            )
        sheet = _open_sheet(req.tab)
        row = sheet.get_row(req.sheet_row)
        if not row or (not (row.get("name") or "").strip() and not (row.get("product_url") or "").strip()):
            raise HTTPException(
                status_code=400,
                detail=f"Dòng {req.sheet_row} đang trống hoặc không có sản phẩm. Hãy chọn dòng khác.",
            )
        name = (row.get("name") or "").strip()
        raw_price = (row.get("price") or "").strip()
        price = int(re.sub(r"[^\d]", "", raw_price) or 0) if raw_price != "" else None
        images = [x.strip() for x in (row.get("images") or "").split("|") if x.strip()][:MAX_PRODUCT_IMAGES]
        selling_points = [x.strip() for x in (row.get("selling_points") or "").split("|") if x.strip()]
        category = (row.get("category") or "").strip() or "Nhà cửa"
        notes = (row.get("notes") or "").strip()
        product_url = (row.get("product_url") or "").strip()
        warning = None

        if product_url and (not name or price is None or not images):
            try:
                info = product_sources.fetch_tiktok_product(product_url)
                if not name and info.get("title"):
                    name = info["title"].strip()
                if price is None and info.get("price"):
                    price = int(info["price"])
                if not images and info.get("images"):
                    images = list(info["images"][:MAX_PRODUCT_IMAGES])
                if not selling_points and info.get("description"):
                    selling_points = [
                        ln.lstrip("- ").strip() for ln in info["description"].splitlines() if ln.strip()
                    ][:5]
                if info.get("partial"):
                    warning = (
                        "Đã lấy được tên và 1 ảnh từ link TikTok. Bạn hãy kiểm tra lại Giá bán "
                        "và tải thêm ảnh sản phẩm (nếu có) trước khi bấm Tạo video."
                    )
            except Exception:
                warning = (
                    "TikTok tạm chặn đọc tự động từ link trên dòng này. Đã giữ nguyên thông tin có sẵn "
                    "trên bảng tính; bạn hãy kiểm tra thêm Tên, Giá bán và Ảnh sản phẩm ở bên dưới."
                )

        _write_slots_meta({"preview": images, "overrides": {}})
        return {
            "source": "sheet",
            "sheet_row": req.sheet_row,
            "product_url": product_url,
            "name": name,
            "price": price if price is not None else 0,
            "category": category,
            "images": images,
            "selling_points": "\n".join(selling_points),
            "description": "\n".join(selling_points),
            "notes": notes,
            "status": (row.get("status") or "").strip(),
            "partial": False,
            "blocked": False,
            "warning": warning,
        }

    url = (req.product_url or "").strip()
    if not url or not url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=400,
            detail="Hãy dán đường dẫn (link) sản phẩm TikTok Shop hợp lệ (bắt đầu bằng https://).",
        )
    try:
        info = product_sources.fetch_tiktok_product(url)
        images = list((info.get("images") or [])[:MAX_PRODUCT_IMAGES])
        _write_slots_meta({"preview": images, "overrides": {}})
        pts = [ln.lstrip("- ").strip() for ln in (info.get("description") or "").splitlines() if ln.strip()][:5]
        warning = None
        if info.get("partial"):
            warning = (
                "Đã lấy được tên và 1 ảnh từ link TikTok. Bạn hãy kiểm tra lại Giá bán "
                "và tải thêm ảnh sản phẩm (nếu có) trước khi bấm Tạo video."
            )
        return {
            "source": "url",
            "sheet_row": None,
            "product_url": url,
            "name": (info.get("title") or "").strip(),
            "price": int(info.get("price") or 0),
            "category": "Nhà cửa",
            "images": images,
            "selling_points": "\n".join(pts),
            "description": info.get("description") or "",
            "notes": "",
            "partial": bool(info.get("partial")),
            "blocked": False,
            "warning": warning,
        }
    except Exception:
        _write_slots_meta({"preview": [], "overrides": {}})
        return {
            "source": "url",
            "sheet_row": None,
            "product_url": url,
            "name": "",
            "price": 0,
            "category": "Nhà cửa",
            "images": [],
            "selling_points": "",
            "description": "",
            "notes": "",
            "partial": False,
            "blocked": True,
            "warning": (
                "TikTok tạm chặn đọc tự động từ link này. Bạn chỉ cần tự điền "
                "(1) Tên sản phẩm, (2) Giá bán và (3) Tải ảnh sản phẩm ở bên dưới "
                "rồi bấm Tạo video như bình thường."
            ),
        }


@router.post("/staging-image", dependencies=[Depends(require_studio)])
async def upload_staging_image(request: Request, slot: int = 0):
    if not 0 <= slot < MAX_PRODUCT_IMAGES:
        raise HTTPException(status_code=400, detail="Vị trí ảnh sản phẩm không hợp lệ")
    if int(request.headers.get("content-length") or 0) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="Ảnh quá lớn (tối đa 15 MB)")
    data = await request.body()   # no await while the lock is held
    if not data:
        raise HTTPException(status_code=400, detail="Chưa có dữ liệu ảnh")
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="Ảnh quá lớn (tối đa 15 MB)")
    ext, data = await run_in_threadpool(_clean_own_photo, data)   # C-0029-1: EXIF/GPS gone, rotated; blocking
    with _job_lock:
        _no_job_or_409()
        _staging_root().mkdir(parents=True, exist_ok=True)
        name = _replace_image(_staging_root(), f"anh_sp_{slot + 1}", ext, data)
        meta = _read_slots_meta()
        meta["overrides"][str(slot)] = name
        _write_slots_meta(meta)
    stamp = int((_staging_root() / name).stat().st_mtime)
    return {
        "slot": slot,
        "name": name,
        "url": f"/api/studio/staging-image/{name}?v={stamp}",
        "uploaded": True,
    }


@router.delete("/staging-image", dependencies=[Depends(require_studio)])
def delete_staging_image(slot: int = 0):
    if not 0 <= slot < MAX_PRODUCT_IMAGES:
        raise HTTPException(status_code=400, detail="Vị trí ảnh sản phẩm không hợp lệ")
    with _job_lock:
        _no_job_or_409()
        if _staging_root().is_dir():
            for ext in IMAGE_EXTS:
                (_staging_root() / f"anh_sp_{slot + 1}{ext}").unlink(missing_ok=True)
        meta = _read_slots_meta()
        meta["overrides"][str(slot)] = ""
        _write_slots_meta(meta)
    return {"slot": slot, "deleted": True}


@router.get("/staging-image/{name}")
def get_staging_image(name: str):
    if not STAGING_FILE.match(name) or not (_staging_root() / name).is_file():
        raise HTTPException(status_code=404, detail="Không có ảnh này")
    return FileResponse(_staging_root() / name, headers={"Cache-Control": "no-store"})


# ---------------------------------------------------------------------------
# DR-0029: "Hàng tôi đã mua" - own photos/clips staged as tu_quay_{n}.*, copied by demo.py --create-json
# ---------------------------------------------------------------------------

def _own_staged(n: int) -> Optional[Path]:
    for ext in OWN_STAGING_EXTS:
        f = _staging_root() / f"tu_quay_{n}{ext}"
        if f.is_file():
            return f
    return None


def _stage_own_media(n: int, src: Path) -> dict:
    root, note = _staging_root(), ""
    if _is_clip(_head(src)):
        tmp, _, note = _clean_clip(src, root)
        ext, kind = tmp.suffix, "clip"
    else:
        try:
            ext, out = _clean_own_photo(src.read_bytes())
        except HTTPException as e:
            raise HTTPException(status_code=e.status_code, detail=OWN_BAD if e.detail.startswith("Chỉ nhận ảnh") else e.detail) from None
        kind = "image"
        tmp = root / f"_tmp_{os.urandom(4).hex()}{ext}"
        tmp.write_bytes(out)
    name = f"tu_quay_{n}{ext}"
    try:
        with _job_lock:
            _no_job_or_409()
            size = tmp.stat().st_size
            os.replace(tmp, root / name)
            for old in OWN_STAGING_EXTS:
                if old != ext:
                    (root / f"tu_quay_{n}{old}").unlink(missing_ok=True)
    finally:
        tmp.unlink(missing_ok=True)
    return {"n": n, "name": name, "type": kind, "size": size, "uploaded": True, "note": note,
            "url": f"/api/studio/staging-own-media/{name}?v={int((root / name).stat().st_mtime)}"}


@router.post("/staging-own-media", dependencies=[Depends(require_studio)])
async def upload_staging_own_media(request: Request, n: int = 0):
    if not 1 <= n <= MAX_PRODUCT_IMAGES:
        raise HTTPException(status_code=400, detail="Vị trí hình/clip tự quay phải từ 1 đến 10")
    _no_job_or_409()
    src = await _save_upload(request)
    try:
        if not src.stat().st_size:
            raise HTTPException(status_code=400, detail="Chưa có dữ liệu")
        return await run_in_threadpool(_stage_own_media, n, src)
    finally:
        src.unlink(missing_ok=True)


@router.delete("/staging-own-media", dependencies=[Depends(require_studio)])
def delete_staging_own_media(n: int = 0):
    if not 1 <= n <= MAX_PRODUCT_IMAGES:
        raise HTTPException(status_code=400, detail="Vị trí hình/clip tự quay phải từ 1 đến 10")
    with _job_lock:
        _no_job_or_409()
        for ext in OWN_STAGING_EXTS:
            (_staging_root() / f"tu_quay_{n}{ext}").unlink(missing_ok=True)
    return {"n": n, "deleted": True}


@router.get("/staging-own-media/{name}")
def get_staging_own_media(name: str):
    if not OWN_STAGING_FILE.match(name) or not (_staging_root() / name).is_file():
        raise HTTPException(status_code=404, detail="Không có file này")
    return FileResponse(_staging_root() / name, headers={"Cache-Control": "no-store"})


def _check_own_media(req: "CreateVideoRequest"):
    """C-0029-2 / C-0029-4: validate before anything is written. Returns (own_media specs, ack) or (None, None)."""
    items = req.own_media or []
    if not items:
        return None, None
    ack = req.own_media_ack or OwnAck()
    missing = [OWN_ACK_TEXT[k] for k in OWN_ACK_TEXT if not getattr(ack, k)]
    if missing:
        raise HTTPException(status_code=400, detail="Hãy tick đủ 3 ô xác nhận trước khi tạo video. Còn thiếu: "
                            + "; ".join(f"\"{m}\"" for m in missing) + ".")
    out, seen = [], set()
    for it in items:
        if it.n in seen:
            raise HTTPException(status_code=400, detail=f"Hình/clip tự quay {it.n} bị trùng. Hãy tải lại trang.")
        seen.add(it.n)
        if it.label not in OWN_LABELS:
            raise HTTPException(status_code=400, detail=f"Hình/clip tự quay {it.n}: hãy chọn nhãn cho file này.")
        note = it.note.strip()
        if "\n" in note or "\r" in note or len(note) > OWN_NOTE_MAX:
            raise HTTPException(status_code=400, detail=f"Ghi chú của file {it.n} chỉ viết 1 dòng, tối đa {OWN_NOTE_MAX} ký tự.")
        f = _own_staged(it.n)
        if f is None:
            raise HTTPException(status_code=400, detail=f"File tự quay {it.n} không còn, hãy tải lại")
        out.append({"n": it.n, "label": it.label, "note": note,
                    "type": "clip" if f.suffix in SCENE_CLIP_EXTS else "image"})
    return out, {**{k: True for k in OWN_ACK_TEXT}, "at": datetime.now().isoformat(timespec="seconds")}


def _normalize_create_images(req_images: Optional[List[str]], base_images: List[str]) -> Optional[List[str]]:
    if req_images is not None:
        cleaned = []
        for raw in req_images[:MAX_PRODUCT_IMAGES]:
            item = str(raw or "").strip()
            if not item:
                continue
            if item.startswith("/api/studio/staging-image/"):
                item = item.split("/api/studio/staging-image/", 1)[1].split("?", 1)[0]
            if STAGING_FILE.match(item):
                if not (_staging_root() / item).is_file():
                    raise HTTPException(status_code=400, detail=f"Ảnh tải lên ({item}) không tồn tại, hãy tải lại ảnh")
                cleaned.append(item)
            elif item.startswith(("http://", "https://")):
                cleaned.append(item)
            else:
                raise HTTPException(status_code=400, detail="Nguồn ảnh sản phẩm không hợp lệ")
        return cleaned

    meta = _read_slots_meta()
    preview_imgs = meta["preview"] or base_images
    overrides = meta["overrides"]
    has_disk_staging = any(
        (_staging_root() / f"anh_sp_{k + 1}{ext}").is_file()
        for k in range(MAX_PRODUCT_IMAGES)
        for ext in IMAGE_EXTS
    )
    if not overrides and not has_disk_staging and not preview_imgs:
        return None
    slots = [preview_imgs[k] if k < len(preview_imgs) else None for k in range(MAX_PRODUCT_IMAGES)]
    for k in range(MAX_PRODUCT_IMAGES):
        key = str(k)
        if key in overrides:
            val = overrides[key]
            slots[k] = val if (val and (_staging_root() / val).is_file()) else None
        else:
            for ext in IMAGE_EXTS:
                cand = f"anh_sp_{k + 1}{ext}"
                if (_staging_root() / cand).is_file():
                    slots[k] = cand
                    break
    return [s for s in slots if s]


def _create_topic(req: CreateVideoRequest) -> dict:
    """Topic video (no selling): validate here so a bad request never starts a job or makes a folder (D-19)."""
    name = norm_line(req.name)
    if not 1 <= len(name) <= 120:
        raise HTTPException(status_code=400, detail="Tên chủ đề cần từ 1 đến 120 ký tự")
    outline = layout_rules.clean_outline(req.outline or "")
    errors = layout_rules.check_outline(outline)
    if errors:
        n = len(outline)
        hint = (f" Xoá bớt {n - layout_rules.OUTLINE_MAX} dòng." if n > layout_rules.OUTLINE_MAX
                else " Thêm ý cho đủ dòng." if n < layout_rules.OUTLINE_MIN else "")
        raise HTTPException(status_code=400, detail=" ".join(errors) + hint)
    voice, gender = (req.voice or "edge"), (req.voice_gender or "auto")
    if voice not in ("edge", "gemini"):
        raise HTTPException(status_code=400, detail="Giọng đọc phải là Gemini hoặc miễn phí (edge-tts)")
    if gender not in ("auto", "nam_bac", "nu_nam"):
        raise HTTPException(status_code=400, detail="Giọng đọc phải là Tự chọn, Nam hoặc Nữ")
    if len(req.notes or "") > 500:
        raise HTTPException(status_code=400, detail="Điều cần tránh dài quá 500 ký tự")
    images = _normalize_create_images(req.images or [], [])
    return _start_create_job({"kind": "topic", "name": name, "outline": outline,
                              "audience": norm_line(req.audience)[:200], "notes": (req.notes or "").strip() or None,
                              "images": images, "voice": voice, "voice_gender": gender,
                              "concept": _clean_concept(req.concept),
                              "output_dir": str(video_paths.base_dir("sport"))})


def _clean_concept(c) -> Optional[dict]:
    """Keep only known string fields, capped (demo.clean_concept does the same again)."""
    if not isinstance(c, dict) or not isinstance(c.get("hook"), str) or not c["hook"].strip():
        return None
    caps = {"hook_style": 20, "hook": 80, "opening_line": 140, "visual": 200, "image_prompt": 400}
    if any(c.get(k) is not None and not isinstance(c[k], str) for k in caps):
        return None
    out = {k: (c.get(k) or "").strip()[:n] for k, n in caps.items()}
    if out["hook_style"] not in ("question", "shock", "relatable", "bold_claim", "story"):   # = demo.CONCEPT_STYLES
        out["hook_style"] = "question"
    return out


@router.post("/suggest-concepts", dependencies=[Depends(require_studio)])
def suggest_concepts(req: SuggestRequest):
    """DR-0022: 3 hook concepts from one Groq call, run as demo.py --suggest-json (C-0001-2)."""
    if req.kind not in ("product", "topic"):
        raise HTTPException(status_code=400, detail="Loại video không hợp lệ")
    topic = req.kind == "topic"
    name = norm_line(req.name) if topic else (req.name or "").strip()
    if topic:   # DR-0023 Q-2: same checks as _create_topic, before any Groq call
        if not 1 <= len(name) <= 120:
            raise HTTPException(status_code=400, detail="Hãy nhập Tên chủ đề (1 đến 120 ký tự) trước khi xin gợi ý.")
        outline = layout_rules.clean_outline(req.outline or "")
        errors = layout_rules.check_outline(outline)
        if errors:
            raise HTTPException(status_code=400, detail=" ".join(errors))
    elif not name:
        raise HTTPException(status_code=400, detail="Hãy nhập Tên sản phẩm trước khi xin gợi ý.")
    else:
        _validate_price(req.price)
    _no_job_or_409()
    points = [p.strip().lstrip("-• ").strip() for p in re.split(r"[\n|]+", req.selling_points or "") if p.strip()]
    _logs_root().mkdir(parents=True, exist_ok=True)
    path = _logs_root() / f"suggest-{uuid.uuid4().hex}.json"
    if topic:
        _write_json(path, {"kind": "topic", "name": name, "audience": norm_line(req.audience)[:200], "outline": outline,
                           "notes": (req.notes or "").strip()[:500]})
    else:
        _write_json(path, {"name": name, "price": req.price or 0, "category": (req.category or "").strip(),
                           "selling_points": points, "notes": (req.notes or "").strip(),
                           "own_media": [m.model_dump() for m in req.own_media or []]})
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        r = subprocess.run([sys.executable, str(DEMO), "--suggest-json", str(path)], cwd=str(REPO_ROOT),
                           capture_output=True, text=True, timeout=90, env=env)
        raw = json.loads(r.stdout.strip().splitlines()[-1])["concepts"] if r.returncode == 0 else None
        concepts = [x for x in raw if isinstance(x, dict) and isinstance(x.get("hook"), str) and x["hook"].strip()
                    and isinstance(x.get("opening_line"), str) and x["opening_line"].strip()] if isinstance(raw, list) else None
    except (subprocess.TimeoutExpired, ValueError, KeyError, IndexError, TypeError, AttributeError):
        concepts = None
    finally:
        path.unlink(missing_ok=True)
    if not concepts:
        raise HTTPException(status_code=502, detail="Chưa nhờ AI gợi ý được lúc này (có thể hết lượt Groq hoặc mạng chậm). Đợi một lát rồi bấm lại.")
    return {"concepts": concepts}


@router.post("/create", dependencies=[Depends(require_studio)])
def create_video(req: CreateVideoRequest):
    import product_sources

    _no_job_or_409()
    if req.kind == "topic":
        return _create_topic(req)
    if req.kind != "product":
        raise HTTPException(status_code=400, detail="Loại video chưa hỗ trợ")
    if req.style not in ("story", "simple"):
        raise HTTPException(status_code=400, detail="Kiểu video phải là story hoặc simple")
    if req.voice not in (None, "", "gemini", "edge"):
        raise HTTPException(status_code=400, detail="Giọng đọc phải là Gemini hoặc miễn phí (edge-tts)")
    _validate_price(req.price)
    own_media, own_ack = _check_own_media(req)

    url = (req.product_url or "").strip()
    name = (req.name or "").strip()
    sheet_row = req.sheet_row
    if sheet_row is None and not url and not name:
        raise HTTPException(
            status_code=400,
            detail="Hãy dán link sản phẩm TikTok Shop hoặc chọn dòng trên Google Sheet.",
        )

    base_images: List[str] = []
    csv_path_used = ""
    sheet_ref = (os.environ.get("SPREADSHEET_ID") or settings.SPREADSHEET_ID or "").strip()

    if sheet_row is not None:
        if sheet_row == 1:
            raise HTTPException(
                status_code=400,
                detail="Dòng 1 là dòng tiêu đề cột. Hãy chọn từ dòng số 2 trở đi.",
            )
        if sheet_row < 1:
            raise HTTPException(
                status_code=400,
                detail="Số dòng không hợp lệ. Hãy chọn từ dòng số 2 trở đi.",
            )
        sheet = _open_sheet(req.tab)
        csv_path_used = str(getattr(sheet, "path", "") or "")
        row = sheet.get_row(sheet_row)
        if not row or (
            not (row.get("name") or "").strip()
            and not (row.get("product_url") or "").strip()
            and not name
            and not url
        ):
            raise HTTPException(
                status_code=400,
                detail=f"Dòng {sheet_row} đang trống hoặc không có sản phẩm. Hãy chọn dòng khác.",
            )
        base_images = [x.strip() for x in (row.get("images") or "").split("|") if x.strip()][:MAX_PRODUCT_IMAGES]
        row_name = (row.get("name") or "").strip()
        row_url = url or (row.get("product_url") or "").strip()
        if not name and not row_name:
            if row_url:
                try:
                    info = product_sources.fetch_tiktok_product(row_url)
                    name = (info.get("title") or "").strip()
                    if not base_images and info.get("images"):
                        base_images = list(info["images"][:MAX_PRODUCT_IMAGES])
                except Exception:
                    pass
            if not name:
                raise HTTPException(
                    status_code=400,
                    detail="TikTok tạm chặn đọc tự động từ link này. Bạn hãy tự nhập Tên sản phẩm rồi bấm Tạo video.",
                )
    else:
        if url and (not name or req.price is None or req.images is None):
            try:
                info = product_sources.fetch_tiktok_product(url)
                if not name and info.get("title"):
                    name = info["title"].strip()
                if req.price is None and info.get("price"):
                    req.price = int(info["price"])
                if info.get("images"):
                    base_images = list(info["images"][:MAX_PRODUCT_IMAGES])
            except Exception:
                if not name:
                    raise HTTPException(
                        status_code=400,
                        detail="TikTok tạm chặn đọc tự động từ link này. Bạn hãy tự nhập Tên sản phẩm rồi bấm Tạo video.",
                    )
        if not name:
            raise HTTPException(status_code=400, detail="Hãy nhập Tên sản phẩm trước khi bấm Tạo video.")

    final_images = _normalize_create_images(req.images, base_images)
    points = [
        p.strip().lstrip("-• ").strip()
        for p in re.split(r"[\n|]+", req.selling_points or "")
        if p.strip()
    ]
    spec = {
        "sheet_row": sheet_row,
        "sheet_ref": sheet_ref,
        "csv_path": csv_path_used,
        "tab": req.tab,
        "product_url": url or None,
        "name": name or None,
        "price": req.price,
        "images": final_images,
        "style": req.style,
        "category": (req.category or "").strip() or None,
        "selling_points": points or None,
        "notes": (req.notes or "").strip() or None,
        "voice": req.voice or None,
        "concept": _clean_concept(req.concept),
        "output_dir": str(video_paths.base_dir("product")),
    }
    if own_media:   # demo.py copies tu_quay_<n>.* from STUDIO_STAGING_DIR and writes file + sha256 itself
        spec["own_media"] = own_media
        spec["own_media_ack"] = own_ack
    return _start_create_job(spec)
