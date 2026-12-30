r"""
Win11 Taskbar Studio — Pure-Stdlib Native Layout & Pinned Icon Manager (taskbar_studio.py)
------------------------------------------------------------------------------------------
100% pure Python stdlib (zero pip install), 1-click reversible via Revert_To_Stock.bat!
Manages:
  1. Native Win11 Taskbar Layout (backed up automatically to engine/backups/taskbar_layout_backup.json):
     - Alignment: Center (1) vs Left (0)
     - Search box: Hidden (0) / Icon Only (1) / Pill (2)
     - Task View button: Show / Hide
     - Widgets button: Show / Hide
     - Auto-Hide Taskbar: Instant via Win32 SHAppBarMessage(ABM_SETSTATE) (no Explorer restart needed!)
  2. Custom World-Themed Pinned Taskbar Icons (backed up automatically to engine/backups/pinned_icons_backup.json):
     - Applies matching worlds/<world>/icons/apps/*.ico to pinned .lnk shortcuts
     - Restores every original IconLocation in 1 click!

CLI:
  python engine\taskbar_studio.py apply-icons <world>
  python engine\taskbar_studio.py restore-icons
  python engine\taskbar_studio.py revert
"""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import winreg

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
BACKUPS_DIR = ENGINE_DIR / "backups"
LAYOUT_BACKUP = BACKUPS_DIR / "taskbar_layout_backup.json"
PINNED_BACKUP = BACKUPS_DIR / "pinned_icons_backup.json"

REG_ADV = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
REG_SEARCH = r"Software\Microsoft\Windows\CurrentVersion\Search"
REG_PERS = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

ABM_GETSTATE = 0x00000004
ABM_SETSTATE = 0x0000000A
ABS_AUTOHIDE = 0x00000001
SHCNE_ASSOCCHANGED = 0x08000000


class APPBARDATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uCallbackMessage", wintypes.UINT),
        ("uEdge", wintypes.UINT),
        ("rc", wintypes.RECT),
        ("lParam", wintypes.LPARAM),
    ]


def _get_pinned_dir() -> Path:
    appdata = os.environ.get("APPDATA", "")
    return Path(appdata) / "Microsoft" / "Internet Explorer" / "Quick Launch" / "User Pinned" / "TaskBar"


def _reg_read_dword(subkey: str, name: str, default=None):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as k:
            val, _typ = winreg.QueryValueEx(k, name)
            return int(val)
    except Exception:
        return default


def _reg_write_dword(subkey: str, name: str, val: int | None):
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, subkey) as k:
            if val is None:
                try:
                    winreg.DeleteValue(k, name)
                except FileNotFoundError:
                    pass
            else:
                winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(val))
    except Exception:
        pass


def get_taskbar_autohide() -> bool:
    try:
        abd = APPBARDATA()
        abd.cbSize = ctypes.sizeof(APPBARDATA)
        abd.hWnd = ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None)
        state = ctypes.windll.shell32.SHAppBarMessage(ABM_GETSTATE, ctypes.byref(abd))
        return bool(state & ABS_AUTOHIDE)
    except Exception:
        return False


def set_taskbar_autohide(enabled: bool):
    try:
        abd = APPBARDATA()
        abd.cbSize = ctypes.sizeof(APPBARDATA)
        abd.hWnd = ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None)
        abd.lParam = ABS_AUTOHIDE if enabled else 0
        ctypes.windll.shell32.SHAppBarMessage(ABM_SETSTATE, ctypes.byref(abd))
    except Exception:
        pass


def get_current_layout() -> dict:
    return {
        "align": _reg_read_dword(REG_ADV, "TaskbarAl", 1),
        "search": _reg_read_dword(REG_SEARCH, "SearchboxTaskbarMode", 1),
        "task_view": _reg_read_dword(REG_ADV, "ShowTaskViewButton", 1),
        "widgets": _reg_read_dword(REG_ADV, "TaskbarDa", 1),
        "autohide": get_taskbar_autohide(),
        "world_tint": bool(_reg_read_dword(REG_PERS, "ColorPrevalence", 0)),
    }


def ensure_layout_backup():
    if LAYOUT_BACKUP.exists():
        return
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    snap = {
        "align": _reg_read_dword(REG_ADV, "TaskbarAl", None),
        "search": _reg_read_dword(REG_SEARCH, "SearchboxTaskbarMode", None),
        "task_view": _reg_read_dword(REG_ADV, "ShowTaskViewButton", None),
        "widgets": _reg_read_dword(REG_ADV, "TaskbarDa", None),
        "autohide": get_taskbar_autohide(),
        "color_prevalence": _reg_read_dword(REG_PERS, "ColorPrevalence", None),
    }
    LAYOUT_BACKUP.write_text(json.dumps(snap, indent=2), encoding="utf-8")


