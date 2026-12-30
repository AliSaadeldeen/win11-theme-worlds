r"""
Apply 'berserk', apply 'winter', or 'restore' your backed-up Windows Default cursors.
Usage:
  python cursor_manager.py berserk
  python cursor_manager.py winter
  python cursor_manager.py restore
"""

import ctypes
import json
import sys
import winreg
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
BACKUPS_DIR = ENGINE_DIR / "backups"
BACKUP_FILE = BACKUPS_DIR / "backup_default_cursors.json"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"

REG_CURSORS_PATH = r"Control Panel\Cursors"
REG_SCHEMES_PATH = r"Control Panel\Cursors\Schemes"

ROLE_MAP = {
    "Arrow": "normal.cur",
    "Help": "help.cur",
    "AppStarting": "working.ani",
    "Wait": "busy.ani",
    "Crosshair": "cross.cur",
    "IBeam": "beam.cur",
    "NWPen": "pen.cur",
    "No": "no.cur",
    "SizeNS": "ns.cur",
    "SizeWE": "ew.cur",
    "SizeNWSE": "nwse.cur",
    "SizeNESW": "nesw.cur",
    "SizeAll": "move.cur",
    "UpArrow": "up.cur",
    "Hand": "link.ani",
}

SCHEME_ORDER = [
    "Arrow", "Help", "AppStarting", "Wait", "Crosshair",
    "IBeam", "NWPen", "No", "SizeNS", "SizeWE",
    "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow", "Hand",
]

SCHEME_LABELS = {
    "berserk": "Berserk Brand",
    "winter": "Winter Frost",
    "doom": "Doom Latveria",
    "daredevil": "Daredevil Radar",
    "tva": "TVA Sacred Timeline",
    "onepiece": "One Piece Nika Dawn",
    "inscryption": "Inscryption Cabin Noir",
    "sekiro": "Sekiro Ashina Sakura",
    "eldenring": "Elden Ring Siofra Grace",
}

SPI_SETCURSORS = 0x0057
SPIF_SENDCHANGE = 0x02


def refresh_windows_cursors():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    ok = user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, SPIF_SENDCHANGE)
    if not ok:
        err = ctypes.get_last_error()
        raise RuntimeError(f"SystemParametersInfoW(SPI_SETCURSORS) failed (err={err}).")


def backup_current_scheme(force: bool = False):
    if BACKUP_FILE.exists() and not force:
        return
    data = {"scheme_name": "Windows Default", "scheme_source": 2, "cursors": {}}
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_CURSORS_PATH, 0, winreg.KEY_READ) as key:
        try:
            data["scheme_name"], _ = winreg.QueryValueEx(key, "")
        except FileNotFoundError:
            pass
        try:
            data["scheme_source"] = int(winreg.QueryValueEx(key, "Scheme Source")[0])
        except FileNotFoundError:
            pass
        for role in SCHEME_ORDER:
            try:
                data["cursors"][role], _ = winreg.QueryValueEx(key, role)
            except FileNotFoundError:
                data["cursors"][role] = ""
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Saved default scheme '{data['scheme_name']}' to {BACKUP_FILE}")


def apply_theme(theme: str):
    theme = theme.lower()
    if theme not in SCHEME_LABELS:
        raise ValueError(f"Unknown theme: {theme} (use 'berserk' or 'winter')")

    backup_current_scheme(force=False)
    theme_dir = WORLDS_DIR / theme / "cursors"
    resolved = {}
    for role, fname in ROLE_MAP.items():
        # Prefer subtle animated normal.ani for Arrow when available
        if role == "Arrow" and (theme_dir / "normal.ani").exists():
            path = theme_dir / "normal.ani"
        else:
            path = theme_dir / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing cursor file: {path}")
        resolved[role] = str(path)

    label = SCHEME_LABELS[theme]
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_CURSORS_PATH, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, label)
        winreg.SetValueEx(key, "Scheme Source", 0, winreg.REG_DWORD, 1)
        for role, path in resolved.items():
            winreg.SetValueEx(key, role, 0, winreg.REG_EXPAND_SZ, path)

    scheme_str = ",".join(resolved[role] for role in SCHEME_ORDER)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_SCHEMES_PATH) as skey:
        winreg.SetValueEx(skey, label, 0, winreg.REG_EXPAND_SZ, scheme_str)

    ACTIVE_THEME_FILE.write_text(theme, encoding="utf-8")
    refresh_windows_cursors()
    print(f"Applied '{label}' cursor theme (all 15 Windows styles).")


def restore_default():
    if not BACKUP_FILE.exists():
        raise FileNotFoundError(f"Backup file not found: {BACKUP_FILE}")

    backup = json.loads(BACKUP_FILE.read_text(encoding="utf-8"))
    scheme_name = backup.get("scheme_name", "Windows Default")
    scheme_source = int(backup.get("scheme_source", 2))
    cursors = backup.get("cursors", {})

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_CURSORS_PATH, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, scheme_name)
        winreg.SetValueEx(key, "Scheme Source", 0, winreg.REG_DWORD, scheme_source)
        for role, path in cursors.items():
            winreg.SetValueEx(key, role, 0, winreg.REG_EXPAND_SZ, path)

    refresh_windows_cursors()
    print(f"Restored Windows cursor scheme to '{scheme_name}'.")


if __name__ == "__main__":
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "berserk"
    if cmd in SCHEME_LABELS:
        apply_theme(cmd)
    elif cmd == "restore":
        restore_default()
    else:
        print("Usage: python cursor_manager.py [berserk|winter|doom|daredevil|tva|restore]")
        sys.exit(1)
