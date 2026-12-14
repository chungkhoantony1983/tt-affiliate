"""
Studio support for travel folders (DR-0002, spec travel-content T-5, T-16, T-17).

A travel folder has topic.json instead of product.json. This module only reads/writes JSON
(C-0001-2): it never imports travel.py or demo.py. Number checks (C-0002-1) and re-voicing run
in the subprocess `demo.py --render-only`, which exits 5 (fact_check) on a wrong number.

Folder data format assumed:
  topic.json  {question, destination, audience, pillar, kind: "travel",
               profile_snapshot: {subtitle_langs: ["vi"], sources: [{domain, ...}], ...}}
  facts.json  [{id, claim, quote, url, source_name, tier, checked_on "YYYY-MM-DD", volatile}]
              (a {"facts": [...]} wrapper is accepted too)
  script.json {hook, caption, hashtags, needs_render, tts_provider,
               segments: [{kind: hook|bridge|answer|teaser|outro, line, audio_line, text, subs: {lang: str},
                           fact_ids: [...], media: <index into media[]>, shares: <owner scene index>}],
               media: [{provider, id, page, author, license}]}
"""
import csv
import hashlib
import json
import os
import re
import tempfile
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlsplit

from fastapi import HTTPException

MAX_LINE = 220        # travel line cap (T-18)
MAX_SUB = 220         # one subtitle per scene, per language
MAX_TEXT_WORDS = {"hook": 10, "default": 6}  # on-screen words per scene kind (travel.py: MAX_HOOK_WORDS / MAX_TEXT_WORDS)
END_KINDS = ("outro", "teaser")   # travel.END_KINDS: closing scenes show the hook's picture
MAX_BRIDGE_WORDS = 12             # travel.MAX_BRIDGE_WORDS (C-0010-4); travel.py checks the words themselves
FACT_ID = re.compile(r"^[A-Za-z0-9_-]{1,20}$")  # ids end up in a pasted shell command
STALE_DAYS = 30
MAX_FACTS = 50
MAX_AI_IMAGES = 4   # DR-0015, same number as travel.MAX_AI_IMAGES
REJECT_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")   # same shape as travel.rejected_stock accepts
MAX_REJECTED = 200
# DR-0015: same rule as travel.SUBJECT_RE (this module never imports travel.py); travel.py re-checks on every build
SUBJECT_RE = re.compile(r"^[^\W_]+(?:[ -][^\W_]+){0,2}$")
SCENE_MEDIA = re.compile(r"^(clip_\d+\.mp4|(?:canh|img)_\d+\.(?:png|jpg|jpeg|webp)|tu_chup_\d{1,3}\.(?:png|jpg|jpeg|webp)|_the_\d{1,3}\.png)$")
OWN_FILE = re.compile(r"^tu_chup_\d{1,3}\.(png|jpg|jpeg|webp)$")   # DR-0019: same string as travel.py
OWN_EXTS = (".png", ".jpg", ".jpeg", ".webp")
UPLOAD_PROVIDERS = ("ai", "own")   # DR-0019: pictures the operator uploaded (never in seg["stock"] / rejected_media)
MIN_OWN_SIDE = 720
REPO_ROOT = Path(__file__).resolve().parents[3]
KEEP_SYMBOLS = "°©®™"  # symbols that render fine and appear in real text (25°C)
MAX_FIELD = 600       # cap for any string shown back to the page
PROVIDER_HOSTS = {
    "pixabay": ("pixabay.com",),
    "pexels": ("pexels.com",),
    "wikimedia": ("commons.wikimedia.org",),
}


def is_travel(folder: Path) -> bool:
    return (folder / "topic.json").is_file()


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _s(value, cap: int = MAX_FIELD) -> str:
    return str(value if value is not None else "")[:cap]


