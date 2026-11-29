"""
Move the video folders of the old storage/videos/ into VIDEO_ROOT/<product|sport|travel>/ (issue #51).

  python3 scripts/migrate_video_root.py          # dry run: print what would move where
  python3 scripts/migrate_video_root.py --yes    # move

Kind of each folder: video_paths.kind_of (topic.json -> travel; series_id or product kind "topic" ->
sport; everything else, including folders of unknown kind -> product). A folder whose target
already exists is skipped (never overwritten). Run it when no Studio job or demo.py is running.
Moves within the same disk are a rename; across disks shutil.move copies then deletes.
"""
import argparse
import shutil
import sys
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE_ROOT))
import video_paths  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Move storage/videos/* into VIDEO_ROOT/<kind>/ (issue #51)")
    ap.add_argument("--yes", action="store_true", help="really move (default: dry run)")
    ap.add_argument("--source", help="old folder (default: storage/videos of the main repo)")
    args = ap.parse_args()

    src = Path(args.source).expanduser().resolve() if args.source else video_paths.legacy_dirs()[-1]
    if not src.is_dir():
        print(f"Nothing to move: {src} does not exist")
        return 0
    folders = sorted(p for p in src.iterdir() if p.is_dir() and not p.name.startswith("."))
    print(f"{'move' if args.yes else 'would move'} {len(folders)} folder(s) from {src} to {video_paths.video_root()}")
    moved = skipped = 0
    for f in folders:
        kind = video_paths.kind_of(f)
        dest = video_paths.base_dir(kind) / f.name
        if dest.exists():
            print(f"  skip  {f.name}: {dest} already exists")
            skipped += 1
            continue
        print(f"  {kind:<8} {f.name}")
        if args.yes:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(dest))
            moved += 1
    if args.yes:
        print(f"moved {moved}, skipped {skipped}")
    else:
        print("dry run: nothing moved (add --yes)")
    return 1 if skipped and args.yes else 0


if __name__ == "__main__":
    sys.exit(main())
