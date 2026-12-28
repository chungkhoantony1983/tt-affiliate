"""
Queue an approved, non-selling video on TikTok through Buffer (DR-0037).

TikTok only approves apps that are open to third-party users, so this project cannot have its own posting app.
Buffer already has one: its API takes the local video.mp4 and publishes it at the next free slot of the posting
schedule set in Buffer.

  python demo.py --buffer DIR [--buffer-force]    send one approved folder (also the Studio button)
  python buffer_publish.py --check                show the connected TikTok channel, sends nothing

.env: BUFFER_API_KEY, BUFFER_AUTO_POST=1 (approve = queue), BUFFER_CHANNEL_ID (only with several TikTok channels).

Never sends a product video: the Buffer API has no field for a TikTok Shop product (C-0037-1).
A post is never created twice: _buffer.json is written before the create call, and a call whose result is not
known is not repeated until a person has looked in Buffer (C-0037-3).
"""
import base64
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

import video_paths

API_URL = "https://api.buffer.com"
UPLOAD_URL = "https://uploads.buffer.com/uploads"
STATE_FILE = "_buffer.json"        # "_" prefix: never uploaded to Drive
MAX_BYTES = 100 * 1000 * 1000      # Buffer's single-request limit
MAX_CAPTION = 2200                 # TikTok caption limit
MAX_HASHTAGS = 5                   # TikTok limit (Buffer help center)
NOT_READY_WAIT_S = 15
QUEUED_MARK = "=== ĐÃ XẾP LỊCH TỰ ĐĂNG QUA BUFFER, ĐỪNG ĐĂNG TAY ===\n"

CHANNELS_QUERY = "query($input: ChannelsInput!) { channels(input: $input) { id name service } }"
CREATE_MUTATION = ("mutation($input: CreatePostInput!) { createPost(input: $input) { __typename "
                   "... on PostActionSuccess { post { id dueAt } } ... on MutationError { message } } }")


class BufferError(RuntimeError):
    """Nothing was posted; message is Vietnamese, for the operator."""


class BufferUnknown(BufferError):
    """The create call may or may not have gone through."""


def _env(key: str) -> str:
    # An empty value in the environment wins over .env, so tests can switch Buffer off.
    raw = os.environ[key] if key in os.environ else (video_paths._env_file_value(key) or "")
    return raw.strip()


def configured() -> bool:
    return _env("BUFFER_API_KEY") not in ("", "...")


def auto_enabled() -> bool:
    return configured() and _env("BUFFER_AUTO_POST") == "1"


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def content_kind(folder: Path):
    """travel | topic | exercise | poetry, or None. Anything not positively known as non-selling is None."""
    folder = Path(folder)
    if (folder / "topic.json").is_file():
        return "travel"
    if (folder / "product.json").is_file():
        return "topic" if _read(folder / "product.json").get("kind") == "topic" else None
    script = _read(folder / "script.json")
    if script.get("kind") == "poetry":
        return "poetry"
    return "exercise" if script.get("series_id") else None


def state(folder: Path) -> dict:
    return _read(Path(folder) / STATE_FILE)


def _save_state(folder: Path, **data) -> None:
    path = Path(folder) / STATE_FILE
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({**data, "at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S")},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _section(text: str, title: str) -> str:
    """Body of one '=== TITLE...' section of post.txt."""
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith("=== "):
            inside = line.startswith("=== " + title)
        elif inside:
            out.append(line)
    return "\n".join(out).strip()


def _limit_hashtags(text: str) -> str:
    seen, lines = 0, []
    for line in text.split("\n"):
        words = []
        for w in line.split(" "):
            if len(w) > 1 and w.startswith("#"):
                seen += 1
                if seen > MAX_HASHTAGS:
                    continue
            words.append(w)
        lines.append(" ".join(words).rstrip())
    return "\n".join(lines).strip()


def caption_of(folder: Path) -> str:
    """Caption as it must appear on TikTok. Travel credits that the manual flow puts in a pinned comment go into
    the caption, because Buffer cannot pin a comment and CC BY requires them (C-0037-4)."""
    folder = Path(folder)
    if content_kind(folder) == "travel":
        post = (folder / "post.txt").read_text(encoding="utf-8")
        parts = [_section(post, "CAPTION"), _section(post, "GHI CÔNG ẢNH")]
        credits = _section(post, "BÌNH LUẬN GHIM")
        if credits:
            parts.append("Credits:\n" + credits)
        text = "\n\n".join(p for p in parts if p)
    else:
        script = _read(folder / "script.json")
        tags = " ".join(str(t) for t in script.get("hashtags") or [])
        text = f"{str(script.get('caption') or '').strip()} {tags}".strip()
    text = _limit_hashtags(text)
    if not text:
        raise BufferError("Video chưa có chữ đăng kèm.")
    if len(text) > MAX_CAPTION:
        raise BufferError(f"Chữ đăng kèm (gồm ghi công ảnh) dài {len(text)} ký tự, TikTok chỉ nhận {MAX_CAPTION}. Hãy đăng tay video này.")
    return text