def _host_ok(url: str, domains) -> bool:
    """https only, no userinfo, no custom port, host equals a domain or is a subdomain of it (T-1/T-17)."""
    try:
        parts = urlsplit(url or "")
        host = (parts.hostname or "").lower()
        if parts.scheme != "https" or not host or parts.username or parts.password:
            return False
        if parts.port not in (None, 443):
            return False
    except ValueError:
        return False
    return any(host == d or host.endswith("." + d) for d in domains)


def _snapshot(topic: dict) -> dict:
    snap = topic.get("profile_snapshot")
    return snap if isinstance(snap, dict) else {}


def subtitle_langs(topic: dict) -> List[str]:
    langs = _snapshot(topic).get("subtitle_langs")
    if not isinstance(langs, list):
        return []
    return [l for l in langs if isinstance(l, str) and re.fullmatch(r"[A-Za-z-]{1,10}", l)]


def _source_domains(topic: dict) -> list:
    out = []
    for src in _snapshot(topic).get("sources") or []:
        if isinstance(src, dict) and isinstance(src.get("domain"), str):
            out.append(src["domain"].lower().lstrip("."))
    return out


def _manual_domains(topic: dict) -> list:
    """Domains the code cannot fetch itself (auto_fetch false): their facts need --confirm when refreshed."""
    out = []
    for src in _snapshot(topic).get("sources") or []:
        if isinstance(src, dict) and isinstance(src.get("domain"), str) and src.get("auto_fetch") is False:
            out.append(src["domain"].lower().lstrip("."))
    return out


def check_chars(value: str, label: str) -> None:
    """Reject emoji and other characters the video font cannot draw (400, Vietnamese message)."""
    for ch in value or "":
        cat = unicodedata.category(ch)
        if ord(ch) > 0xFFFF or cat in ("Cc", "Cf", "Cs", "Co", "Cn") or ch == "\ufe0f" \
                or (cat == "So" and ch not in KEEP_SYMBOLS):
            raise HTTPException(status_code=400,
                                detail=f"{label}: có ký tự không hiện được trên video (biểu tượng cảm xúc hoặc ký hiệu lạ). Hãy bỏ ký tự đó")


def _days_old(checked_on) -> Optional[int]:
    try:
        return (date.today() - datetime.strptime(str(checked_on)[:10], "%Y-%m-%d").date()).days
    except ValueError:
        return None


def _is_stale(f: dict) -> bool:
    """Volatile fact checked more than STALE_DAYS ago; a missing/invalid date counts as stale (like travel.stale_facts)."""
    if not f.get("volatile"):
        return False
    age = _days_old(f.get("checked_on"))
    return age is None or age > STALE_DAYS


def _facts(folder: Path, topic: dict) -> tuple:
    raw = _read_json(folder / "facts.json")
    if isinstance(raw, dict):
        raw = raw.get("facts")
    if not isinstance(raw, list):
        raw = []
    domains = _source_domains(topic)
    manual_domains = _manual_domains(topic)
    facts, dropped, stale_ids, confirm_ids, stale_labels = [], 0, [], [], {}
    for f in raw[:MAX_FACTS]:
        if not isinstance(f, dict):
            continue
        fid = str(f.get("id") if f.get("id") is not None else "")
        if not FACT_ID.match(fid):
            dropped += 1
            continue
        if _is_stale(f):
            stale_ids.append(fid)
            stale_labels[fid] = _s(f.get("claim"), 40)
            if f.get("manual") or _host_ok(f.get("url"), manual_domains):
                confirm_ids.append(fid)
        url = f.get("url")
        if not domains:
            # No source list in the snapshot -> the host cannot be checked: show the fact without a link
            dropped += 1
            url = None
        elif not _host_ok(url, domains):
            dropped += 1
            continue
        facts.append({
            "id": fid,
            "claim": _s(f.get("claim")),
            "quote": _s(f.get("quote")),
            "url": url,
            "source_name": _s(f.get("source_name"), 120),
            "tier": f.get("tier") if isinstance(f.get("tier"), int) else None,
            "checked_on": _s(f.get("checked_on"), 10),
            "volatile": bool(f.get("volatile")),
            "stale": _is_stale(f),
            "manual": bool(f.get("manual")),
        })
    return facts, dropped, stale_ids, confirm_ids, stale_labels


