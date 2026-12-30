r"""
Import a ZIP archive of upgraded wallpapers (JPG/PNG/WEBP) into worlds/<world>/assets/,
fitting each cleanly to 1920x1080 PNG and syncing browser_theme/images/ntp_background.png.

Expected filenames inside the ZIP (any subset works, case-insensitive, any folder depth):
  - berserk_wallpaper.* / berserk_lockscreen.*
  - winter_wallpaper.* / winter_lockscreen.*
  - doom_wallpaper.* / doom_lockscreen.*
  - daredevil_wallpaper.* / daredevil_lockscreen.*
  - tva_wallpaper.* / tva_lockscreen.*
  - onepiece_wallpaper.* / onepiece_lockscreen.*
  - inscryption_wallpaper.* / inscryption_lockscreen.*

Usage:
  python engine\import_wallpapers_zip.py "C:\path\to\wallpapers.zip"
"""

import io
import sys
import zipfile
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"

WORLDS = ("berserk", "winter", "doom", "daredevil", "tva", "onepiece", "inscryption", "sekiro", "eldenring")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def match_target(filename: str):
    stem = Path(filename).stem.lower().replace("-", "_").replace(" ", "_")
    for w in WORLDS:
        if w in stem:
            if "lock" in stem:
                return w, "lockscreen"
            if "wall" in stem or "desktop" in stem or "bg" in stem or stem == w:
                return w, "wallpaper"
    return None, None


def import_zip(zip_path: Path) -> list[str]:
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise RuntimeError("Pillow is required to convert/resize imported images. Run: pip install pillow")

    if not zip_path.exists():
        raise FileNotFoundError(f"ZIP file not found: {zip_path}")

    updated = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            ext = Path(info.filename).suffix.lower()
            if ext not in IMAGE_EXTS:
                continue
            world, kind = match_target(info.filename)
            if not world:
                continue

            raw = zf.read(info)
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im = ImageOps.fit(im, (1920, 1080), Image.Resampling.LANCZOS)

            dst = WORLDS_DIR / world / "assets" / f"{world}_{kind}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst, "PNG", optimize=True)

            if kind == "wallpaper":
                ntp = WORLDS_DIR / world / "browser_theme" / "images" / "ntp_background.png"
                if not ntp.exists():
                    ntp.parent.mkdir(parents=True, exist_ok=True)
                    im.save(ntp, "PNG")
                thumb = WORLDS_DIR / world / "assets" / "thumb.png"
                im.resize((200, 102), Image.Resampling.LANCZOS).save(thumb, "PNG", optimize=True)

            updated.append(f"{world}_{kind}.png")
            print(f"Imported {info.filename} -> worlds/{world}/assets/{world}_{kind}.png (1920x1080)")

    return updated


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python import_wallpapers_zip.py <path_to_zip>")
        sys.exit(1)
    res = import_zip(Path(sys.argv[1]))
    print(f"Total imported: {len(res)}")
