"""Self-check issue #145: staging images are copied to anh_sp_N and staging is cleared (no network)."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image
import demo

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    st = t / "repo" / "storage" / "studio-logs" / "staging"
    st.mkdir(parents=True)
    Image.new("RGB", (8, 8)).save(st / "anh_sp_1.jpg")
    os.environ["STUDIO_STAGING_DIR"] = str(st)
    out = t / "video_root" / "product" / "x"
    out.mkdir(parents=True)
    p = {"images": ["anh_sp_1.jpg"]}
    demo._materialize_product_images(p, out)
    assert p["images"] == ["anh_sp_1.jpg"] and (out / "anh_sp_1.jpg").is_file(), p
    demo._clear_staging(out.parent)
    assert not list(st.iterdir())
print("OK")