def _seg_media(seg: dict) -> list:
    m = seg.get("media")
    items = m if isinstance(m, list) else [m]
    return [i for i in items if isinstance(i, int) and not isinstance(i, bool)]


def _credits(script: dict) -> list:
    scenes = {}
    for n, seg in enumerate(script.get("segments") or [], 1):
        for k in _seg_media(seg):
            scenes.setdefault(k, []).append(n)
    out = []
    for k, m in enumerate(script.get("media") or []):
        if not isinstance(m, dict) or m.get("provider") == "card":
            continue
        provider = str(m.get("provider") or "").lower()
        hosts = PROVIDER_HOSTS.get(provider)
        page = m.get("page")
        out.append({
            "provider": _s(provider, 20),
            "id": _s(m.get("id"), 40),
            "page": page if hosts and _host_ok(page, hosts) else None,
            "author": _s(m.get("author"), 120),
            "license": _s(m.get("license"), 80),
            "scenes": scenes.get(k, []),
        })
    return out


def _subs(seg: dict, langs: List[str]) -> dict:
    raw = seg.get("subs") if isinstance(seg.get("subs"), dict) else {}
    return {l: _s(raw.get(l), 400) for l in langs}


def _media_name(script: dict, seg: dict) -> str:
    """File name of the picture this scene was built with ("" when none or not a plain scene file)."""
    media = script.get("media") or []
    for k in _seg_media(seg)[:1]:
        if 0 <= k < len(media) and isinstance(media[k], dict):
            entry = media[k]
            stock = seg.get("stock") if isinstance(seg.get("stock"), dict) else {}
            if entry.get("provider") in UPLOAD_PROVIDERS and isinstance(stock.get("media"), dict):
                entry = stock["media"]   # shown once the operator's picture is removed, before the next build
            name = str(entry.get("file") or "")
            return name if SCENE_MEDIA.match(name) else ""
    return ""


def own_file(folder: Path, index: int) -> Optional[str]:
    """tu_chup_{index+1}.<ext> on disk (DR-0019), None when the scene has no photo of its own."""
    for ext in OWN_EXTS:
        if (folder / f"tu_chup_{index + 1}{ext}").is_file():
            return f"tu_chup_{index + 1}{ext}"
    return None


def own_warning(folder: Path, name: Optional[str]) -> bool:
    """True when the operator's photo is small or landscape: it gets cropped hard in the 9:16 frame.
    Size is read after EXIF rotation was already applied on upload, so the stored file is what counts."""
    if not name:
        return False
    try:
        from PIL import Image
        with Image.open(folder / name) as im:
            w, h = im.size
    except Exception:
        return False
    return min(w, h) < MIN_OWN_SIDE or w > h


def document_subjects(topic: dict) -> list:
    """media_keywords.document_subjects of the destination (DR-0019): the snapshot first, the profile file for
    folders made before the list existed. The list lives in the profile, not in code (C-0002-5)."""
    dest = _snapshot(topic).get("destination")
    mk = dest.get("media_keywords") if isinstance(dest, dict) else None
    words = mk.get("document_subjects") if isinstance(mk, dict) else None
    if not isinstance(words, list):
        code = topic.get("destination")
        words = []
        if isinstance(code, str) and re.fullmatch(r"[a-z]{2,10}", code):
            data = _read_json(REPO_ROOT / "content" / "travel" / "destinations" / f"{code}.json")
            mk = data.get("media_keywords") if isinstance(data, dict) else None
            words = mk.get("document_subjects") if isinstance(mk, dict) else []
    return [w.strip().lower() for w in (words or []) if isinstance(w, str) and w.strip()]


def _plain(text: str) -> str:
    """Lower case, accents dropped, punctuation to single spaces (matching ignores accents, DR-0019)."""
    base = "".join(c for c in unicodedata.normalize("NFD", str(text).replace("đ", "d").replace("Đ", "D").lower())
                   if unicodedata.category(c) != "Mn")
    return " " + re.sub(r"[^\w]+", " ", base).strip() + " "


