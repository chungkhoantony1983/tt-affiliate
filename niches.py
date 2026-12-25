"""Niche script templates + seasonal angle for product videos (DR-0032, capability script-gen).

Reads content/niches/<id>.json and content/seasons.json. stdlib + layout_rules only: no network, no AI, no backend import.
A broken file is skipped with "[NICHE_SKIPPED] <file>: <reason>" (C-0032-3), never raises.

  load(content_dir=None)            -> {"niches": {id: niche}, "seasons": [season], "warnings": [str]}
  match(category, name, loaded)     -> niche id or None   (suggestion only)
  season_for(today, loaded)         -> season id
  resolve(sel, loaded)              -> (snapshot, scenes) | None  (None = id missing/invalid)
  check_selection(sel, loaded)      -> Vietnamese error string or ""
  prompt_block(snapshot, segments)  -> text added to the scenes prompt
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

import layout_rules

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ID_RE = re.compile(r"^[a-z0-9_]{1,40}$")
SHOT_TAGS = {"mo_hop", "cam_tay", "mac_dung", "can_chat_lieu", "diem_chua_ung", "khac"}   # shared with DR-0029
MAX_SHOT = 120


def _plain(text) -> str:
    text = unicodedata.normalize("NFD", str(text or "").lower()).replace("đ", "d")
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def _has_phrase(text: str, phrase: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text) is not None


def _skip(warnings: list, name: str, why) -> None:
    msg = f"{name}: {why}"
    warnings.append(msg)
    print(f"[NICHE_SKIPPED] {msg}", file=sys.stderr)


def _strs(v, limit=300, maxn=20):
    ok = isinstance(v, list) and len(v) <= maxn and all(isinstance(x, str) and 0 < len(x) <= limit for x in v)
    return v if ok else None


def _check_type(t, label: str):
    """Return (clean type, None) or (None, reason)."""
    if not isinstance(t, dict) or not ID_RE.match(str(t.get("id") or "")):
        return None, f"{label}: id sai"
    name = str(t.get("name") or "").strip()
    scenes = t.get("scenes")
    if not name or not isinstance(scenes, list):
        return None, f"{label}: thiếu name/scenes"
    clean = []
    for s in scenes:
        if not isinstance(s, dict) or not isinstance(s.get("brief"), str):
            return None, f"{label}: cảnh sai kiểu"
        shot, tag, sec = s.get("shot"), s.get("shot_tag"), s.get("seconds")
        if shot is not None and (not isinstance(shot, str) or len(shot) > MAX_SHOT):
            return None, f"{label}: shot quá {MAX_SHOT} ký tự"
        if tag is not None and tag not in SHOT_TAGS:
            return None, f"{label}: shot_tag lạ"
        if sec is not None and not (isinstance(sec, (int, float)) and 0 < sec <= 30):
            return None, f"{label}: seconds sai"
        c = {"kind": s.get("kind"), "brief": s["brief"].strip()}
        for k, v in (("shot", shot), ("shot_tag", tag), ("seconds", sec)):
            if v is not None:
                c[k] = v
        clean.append(c)
    probe = [dict(c, sid=f"s{i + 1}") for i, c in enumerate(clean)]
    errors = layout_rules.check_layout(probe, kind="product", style="simple")
    if errors:
        return None, f"{label}: {errors[0]}"
    return {"id": t["id"], "name": name, "scenes": clean}, None


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_seasons(path: Path, warnings: list) -> list:
    fallback = [{"id": "thuong_ngay", "name": "Thường ngày", "window": None, "hook": "", "reason": "", "cta": "", "rules": []}]
    try:
        raw = _read(path)["seasons"]
        out = []
        for s in raw:
            if not ID_RE.match(str(s.get("id") or "")) or not str(s.get("name") or "").strip():
                raise ValueError("mùa thiếu id/name")
            rules = _strs(s.get("rules", []))
            if rules is None:
                raise ValueError("rules sai kiểu")
            out.append({"id": s["id"], "name": s["name"].strip(), "window": s.get("window"),
                        "hook": str(s.get("hook") or ""), "reason": str(s.get("reason") or ""),
                        "cta": str(s.get("cta") or ""), "rules": rules})
        if not any(s["id"] == "thuong_ngay" for s in out):
            out += fallback
        return out
    except Exception as e:   # missing / broken seasons.json -> only "thuong_ngay"
        _skip(warnings, path.name, e)
        return fallback


def load(content_dir=None) -> dict:
    base = Path(content_dir) if content_dir else CONTENT
    warnings: list = []
    niches: dict = {}
    nd = base / "niches"
    files = sorted(p for p in nd.glob("*.json") if p.is_file() and not p.is_symlink()) if nd.is_dir() else []
    for p in files:
        try:
            raw = _read(p)
            if raw.get("id") != p.stem or not ID_RE.match(p.stem):
                raise ValueError("id không khớp tên file")
            name = str(raw.get("name") or "").strip()
            kw, ex = _strs(raw.get("keywords", []), 60, 40), _strs(raw.get("exclude_keywords", []), 60, 40)
            rules = _strs(raw.get("claim_rules", []))
            if not name or kw is None or ex is None or rules is None or raw.get("persona") not in (None, "nam_bac", "nu_nam"):
                raise ValueError("thiếu hoặc sai trường name/keywords/claim_rules/persona")
            types = []
            for t in raw.get("script_types") or []:
                clean, why = _check_type(t, f"kiểu {t.get('id') if isinstance(t, dict) else '?'}")
                if why:
                    _skip(warnings, p.name, why)
                elif all(clean["id"] != x["id"] for x in types):
                    types.append(clean)
            if not types:
                raise ValueError("không còn kiểu kịch bản hợp lệ")
            niches[p.stem] = {"id": p.stem, "name": name, "keywords": kw, "exclude_keywords": ex,
                              "persona": raw.get("persona"), "claim_rules": rules,
                              "cta": str(raw.get("cta") or ""), "script_types": types}
        except Exception as e:
            _skip(warnings, p.name, e)
    return {"niches": niches, "seasons": _load_seasons(base / "seasons.json", warnings), "warnings": warnings}


def match(category, name, loaded=None):
    """First niche (by id) whose keyword hits the category, then the name; excluded words veto it."""
    loaded = loaded or load()
    for field in (category, name):
        text = _plain(field)
        if not text:
            continue
        for nid, n in sorted(loaded["niches"].items()):
            if any(_has_phrase(text, k) for k in n["exclude_keywords"]):
                continue
            if any(_has_phrase(text, k) for k in n["keywords"]):
                return nid
    return None


def _in_window(w, today: date) -> bool:
    if not isinstance(w, dict):
        return False
    try:
        md = (today.month, today.day)
        a = tuple(int(x) for x in w["from"].split("-"))
        if "to" in w:
            b = tuple(int(x) for x in w["to"].split("-"))
            return (a <= md <= b) if a <= b else (md >= a or md <= b)
        d = (w.get("dates") or {}).get(str(today.year))
        if not d:
            return False   # no verified Tet date -> never auto-suggested (R-3)
        end = date.fromisoformat(d) + timedelta(days=int(w["tet_days"]) - 1)
        return date(today.year, a[0], a[1]) <= today <= end
    except (KeyError, ValueError, TypeError):
        return False


def season_for(today=None, loaded=None) -> str:
    today, loaded = today or date.today(), loaded or load()
    for s in loaded["seasons"]:
        if _in_window(s["window"], today):
            return s["id"]
    return "thuong_ngay"


def check_selection(sel, loaded=None) -> str:
    """Vietnamese error for POST /create, "" when valid (C-0032-4: ids only)."""
    loaded = loaded or load()
    if not isinstance(sel, dict):
        return "Lựa chọn ngách không đúng."
    nid, tid, sid = (str(sel.get(k) or "") for k in ("id", "script_type", "season"))
    n = loaded["niches"].get(nid) if ID_RE.match(nid) else None
    if not n:
        return "Ngách này không còn trong danh sách. Hãy tải lại trang rồi chọn lại."
    if not any(t["id"] == tid for t in n["script_types"]):
        return "Kiểu kịch bản này không thuộc ngách đã chọn."
    if not any(s["id"] == sid for s in loaded["seasons"]):
        return "Góc mùa không đúng."
    return ""


def resolve(sel, loaded=None):
    """(snapshot for product.json, scenes) or None when the selection is not valid (now)."""
    loaded = loaded or load()
    if check_selection(sel, loaded):
        return None
    n = loaded["niches"][sel["id"]]
    t = next(x for x in n["script_types"] if x["id"] == sel["script_type"])
    s = next(x for x in loaded["seasons"] if x["id"] == sel["season"])
    snap = {"id": n["id"], "name": n["name"], "script_type": t["id"], "script_type_name": t["name"],
            "season": s["id"], "season_name": s["name"], "claim_rules": list(n["claim_rules"]),
            "season_rules": list(s["rules"]), "season_angle": {"hook": s["hook"], "reason": s["reason"], "cta": s["cta"] or n["cta"]}}
    if n["persona"]:
        snap["persona"] = n["persona"]
    return snap, [dict(x) for x in t["scenes"]]


def prompt_block(snap: dict, segments: list) -> str:
    """Repo data (not user text), so not fenced in <<< >>>. Built only from the snapshot in product.json (D-6)."""
    lines = ["", f"NGÁCH: {snap['name']}; kiểu kịch bản: {snap['script_type_name']}; góc mùa: {snap['season_name']}."]
    if snap.get("claim_rules"):
        lines.append("Luật cấm của ngách (bắt buộc):")
        lines += [f"- {r}" for r in snap["claim_rules"]]
    if snap.get("season_rules"):
        lines.append("Luật góc mùa (bắt buộc):")
        lines += [f"- {r}" for r in snap["season_rules"]]
    a = snap.get("season_angle") or {}
    if a.get("hook"):
        lines.append(f"Góc mùa cho cảnh mở đầu: {a['hook']} {a.get('reason', '')}".rstrip())
    if a.get("cta"):
        lines.append(f"Gợi ý kêu gọi cuối: {a['cta']}")
    secs = [f"{s['sid']}≈{s['seconds']}s" for s in segments if s.get("seconds")]
    if secs:
        lines.append("Độ dài lời đọc gợi ý: " + ", ".join(secs) + ".")
    return "\n".join(lines)


def _selftest() -> None:
    import tempfile
    d = load()
    assert not d["warnings"], d["warnings"]
    assert len(d["niches"]) == 5 and all(len(n["script_types"]) == 4 for n in d["niches"].values())
    assert any("Thực phẩm chức năng" in r for r in d["niches"]["do_an_uong"]["claim_rules"])
    ss = {s["id"]: s for s in d["seasons"]}
    td = [None] * 4
    for i, dt in enumerate([date(2026, 12, 9), date(2026, 12, 10), date(2027, 1, 1), date(2027, 1, 2)]):
        td[i] = season_for(dt, d)
    assert td == ["thuong_ngay", "tet_duong", "tet_duong", "thuong_ngay"], td
    ss["tet_am"]["window"]["dates"]["2027"] = "2027-02-06"   # window arithmetic only, the shipped file stays null
    assert season_for(date(2027, 2, 10), d) == "tet_am" and season_for(date(2027, 2, 11), d) == "thuong_ngay"
    ss["tet_am"]["window"]["dates"]["2027"] = None
    for cat, name, want in [("", "Tai nghe bluetooth", "cong_nghe"), ("", "Trà ô long", "do_an_uong"), ("", "Áo khoác", "thoi_trang"),
                            ("", "xem phim", None), ("", "", None), ("", "Viên uống thực phẩm chức năng", None),
                            ("Nhà cửa", "Cây lau nhà", "gia_dung")]:
        assert match(cat, name, d) == want, (cat, name, match(cat, name, d))
    sel = {"id": "gia_dung", "script_type": "don_nha_tet", "season": "tet_duong"}
    snap, scenes = resolve(sel, d)
    assert len(scenes) == 5 and scenes[-1]["kind"] == "cta" and snap["claim_rules"]
    for bad in ({"id": "../x", "script_type": "a", "season": "b"}, {"id": "gia_dung", "script_type": "zz", "season": "tet_duong"},
                {"id": "gia_dung", "script_type": "mo_hop", "season": "zz"}, None):
        assert check_selection(bad, d) and resolve(bad, d) is None
    with tempfile.TemporaryDirectory() as t:     # D-7: broken inputs skipped, others kept
        (Path(t) / "niches").mkdir()
        good = json.loads((CONTENT / "niches" / "gia_dung.json").read_text(encoding="utf-8"))
        (Path(t) / "niches" / "gia_dung.json").write_text(json.dumps(good), encoding="utf-8")
        (Path(t) / "niches" / "hong.json").write_text("{not json", encoding="utf-8")
        bad_t = dict(good, id="xau", script_types=[
            {"id": "a", "name": "A", "scenes": [{"kind": "product", "brief": "x"}, {"kind": "product", "brief": "y"}]},
            {"id": "b", "name": "B", "scenes": [{"kind": "story", "brief": "x"}, {"kind": "cta", "brief": "y"}]},
            {"id": "c", "name": "C", "scenes": [{"kind": "product", "brief": "x" * 201}, {"kind": "cta", "brief": "y"}]},
            {"id": "d", "name": "D", "scenes": [{"kind": "product", "brief": "x"}] * 12 + [{"kind": "cta", "brief": "y"}]}])
        (Path(t) / "niches" / "xau.json").write_text(json.dumps(bad_t), encoding="utf-8")
        r = load(t)
        assert list(r["niches"]) == ["gia_dung"] and len(r["warnings"]) >= 6, r["warnings"]
        assert [s["id"] for s in r["seasons"]] == ["thuong_ngay"]     # no seasons.json
    print("niches selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(json.dumps({k: (list(v) if k == "niches" else v) for k, v in load().items()}, ensure_ascii=False, indent=1))