def _headers() -> dict:
    return {"Authorization": f"Bearer {_env('BUFFER_API_KEY')}"}


def _short(x) -> str:
    return " ".join(str(x).split())[:200]


def _graphql(client: httpx.Client, query: str, variables: dict = None) -> dict:
    r = client.post(API_URL, headers=_headers(), json={"query": query, "variables": variables or {}})
    if r.status_code in (401, 403):
        raise BufferError("Buffer không nhận khoá API. Tạo khoá mới ở publish.buffer.com/settings/api rồi sửa BUFFER_API_KEY.")
    if r.status_code == 429:
        raise BufferError("Buffer báo gọi quá nhiều lần, đợi 15 phút rồi thử lại.")
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.status_code >= 500 or not isinstance(body, dict):
        raise BufferUnknown(f"Buffer lỗi máy chủ (HTTP {r.status_code}).")
    if body.get("errors"):
        raise BufferError(f"Buffer từ chối: {_short(body['errors'][0].get('message', body['errors'][0]))}")
    if r.status_code >= 400:
        raise BufferError(f"Buffer trả lời lạ (HTTP {r.status_code}).")
    if not isinstance(body.get("data"), dict):
        raise BufferUnknown("Buffer trả lời thiếu dữ liệu.")
    return body["data"]


def find_channel(client: httpx.Client) -> dict:
    """{id, name, org} of the TikTok channel to post to."""
    found = []
    for org in _graphql(client, "query { account { organizations { id name } } }")["account"]["organizations"]:
        for ch in _graphql(client, CHANNELS_QUERY, {"input": {"organizationId": org["id"]}})["channels"]:
            if ch["service"] == "tiktok":
                found.append({"id": ch["id"], "name": ch["name"], "org": org["id"]})
    want = _env("BUFFER_CHANNEL_ID")
    if want:
        found = [c for c in found if c["id"] == want]
        if not found:
            raise BufferError("Không thấy kênh TikTok có mã BUFFER_CHANNEL_ID trong tài khoản Buffer.")
    if not found:
        raise BufferError("Tài khoản Buffer chưa nối kênh TikTok nào.")
    if len(found) > 1:
        names = ", ".join(f"{c['name']} = {c['id']}" for c in found)
        raise BufferError(f"Buffer có nhiều kênh TikTok, hãy đặt BUFFER_CHANNEL_ID trong .env: {names}")
    return found[0]


def _upload(client: httpx.Client, video: Path, org: str) -> str:
    size = video.stat().st_size
    if size > MAX_BYTES:
        raise BufferError(f"Video nặng {size / 1e6:.0f} MB, quá mức 100 MB gửi một lần. Hãy đăng tay video này.")

    def b64(s: str) -> str:
        return base64.b64encode(s.encode("utf-8")).decode("ascii")
    r = client.post(UPLOAD_URL, content=video.read_bytes(), headers={
        **_headers(), "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
        "Upload-Length": str(size), "Upload-Metadata": f"filename {b64('video.mp4')},organizationId {b64(org)}"})
    if r.status_code != 201:
        raise BufferError(f"Tải video lên Buffer lỗi (HTTP {r.status_code}): {_short(r.text)}")
    asset = r.json()
    if asset.get("status") != "ready":
        time.sleep(NOT_READY_WAIT_S)
    return asset["id"]


def _create(client: httpx.Client, channel_id: str, asset_id: str, caption: str) -> dict:
    payload = {"channelId": channel_id, "text": caption, "schedulingType": "automatic", "mode": "addToQueue",
               "needsApproval": False, "assets": [{"video": {"id": asset_id}}],
               "metadata": {"tiktok": {"isAiGenerated": True}}}   # every video here has a machine voice (C-0037-2)
    try:
        res = _graphql(client, CREATE_MUTATION, {"input": payload})["createPost"]
    except httpx.ConnectError as e:
        raise BufferError(f"Không nối được Buffer: {_short(e)}")
    except httpx.HTTPError as e:   # sent, but no answer
        raise BufferUnknown(f"Mất kết nối khi đang tạo bài ({type(e).__name__}).")
    if not res.get("post"):
        raise BufferError(f"Buffer từ chối: {_short(res.get('message') or res.get('__typename'))}")
    return res["post"]


def _local_time(due) -> str:
    try:
        return datetime.fromisoformat(str(due).replace("Z", "+00:00")).astimezone().strftime("%H:%M %d/%m/%Y")
    except ValueError:
        return "theo lịch trong Buffer"