def is_document_scene(seg: dict, words: list) -> bool:
    subject = seg.get("subject") if isinstance(seg.get("subject"), list) else []
    plain = [_plain(w) for w in words]
    return any(w in _plain(p) for p in subject for w in plain if w.strip())


def scene_media(script: dict, seg: dict) -> Optional[dict]:
    """media[] entry the scene was built with, None when missing."""
    media = script.get("media") or []
    k = seg.get("media")
    if seg.get("media_flag") or not (isinstance(k, int) and not isinstance(k, bool) and 0 <= k < len(media)):
        return None
    return media[k] if isinstance(media[k], dict) else None


_HASHES = {}   # (path, size, mtime_ns) -> sha256: the list and detail pages ask for the same files again and again


def file_sha256(path: Path) -> str:
    st = path.stat()
    key = (str(path), st.st_size, st.st_mtime_ns)
    if key not in _HASHES:
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                digest.update(chunk)
        if len(_HASHES) >= 1000:
            _HASHES.clear()
        _HASHES[key] = digest.hexdigest()
    return _HASHES[key]


def picture_accepted(folder: Path, script: dict, seg: dict) -> bool:
    """Same rule as travel.unconfirmed_scenes (never imported, C-0001-2): the confirmation names the scene's
    current media file and its current bytes."""
    m, ok = scene_media(script, seg), seg.get("visual_ok")
    if not m or not isinstance(ok, dict):
        return False
    name = str(m.get("file") or "")
    return bool(ok.get("file") == name and SCENE_MEDIA.match(name) and (folder / name).is_file()
                and ok.get("sha256") == file_sha256(folder / name))


def has_checked_pictures(script: dict) -> bool:
    """False for folders made before DR-0015: they can be re-rendered but never approved."""
    return any("subject" in s for s in script.get("segments") or [])


def owner_of(segs: list, i: int) -> Optional[int]:
    """Scene whose picture scene i shows (written by travel.build_media), None when it has its own."""
    if segs[i].get("kind") in END_KINDS:
        return 0 if i else None
    j = segs[i].get("shares")
    ok = isinstance(j, int) and not isinstance(j, bool) and 0 <= j < len(segs) and j != i
    return j if ok and segs[j].get("shares") is None and segs[j].get("kind") not in END_KINDS else None


def accepted_media(folder: Path, script: dict) -> set:
    """media[] indexes a person accepted: one yes covers every scene showing that very file."""
    return {s["media"] for s in script.get("segments") or [] if picture_accepted(folder, script, s)}


def unconfirmed(folder: Path, script: dict) -> list:
    """Same rule as travel.unconfirmed_scenes (never imported, C-0001-2)."""
    segs = script.get("segments") or []
    yes = accepted_media(folder, script)
    out = []
    for n, s in enumerate(segs, 1):
        if s.get("media") in yes:
            continue
        j = owner_of(segs, n - 1)
        if j is not None and s.get("media") == segs[j].get("media"):
            continue   # listed under its owner
        out.append(n)
    return out


def _has_stock(folder: Path, seg: dict) -> bool:
    stock = seg.get("stock")
    media = stock.get("media") if isinstance(stock, dict) else None
    name = str(media.get("file") or "") if isinstance(media, dict) else ""
    return bool(SCENE_MEDIA.match(name) and (folder / name).is_file())


def _respelled(script: dict) -> list:
    out = []
    for r in script.get("respelled") or []:
        if isinstance(r, dict) and isinstance(r.get("scenes"), list):
            out.append({"word": _s(r.get("word"), 60), "say": _s(r.get("say"), 60),
                        "scenes": [n for n in r["scenes"] if isinstance(n, int)]})
    return out[:50]