def notify_shell_refresh(restart_explorer: bool = False):
    try:
        u32 = ctypes.windll.user32
        res = ctypes.c_size_t(0)
        u32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "TraySettings", 0x0002, 1500, ctypes.byref(res))
        ctypes.windll.shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, 0, None, None)
    except Exception:
        pass
    if restart_explorer:
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command",
             "Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 600; if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }"],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )


def apply_layout(align: int | None = None, search: int | None = None, task_view: int | None = None, widgets: int | None = None, autohide: bool | None = None, world_tint: bool | None = None):
    ensure_layout_backup()
    if align is not None:
        _reg_write_dword(REG_ADV, "TaskbarAl", int(align))
    if search is not None:
        _reg_write_dword(REG_SEARCH, "SearchboxTaskbarMode", int(search))
    if task_view is not None:
        _reg_write_dword(REG_ADV, "ShowTaskViewButton", int(task_view))
    if widgets is not None:
        _reg_write_dword(REG_ADV, "TaskbarDa", int(widgets))
    if world_tint is not None:
        _reg_write_dword(REG_PERS, "ColorPrevalence", 1 if world_tint else 0)
        try:
            res = ctypes.c_size_t(0)
            ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 0x0002, 1500, ctypes.byref(res))
        except Exception:
            pass
    if autohide is not None:
        set_taskbar_autohide(bool(autohide))
    notify_shell_refresh(restart_explorer=False)


def restore_layout() -> bool:
    if not LAYOUT_BACKUP.exists():
        return False
    try:
        snap = json.loads(LAYOUT_BACKUP.read_text(encoding="utf-8"))
        _reg_write_dword(REG_ADV, "TaskbarAl", snap.get("align"))
        _reg_write_dword(REG_SEARCH, "SearchboxTaskbarMode", snap.get("search"))
        _reg_write_dword(REG_ADV, "ShowTaskViewButton", snap.get("task_view"))
        _reg_write_dword(REG_ADV, "TaskbarDa", snap.get("widgets"))
        if "color_prevalence" in snap:
            _reg_write_dword(REG_PERS, "ColorPrevalence", snap.get("color_prevalence"))
        if isinstance(snap.get("autohide"), bool):
            set_taskbar_autohide(snap["autohide"])
        notify_shell_refresh(restart_explorer=False)
        return True
    except Exception:
        return False


def _classify_lnk(name_lower: str) -> str | None:
    if any(k in name_lower for k in ("explorer", "files")):
        return "explorer"
    if any(k in name_lower for k in ("edge", "chrome", "firefox", "brave", "opera", "arc", "vivaldi")):
        return "browser"
    if any(k in name_lower for k in ("telegram", "discord", "whatsapp", "slack", "signal", "messenger")):
        return "chat"
    if any(k in name_lower for k in ("code", "cursor", "antigravity", "studio", "pycharm", "idea")):
        return "code"
    if any(k in name_lower for k in ("terminal", "powershell", "cmd", "prompt", "bash", "wt")):
        return "terminal"
    if any(k in name_lower for k in ("spotify", "music", "itunes", "foobar", "aimp")):
        return "music"
    if any(k in name_lower for k in ("vlc", "media", "mpv", "potplayer", "photos")):
        return "media"
    return None


def _run_ps(script: str) -> str:
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return (res.stdout or "").strip()


def list_pinned_shortcuts() -> list[tuple[Path, str]]:
    pdir = _get_pinned_dir()
    if not pdir.exists():
        return []
    out = []
    for lnk in sorted(pdir.glob("*.lnk")):
        cat = _classify_lnk(lnk.stem.lower())
        if cat:
            out.append((lnk, cat))
    return out


