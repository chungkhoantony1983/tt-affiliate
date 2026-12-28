"""
Where rendered video folders live (issue #51).

  VIDEO_ROOT (default ~/Documents/tiktok_video)
    product/  product review videos (product.json; also anything not travel / sport)
    sport/    exercise videos (script.json has series_id) and Studio "topic" videos (kind: topic)
    travel/   Vietnam travel videos (topic.json)

Every place that creates, lists or finds a video folder goes through this module: demo.py (new
videos), the Studio and creator APIs (listing), scripts/ (is this a real folder or a copy?).
`storage/videos/` of the repo is the old location: still listed and found (read-only fallback) so
nothing disappears before scripts/migrate_video_root.py moved it, but never written to by default.
An explicit `demo.py --output-dir DIR` still writes exactly into DIR (tests, sandbox copies).
"""
import json
import os
from pathlib import Path

KINDS = ("product", "sport", "travel")
DEFAULT_ROOT = "~/Documents/tiktok_video"
REPO_ROOT = Path(__file__).resolve().parent


def _env_file_value(key: str):
    """KEY from .env of this checkout, else of the main repo: the Studio service and the CapCut MCP do
    not load .env into os.environ, so a VIDEO_ROOT set there must still be seen by every caller."""
    for root in [REPO_ROOT] + [p.parent.parent for p in legacy_dirs()[1:]]:
        try:
            for line in (root / ".env").read_text(encoding="utf-8").splitlines():
                k, sep, v = line.strip().partition("=")
                if sep and k.strip() == key and not k.strip().startswith("#"):
                    return v.split(" #", 1)[0].strip().strip('"').strip("'") or None
        except OSError:
            continue
    return None


def video_root() -> Path:
    """VIDEO_ROOT from the environment, else from .env, else ~/Documents/tiktok_video."""
    raw = os.environ.get("VIDEO_ROOT") or _env_file_value("VIDEO_ROOT") or DEFAULT_ROOT
    return Path(raw).expanduser().resolve()


def base_dir(kind: str) -> Path:
    """Parent folder for a new video of this kind (created on demand by the caller)."""
    if kind not in KINDS:
        raise ValueError(f"unknown video kind {kind!r} (expected one of {', '.join(KINDS)})")
    return video_root() / kind


def legacy_dirs() -> list:
    """storage/videos/ of this checkout and of the main repo (a worktree shares the main repo's videos)."""
    out = [REPO_ROOT / "storage" / "videos"]
    common = REPO_ROOT / ".git"
    if common.is_file():   # worktree: .git is a file "gitdir: <main>/.git/worktrees/<name>"
        try:
            gitdir = Path(common.read_text(encoding="utf-8").split(":", 1)[1].strip())
            main = gitdir.parent.parent.parent
            out.append(main / "storage" / "videos")
        except (OSError, IndexError):
            pass
    seen, res = set(), []
    for p in out:
        r = p.resolve()
        if r not in seen:
            seen.add(r)
            res.append(r)
    return res


def all_bases(include_legacy: bool = True) -> list:
    """Every folder whose direct children are video folders: the 3 kind folders, then the old ones."""
    bases = [base_dir(k) for k in KINDS]
    return bases + ([p for p in legacy_dirs() if p not in bases] if include_legacy else [])


def video_dirs(include_legacy: bool = True) -> list:
    """Every video folder (any child dir of a base), newest name first across all bases. A name is
    listed once: the first base wins (kind folders before the old storage/videos/), as in find()."""
    dirs = {}
    for base in all_bases(include_legacy):
        if base.is_dir():
            for p in base.iterdir():
                # no symlinks: a served folder must not point outside the video root
                if p.is_dir() and not p.is_symlink() and not p.name.startswith("."):
                    dirs.setdefault(p.name, p)
    return sorted(dirs.values(), key=lambda p: p.name, reverse=True)


def find(name: str):
    """Video folder by its folder name (Studio / app.html use names, not paths); None when absent."""
    if not name or "/" in name or "\\" in name or name in (".", ".."):
        return None
    for base in all_bases():
        p = base / name
        if p.is_dir() and not p.is_symlink():
            return p
    return None