def _claim(record) -> Optional[dict]:
    """Result of travel.check_claims shown to the operator (model text: the page escapes it)."""
    if not isinstance(record, dict) or record.get("status") not in ("flag", "unchecked", "kept"):
        return None
    problems = record.get("problems") if isinstance(record.get("problems"), list) else []
    return {"status": record["status"], "hash": _s(record.get("hash"), 64),
            "problems": [{"phrase": _s(p.get("phrase"), 200), "reason": _s(p.get("reason"), 300)}
                         for p in problems[:3] if isinstance(p, dict)]}


def claim_flags(script: dict) -> list:
    """Scene numbers / "caption" still flagged. An edit made on Studio drops the record, so none is out of date."""
    blocking = ("flag", "unchecked") if script.get("hook_style") == "answer_first" else ("flag",)   # DR-0023

    def flagged(record) -> bool:
        return isinstance(record, dict) and record.get("status") in blocking
    out = [n for n, s in enumerate(script.get("segments") or [], 1) if flagged(s.get("claim_check"))]
    return out + (["caption"] if flagged(script.get("caption_check")) else [])


def travel_detail(folder: Path, script: Optional[dict] = None) -> dict:
    """Extra fields merged into the Studio detail of a travel folder."""
    script = script if script is not None else _read_json(folder / "script.json")
    topic = _read_json(folder / "topic.json")
    langs = subtitle_langs(topic)
    facts, dropped, stale_ids, confirm_ids, stale_labels = _facts(folder, topic)
    segments = []
    all_segs = script.get("segments") or []
    yes = accepted_media(folder, script)
    doc_words = document_subjects(topic)
    for i, seg in enumerate(all_segs):
        ids = seg.get("fact_ids") if isinstance(seg.get("fact_ids"), list) else []
        segments.append({
            "index": i,
            "kind": seg.get("kind", "answer"),
            "speaker": seg.get("speaker", "narrator"),
            "line": seg.get("line", ""),
            "audio_line": seg.get("audio_line") or seg.get("line", ""),
            "text": seg.get("text", ""),
            "subs": _subs(seg, langs),
            "fact_ids": [_s(x, 40) for x in ids[:20]],
            "claim": _claim(seg.get("claim_check")),
            "image_url": None,   # filled by studio.py from media_file / the uploaded canh_N
            "media_file": _media_name(script, seg),
            "image_prompt": _s(seg.get("paste_prompt"), 900) if seg.get("ai_ok") is True else "",
            # None = folder made before DR-0015: no subject box, no upload
            "subject": ([_s(x, 60) for x in seg["subject"][:3]]
                        if isinstance(seg.get("subject"), list) else None),
            "ai_ok": seg.get("ai_ok") is True,
            "ai_first": seg.get("ai_first") is True,
            # the subject was changed after the last build: nothing is known about it until the next one
            "subject_pending": "ai_ok" in seg and seg["ai_ok"] is None,
            "media_flag": seg.get("media_flag") == "missing",
            "has_media": scene_media(script, seg) is not None,
            "ai_image": (scene_media(script, seg) or {}).get("provider") == "ai",
            "own_image": (scene_media(script, seg) or {}).get("provider") == "own",
            "document_warning": is_document_scene(seg, doc_words),
            "visual_ok": scene_media(script, seg) is not None and seg.get("media") in yes,
            "shares": owner_of(all_segs, i),
            "card": (scene_media(script, seg) or {}).get("provider") == "card",
            "card_text": _s(seg.get("card_text"), 120),
            "has_stock": _has_stock(folder, seg),   # removing an upload can bring a found picture back
        })
    ai_pillar = _snapshot(topic).get("pillar")
    return {
        "kind": "travel",
        "ai_pillar": bool(isinstance(ai_pillar, dict) and ai_pillar.get("ai_images")),
        "respelled": _respelled(script),
        "legacy_pictures": not has_checked_pictures(script),
        "claim_flags": claim_flags(script),
        "caption_claim": _claim(script.get("caption_check")),
        "unconfirmed": unconfirmed(folder, script) if has_checked_pictures(script) else [],
        "question": _s(topic.get("question")),
        "subtitle_langs": langs,
        "facts": facts,
        "facts_dropped": dropped,
        "stale_ids": stale_ids,
        "stale_labels": stale_labels,
        "confirm_ids": confirm_ids,
        "repo_root": str(REPO_ROOT),
        "credits": _credits(script),
        "segments": segments,
        "price": 0,
        "product_images": [],
    }