def apply_pinned_icons(world: str, refresh_explorer: bool = True) -> tuple[int, str]:
    """Back up original IconLocation of pinned taskbar .lnk shortcuts, then apply world app icons."""
    apps_dir = WORLDS_DIR / world / "icons" / "apps"
    if not apps_dir.exists():
        return 0, f"No app icons found for {world}."
    targets = list_pinned_shortcuts()
    if not targets:
        return 0, "No matching pinned taskbar shortcuts found."

    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    backup_map: dict[str, str] = {}
    if PINNED_BACKUP.exists():
        try:
            backup_map = json.loads(PINNED_BACKUP.read_text(encoding="utf-8"))
        except Exception:
            backup_map = {}

    # Read current icon locations first for any shortcut not yet backed up
    missing = [str(p) for p, _c in targets if str(p) not in backup_map]
    if missing:
        ps_lines = ["$ws = New-Object -ComObject WScript.Shell; $res = @{}"]
        for p in missing:
            esc = p.replace("'", "''")
            ps_lines.append(f"try {{ $s = $ws.CreateShortcut('{esc}'); $res['{esc}'] = [string]$s.IconLocation }} catch {{}}")
        ps_lines.append("$res | ConvertTo-Json -Compress")
        raw = _run_ps("; ".join(ps_lines))
        if raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    backup_map.update(parsed)
            except Exception:
                pass
        PINNED_BACKUP.write_text(json.dumps(backup_map, indent=2), encoding="utf-8")

    # Apply new world app icons
    set_lines = ["$ws = New-Object -ComObject WScript.Shell"]
    applied = 0
    for lnk_path, cat in targets:
        ico = apps_dir / f"{cat}.ico"
        if not ico.exists():
            continue
        p_esc = str(lnk_path).replace("'", "''")
        i_esc = str(ico).replace("'", "''")
        set_lines.append(f"try {{ $s = $ws.CreateShortcut('{p_esc}'); $s.IconLocation = '{i_esc},0'; $s.Save() }} catch {{}}")
        applied += 1

    if applied:
        _run_ps("; ".join(set_lines))
        notify_shell_refresh(restart_explorer=refresh_explorer)
    return applied, f"Themed {applied} pinned taskbar icon(s) for {world.title()} World."


def restore_pinned_icons(refresh_explorer: bool = True) -> tuple[int, str]:
    """Restore every backed-up pinned taskbar .lnk icon back to its exact stock IconLocation."""
    if not PINNED_BACKUP.exists():
        return 0, "No pinned taskbar icon backup found (already stock)."
    try:
        backup_map = json.loads(PINNED_BACKUP.read_text(encoding="utf-8"))
    except Exception:
        return 0, "Could not read pinned icon backup."
    if not isinstance(backup_map, dict) or not backup_map:
        return 0, "Nothing to restore."

    lines = ["$ws = New-Object -ComObject WScript.Shell"]
    restored = 0
    for p_str, orig_loc in backup_map.items():
        if not Path(p_str).exists():
            continue
        p_esc = p_str.replace("'", "''")
        o_esc = (orig_loc or "").replace("'", "''")
        lines.append(f"try {{ $s = $ws.CreateShortcut('{p_esc}'); $s.IconLocation = '{o_esc}'; $s.Save() }} catch {{}}")
        restored += 1

    if restored:
        _run_ps("; ".join(lines))
        notify_shell_refresh(restart_explorer=refresh_explorer)
    return restored, f"Restored {restored} stock pinned taskbar icon(s)."


def is_auto_icons_enabled() -> bool:
    """Check whether pinned taskbar app icons should auto-swap on world switches (optional, default False)."""
    prefs_p = BACKUPS_DIR / "vfx_prefs.json"
    try:
        if prefs_p.exists():
            data = json.loads(prefs_p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("taskbar_auto_icons"), bool):
                return data["taskbar_auto_icons"]
    except Exception:
        pass
    return False


def sync_pinned_icons_if_enabled(world: str, refresh_explorer: bool = False) -> tuple[int, str]:
    """Automatically apply matching world pinned taskbar icons during world switches when enabled."""
    if not is_auto_icons_enabled():
        return 0, "Auto pinned taskbar icons disabled."
    return apply_pinned_icons(world, refresh_explorer=refresh_explorer)


def main():
    args = sys.argv[1:]
    if not args:
        print(json.dumps(get_current_layout(), indent=2))
        return
    cmd = args[0].lower()
    no_restart = "--no-restart" in args
    if cmd == "apply-icons" and len(args) >= 2:
        n, msg = apply_pinned_icons(args[1].lower(), refresh_explorer=not no_restart)
        print(msg)
    elif cmd == "sync-icons" and len(args) >= 2:
        n, msg = sync_pinned_icons_if_enabled(args[1].lower(), refresh_explorer=not no_restart)
        print(msg)
    elif cmd == "restore-icons":
        n, msg = restore_pinned_icons(refresh_explorer=not no_restart)
        print(msg)
    elif cmd == "revert":
        n, msg = restore_pinned_icons(refresh_explorer=False)
        if n:
            print(msg)
        if restore_layout():
            print("Restored stock Windows 11 taskbar layout.")


if __name__ == "__main__":
    main()