def _mark_post_txt(folder: Path) -> None:
    path = folder / "post.txt"
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        if not text.startswith(QUEUED_MARK):
            path.write_text(QUEUED_MARK + "\n" + text, encoding="utf-8")


def send(folder: Path, force: bool = False, client: httpx.Client = None) -> dict:
    """Queue the video. Returns the saved state; raises BufferError when it was not queued."""
    folder = Path(folder)
    if not configured():
        raise BufferError("Chưa đặt BUFFER_API_KEY trong .env.")
    if content_kind(folder) is None:
        raise BufferError("Chỉ tự đăng video không bán hàng. Video sản phẩm phải đăng tay để gắn giỏ hàng.")
    if not (folder / "post.txt").is_file() or not (folder / "video.mp4").is_file():
        raise BufferError("Video chưa được duyệt nên chưa gửi sang Buffer được.")
    old = state(folder)
    if old.get("state") == "queued":
        print(f"[BUFFER_QUEUED] Video đã có trong lịch Buffer từ trước ({_local_time(old.get('due_at'))}), không gửi lại.")
        _mark_post_txt(folder)
        return old
    if old.get("state") == "submitting" and not force:
        raise BufferUnknown("Lần gửi trước không rõ kết quả. Mở Buffer xem video đã có trong lịch chưa rồi mới gửi lại.")
    own_client = client is None
    client = client or httpx.Client(timeout=httpx.Timeout(300, connect=20))
    try:
        caption = caption_of(folder)
        channel = find_channel(client)
        print(f"📤 Buffer: đang gửi video sang kênh {channel['name']}")
        asset_id = _upload(client, folder / "video.mp4", channel["org"])
        _save_state(folder, state="submitting", channel=channel["name"])
        post = _create(client, channel["id"], asset_id, caption)
    except BufferUnknown as e:
        if state(folder).get("state") != "submitting":   # failed before the create call: nothing was posted
            _save_state(folder, state="failed", error=_short(e))
            raise BufferError(str(e))
        raise
    except (BufferError, httpx.HTTPError, OSError, KeyError, TypeError, ValueError) as e:
        if state(folder).get("state") == "submitting" and not isinstance(e, BufferError):
            raise BufferUnknown(f"Buffer trả lời lạ khi tạo bài ({type(e).__name__}).")
        msg = str(e) if isinstance(e, BufferError) else f"Lỗi khi gọi Buffer ({type(e).__name__}): {_short(e)}"
        _save_state(folder, state="failed", error=msg)
        raise BufferError(msg)
    finally:
        if own_client:
            client.close()
    _save_state(folder, state="queued", post_id=post["id"], due_at=post.get("dueAt"), channel=channel["name"])
    _mark_post_txt(folder)
    print(f"[BUFFER_QUEUED] Đã xếp lịch đăng lên TikTok ({channel['name']}): {_local_time(post.get('dueAt'))}")
    return state(folder)


def auto_send(folder: Path) -> bool:
    """Called right after a person approved the video. True when the caller may go on and delete the local folder;
    False when sending failed, so the folder must stay for another try. Never raises."""
    folder = Path(folder)
    if not auto_enabled() or content_kind(folder) is None:
        return True
    if not video_paths.in_video_tree(folder):   # sandbox or test copy: must never reach the real channel (C-0037-5)
        print("ℹ️  Buffer: thư mục nằm ngoài kho video (bản sao thử), không tự đăng")
        return True
    try:
        send(folder)
        return True
    except Exception as e:
        print(f"[BUFFER_FAILED] Đã duyệt nhưng chưa xếp lịch đăng được: {_short(e).rstrip(".")}. Video vẫn giữ trên máy.")
        return False


def public_view(folder: Path) -> dict:
    """What Studio shows for one folder."""
    s = state(folder)
    kind = content_kind(folder)
    return {"configured": configured(), "auto": auto_enabled() and kind is not None, "eligible": kind is not None,
            "state": s.get("state"), "due_at": s.get("due_at"), "error": s.get("error"), "channel": s.get("channel")}


def main() -> int:
    if sys.argv[1:] != ["--check"]:
        print("Usage: python buffer_publish.py --check   (send a video: python demo.py --buffer DIR)")
        return 2
    if not configured():
        print("❌ Chưa đặt BUFFER_API_KEY trong .env")
        return 1
    try:
        with httpx.Client(timeout=30) as client:
            ch = find_channel(client)
    except (BufferError, httpx.HTTPError) as e:
        print(f"❌ {_short(e)}")
        return 1
    print(f"✅ Buffer đã nối kênh TikTok: {ch['name']}")
    print("   Tự đăng khi duyệt: " + ("BẬT" if auto_enabled() else "TẮT (đặt BUFFER_AUTO_POST=1 để bật)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