def apply_travel_edit(script: dict, topic: dict, edits: Optional[list]) -> bool:
    """Validate and apply per-scene edits (line, text, subs) in place. Returns True if a re-render is needed.
    Raises HTTPException(400) with a Vietnamese message on invalid input. Nothing is written here."""
    if edits is None:
        return False
    segments = script.get("segments") or []
    if len(edits) != len(segments):
        raise HTTPException(status_code=400, detail="Số cảnh không khớp, hãy tải lại trang")
    langs = subtitle_langs(topic)
    staged, cards, needs_render = [], [], False
    for i, (seg, new) in enumerate(zip(segments, edits)):
        n = i + 1
        line = re.sub(r"\s+", " ", new.line).strip()
        check_chars(line, f"Cảnh {n}: lời đọc")
        check_chars(new.text, f"Cảnh {n}: chữ trên màn hình")
        if not line:
            raise HTTPException(status_code=400, detail=f"Cảnh {n}: lời đọc không được để trống")
        if len(line) > MAX_LINE:
            raise HTTPException(status_code=400, detail=f"Cảnh {n}: lời đọc quá dài (tối đa {MAX_LINE} ký tự)")
        text = re.sub(r"\s+", " ", new.text or "").strip()
        max_words = MAX_TEXT_WORDS.get(seg.get("kind"), MAX_TEXT_WORDS["default"])
        if seg.get("kind") in ("bridge", "teaser") and len(line.split()) > MAX_BRIDGE_WORDS:
            raise HTTPException(status_code=400, detail=f"Cảnh {n}: câu chuyển hoặc câu hẹn tối đa {MAX_BRIDGE_WORDS} từ")
        if len(text.split()) > max_words:
            raise HTTPException(status_code=400, detail=f"Cảnh {n}: chữ trên màn hình tối đa {max_words} từ")
        new_subs = {}
        for lang, val in (getattr(new, "subs", None) or {}).items():
            if lang not in langs:
                raise HTTPException(status_code=400, detail=f"Cảnh {n}: không có phụ đề cho ngôn ngữ \"{_s(lang, 12)}\"")
            val = re.sub(r"\s+", " ", val or "").strip()
            check_chars(val, f"Cảnh {n}: phụ đề {lang.upper()}")
            if len(val) > MAX_SUB:
                raise HTTPException(status_code=400, detail=f"Cảnh {n}: phụ đề {lang.upper()} quá dài (tối đa {MAX_SUB} ký tự)")
            new_subs[lang] = val
        subject = None
        sent = getattr(new, "subject", None)
        if sent is not None and seg.get("kind") not in END_KINDS and isinstance(seg.get("subject"), list):
            sent = [" ".join(unicodedata.normalize("NFC", x).split()) for x in sent]
            sent = [x for x in sent if x]
            if sent != seg["subject"]:
                if not 1 <= len(sent) <= 3 or not all(len(x) <= 60 and SUBJECT_RE.match(x) for x in sent):
                    raise HTTPException(status_code=400, detail=f"Cảnh {n}: Chủ đề hình cần 1 đến 3 cụm tiếng Anh, "
                                        "cách nhau bằng dấu phẩy, mỗi cụm tối đa 3 từ (chỉ chữ, số, gạch nối)")
                subject = sent
        card = getattr(new, "card_text", None)
        if card is not None and seg.get("kind") == "answer":
            card = re.sub(r"\s+", " ", card).strip()
            check_chars(card, f"Cảnh {n}: chữ trên thẻ")
            if card != (seg.get("card_text") or ""):
                cards.append((seg, card))
        staged.append((seg, line, text, new_subs, subject))

    for seg, card in cards:   # travel.py checks the numbers again when it draws the card
        seg["card_text"] = card
        seg.pop("claim_check", None)   # new words: the next build reads them again
        needs_render = True
    for seg, line, text, new_subs, subject in staged:
        if subject is not None:
            seg["subject"] = subject
            seg["ai_ok"] = None   # no upload until travel.py has judged the new subject
            needs_render = True
        if line != seg.get("line") or text != (seg.get("text") or ""):
            seg.setdefault("audio_line", seg.get("line", ""))
            if seg is segments[0] and line != seg.get("line"):
                script["hook"] = line  # script.hook is a copy of the first line (check_script validates it)
            seg["line"], seg["text"] = line, text
            seg.pop("claim_check", None)
            needs_render = True
        if new_subs:
            cur = seg.get("subs") if isinstance(seg.get("subs"), dict) else {}
            merged = {**cur, **new_subs}
            if merged != cur:
                seg["subs"] = merged
                seg.pop("claim_check", None)
                needs_render = True
    return needs_render