def is_video_base(path: Path) -> bool:
    """True when path is one of the bases (the folder that holds real video folders)."""
    return Path(path).resolve() in all_bases()


def in_video_tree(path: Path) -> bool:
    """True when path is a base or inside one (results must never be written there)."""
    p = Path(path).resolve()
    return any(p == b or b in p.parents for b in all_bases())


def kind_of(folder: Path) -> str:
    """Kind of an existing folder, from the files demo.py / travel.py / exercise.py write."""
    folder = Path(folder)
    if (folder / "topic.json").is_file():
        return "travel"
    if (folder / "product.json").is_file():
        try:
            product = json.loads((folder / "product.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            product = {}
        return "sport" if product.get("kind") == "topic" else "product"
    try:
        script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        script = {}
    return "sport" if script.get("series_id") else "product"


def resolve_arg(value: str) -> Path:
    """A folder argument as given, or, when that path does not exist, the video folder with the same
    name in any base (old `storage/videos/<name>` paths and bare names keep working after the move)."""
    p = Path(value).expanduser()
    if p.exists():
        return p.resolve()
    found = find(p.name)
    return found.resolve() if found else p.resolve()


# --- Approved-video record (DR-0026): small text files kept after the Drive upload deletes the folder ---
APPROVED_DIR = "_approved"   # under VIDEO_ROOT, outside every base scanned by video_dirs() (C-0026-4)
ARCHIVE_FILES = ("script.json", "post.txt", "product.json", "topic.json", "facts.json", "credits.txt",
                 "_buffer.json")  # C-0026-2; _buffer.json: DR-0037


def approved_root() -> Path:
    return video_root() / APPROVED_DIR


def archive_approved(folder: Path, drive_link: str) -> bool:
    """Write VIDEO_ROOT/_approved/<name>/ (whitelisted text files + approved.json). True when complete;
    False on any error, with no partial folder left. The caller deletes the video folder only on True (C-0026-1)."""
    import shutil
    from datetime import datetime
    folder = Path(folder)
    root = approved_root()
    tmp = root / f".tmp_{folder.name}"
    try:
        root.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        for name in ARCHIVE_FILES:
            if (folder / name).is_file():
                shutil.copy2(folder / name, tmp / name)
        (tmp / "approved.json").write_text(json.dumps(
            {"drive_link": str(drive_link), "approved_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
             "kind": kind_of(folder)}, ensure_ascii=False, indent=2), encoding="utf-8")
        dest = root / folder.name
        if dest.is_dir() and not dest.is_symlink():
            shutil.rmtree(dest)
        os.replace(tmp, dest)
        return True
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        return False


def archived_dirs() -> list:
    """Archived records (folders holding approved.json), newest name first."""
    root = approved_root()
    if not root.is_dir():
        return []
    return sorted((p for p in root.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")
                   and (p / "approved.json").is_file()), key=lambda p: p.name, reverse=True)


def find_archived(name: str):
    """Archived record by folder name; None for odd names, symlinks or a missing approved.json."""
    if not name or "/" in name or "\\" in name or name.startswith(".") or name in (".", ".."):
        return None
    p = approved_root() / name
    return p if p.is_dir() and not p.is_symlink() and (p / "approved.json").is_file() else None


if __name__ == "__main__":   # self-check, no network: python video_paths.py
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        os.environ["VIDEO_ROOT"] = t
        src = Path(t) / "product" / "20260101_000000_x"
        src.mkdir(parents=True)
        for n in ("script.json", "post.txt", "product.json", "video.mp4", "audio_0.mp3"):
            (src / n).write_text("{}")
        assert archive_approved(src, "https://drive.google.com/x")
        got = sorted(p.name for p in find_archived(src.name).iterdir())
        assert got == ["approved.json", "post.txt", "product.json", "script.json"], got
        assert json.loads((find_archived(src.name) / "approved.json").read_text())["kind"] == "product"
        assert archive_approved(src, "l2") and len(archived_dirs()) == 1   # re-approve replaces
        assert find_archived("../x") is None and find_archived(".tmp_a") is None
        shutil.rmtree(approved_root())
        approved_root().write_text("x")   # root is a file: write must fail cleanly
        assert archive_approved(src, "l") is False
    print("video_paths self-check OK")