# ---------------- "new question" form (DR-0028): check, then hand demo.py a one-row CSV ----------------
CODE = re.compile(r"^[a-z0-9-]{1,16}$")   # travel.CODE_RE
HOOK_STYLES = ("", "question", "answer_first")   # C-0023-3
CSV_KEEP_DAYS = 7


def _profiles() -> Path:
    return Path(os.environ.get("TRAVEL_PROFILE_DIR") or REPO_ROOT / "content" / "travel")


def _codes(kind: str) -> list:
    return sorted(p.stem for p in (_profiles() / kind).glob("*.json") if CODE.match(p.stem))


def _sources(destination: str) -> list:
    """[{domain, auto_fetch}] of one destination profile, in file order (travel.match_source takes the first)."""
    data = _read_json(_profiles() / "destinations" / f"{destination}.json")
    out = []
    for src in (data.get("sources") if isinstance(data, dict) else None) or []:
        if isinstance(src, dict) and isinstance(src.get("domain"), str):
            out.append({"domain": src["domain"].lower(), "auto_fetch": src.get("auto_fetch") is not False})
    return out


def _pillars() -> dict:
    data = _read_json(_profiles() / "pillars.json")
    pillars = data.get("pillars") if isinstance(data, dict) else None
    return {k: v for k, v in pillars.items() if isinstance(v, dict)} if isinstance(pillars, dict) else {}


def _name(data: dict) -> str:
    name = data.get("name")
    return _s(name.get("vi")) if isinstance(name, dict) else ""


def travel_options() -> dict:
    """Choices of the form, read from content/travel/. A broken file is left out and named in warnings."""
    warnings = []

    def load(path: Path) -> dict:
        data = _read_json(path)
        if not isinstance(data, dict) or not data:
            warnings.append(f"File {path.name} bị hỏng hoặc thiếu nên mục này không hiện.")
            return {}
        return data

    def codes(kind: str) -> list:
        return [c for c in _codes(kind) if load(_profiles() / kind / f"{c}.json")]

    destinations = [{"code": c, "name": _name(_read_json(_profiles() / "destinations" / f"{c}.json")) or c}
                    for c in codes("destinations")]
    load(_profiles() / "pillars.json")
    defaults = load(_profiles() / "defaults.json")
    return {
        "destinations": destinations,
        "audiences": [{"code": c} for c in codes("audiences")],
        "pillars": [{"code": k, "name": _name(v) or k, "examples": _s(v.get("examples"))} for k, v in _pillars().items()],
        "series": [{"code": c} for c in codes("series")],
        "defaults": {"destination": os.environ.get("TRAVEL_DESTINATION") or defaults.get("destination", ""),
                     "audience": os.environ.get("TRAVEL_AUDIENCE") or defaults.get("audience", "")},
        "sources": {d["code"]: _sources(d["code"]) for d in destinations},
        "warnings": warnings,
    }


def check_create_input(fields: dict) -> dict:
    """Form fields → one CSV row, or HTTP 400. No network, no Groq (C-0028-2); travel.py checks again."""
    def bad(msg: str):
        raise HTTPException(status_code=400, detail=msg)

    v = {k: str(x or "").replace("\r\n", "\n").replace("\r", "\n").strip() for k, x in fields.items()}
    question = v.get("question", "")
    if not 10 <= len(question) <= 200 or len(question.splitlines()) != 1:
        bad("Câu hỏi cần dài 10 đến 200 ký tự, viết trên một dòng.")
    opts = travel_options()
    for key, label in (("destination", "Điểm đến"), ("audience", "Người xem")):
        v[key] = v.get(key) or opts["defaults"][key]
        if v[key] not in [x["code"] for x in opts[key + "s"]]:
            bad(f"{label} không hợp lệ.")
    if v.get("pillar", "") not in _pillars():
        bad("Hãy chọn một nhóm chủ đề.")
    if v.get("series") and v["series"] not in [x["code"] for x in opts["series"]]:
        bad("Loạt video không hợp lệ.")
    if v.get("hook_style", "") not in HOOK_STYLES:
        bad("Cách mở đầu không hợp lệ.")
    if len(v.get("notes", "")) > 1000:
        bad("Ghi chú cho AI dài quá 1000 ký tự.")

    sources = opts["sources"][v["destination"]]
    domains = [s["domain"] for s in sources]
    place = next(x["name"] for x in opts["destinations"] if x["code"] == v["destination"])

    def source_of(url: str) -> dict:
        if not _host_ok(url, domains):
            bad(f"Link {url[:200]} không nằm trong danh sách nguồn tin cậy cho {place}. "
                "Hãy dùng trang chính thức (ví dụ trang của cơ quan nhà nước).")
        host = urlsplit(url).hostname.lower()
        return next(s for s in sources if host == s["domain"] or host.endswith("." + s["domain"]))

    urls = [u.strip() for u in v.get("source_urls", "").split("\n") if u.strip()]
    if len(urls) > 5 or any(len(u) > 500 for u in urls):
        bad("Tối đa 5 link nguồn, mỗi link tối đa 500 ký tự.")
    for url in urls:
        src = source_of(url)
        if not src["auto_fetch"]:
            bad(f"Trang {src['domain']} chặn máy tải tự động. Mở trang bằng trình duyệt, chép câu cần dùng vào ô "
                "Thông tin tự chép theo mẫu: câu tóm tắt | câu chép nguyên văn | link.")
    v["source_urls"] = "\n".join(urls)

    manual = v.get("facts_manual", "")
    if len(manual) > 2000:
        bad("Thông tin tự chép dài quá 2000 ký tự.")
    facts = 0
    for n, line in enumerate(manual.splitlines(), 1):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3 or not parts[0] or len(parts[1]) < 10:
            bad(f"Thông tin tự chép, dòng {n} chưa đúng mẫu: câu tóm tắt | câu chép nguyên văn "
                "(ít nhất 10 ký tự) | link.")
        source_of(parts[2])
        facts += 1
    if not urls and not facts:
        bad("Cần ít nhất một link nguồn chính thức hoặc một dòng thông tin tự chép. Máy không tự tìm nguồn.")
    return v


def write_create_csv(folder: Path, row: dict) -> Path:
    """A new file for every click (C-0028-3): a later request cannot change the input of a running job."""
    from product_sources import TRAVEL_SHEET_COLUMNS   # root module; studio.py puts the root on sys.path

    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("travel-input-*.csv"):
        try:
            if time.time() - old.stat().st_mtime > CSV_KEEP_DAYS * 86400:
                old.unlink()
        except OSError:
            pass   # another request removed it first
    fd, path = tempfile.mkstemp(prefix=f"travel-input-{datetime.now():%Y%m%d_%H%M%S}-", suffix=".csv", dir=folder)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, TRAVEL_SHEET_COLUMNS)
        out.writeheader()
        out.writerow({k: row.get(k, "") for k in TRAVEL_SHEET_COLUMNS})   # no "status" field: stays empty
    return Path(path)
