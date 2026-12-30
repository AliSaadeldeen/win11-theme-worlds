r"""
Zero-bloat, 100% reversible World Extras Manager (world_extras.py)
------------------------------------------------------------------
Applies or cleanly reverts:
  1. Native Windows Sound Scheme (Berserk / Winter / original backup)
  2. Windows Terminal color scheme (Berserk Eclipse / Winter Frost / original backup)
  3. VS Code & Cursor workbench colorCustomizations (Berserk / Winter / original backup)
  4. Extra Desktop CLSID icons (User Folder & Network) + Key Folder icons
     (Downloads, Documents, Pictures, cursor workspace folder)
  5. Optional sleek Taskbar cleanup (hides Widgets clutter, backed up & reversible)

Usage:
  python world_extras.py berserk
  python world_extras.py winter
  python world_extras.py revert
"""

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import winreg
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
WORLDS_DIR = ROOT_DIR / "worlds"
BACKUPS_DIR = ENGINE_DIR / "backups"
EXTRAS_BACKUP_FILE = BACKUPS_DIR / "backup_extras.json"
ACTIVE_THEME_FILE = ENGINE_DIR / "active_theme.txt"
PS_FENCE_START = "# >>> WIN11-THEME-WORLDS PROMPT >>>"
PS_FENCE_END = "# <<< WIN11-THEME-WORLDS PROMPT <<<"


def _get_real_documents_dir() -> Path:
    """Resolve real Windows Documents folder (handles OneDrive redirection automatically!)."""
    try:
        buf = ctypes.create_unicode_buffer(260)
        # CSIDL_PERSONAL = 5
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
            p = Path(buf.value)
            if p.exists():
                return p
    except Exception:
        pass
    return Path.home() / "Documents"


def _get_ps_profile_targets() -> list[tuple[Path, Path]]:
    """Return list of (profile_path, backup_path) for BOTH Windows PowerShell 5.1 and PowerShell 7+."""
    docs = _get_real_documents_dir()
    return [
        (docs / "WindowsPowerShell" / "Microsoft.PowerShell_profile.ps1", BACKUPS_DIR / "ps_profile.ps1.bak"),
        (docs / "PowerShell" / "Microsoft.PowerShell_profile.ps1", BACKUPS_DIR / "ps7_profile.ps1.bak"),
    ]


PS_PROFILE_PATH = _get_real_documents_dir() / "WindowsPowerShell" / "Microsoft.PowerShell_profile.ps1"

SOUND_EVENTS = [
    ("AppEvents\\Schemes\\Apps\\.Default\\Notification.Default", "notify.wav"),
    ("AppEvents\\Schemes\\Apps\\.Default\\DeviceConnect", "device_connect.wav"),
    ("AppEvents\\Schemes\\Apps\\.Default\\DeviceDisconnect", "device_disconnect.wav"),
    ("AppEvents\\Schemes\\Apps\\.Default\\SystemExclamation", "exclamation.wav"),
    ("AppEvents\\Schemes\\Apps\\.Default\\SystemHand", "error.wav"),
    ("AppEvents\\Schemes\\Apps\\Explorer\\EmptyRecycleBin", "recycle_empty.wav"),
]

EXTRA_CLSIDS = {
    "user_folder": (
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{59031a47-3f72-44a7-89c5-5595fe6b30ee}\DefaultIcon",
        "user_folder.ico",
    ),
    "network": (
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{F02C1A0D-BE21-4350-88B0-7367FC96EF3C}\DefaultIcon",
        "network.ico",
    ),
}

WT_SETTINGS = Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.WindowsTerminal_8wekyb3d8bbwe" / "LocalState" / "settings.json"
VSCODE_SETTINGS = Path(os.environ.get("APPDATA", "")) / "Code" / "User" / "settings.json"
CURSOR_SETTINGS = Path(os.environ.get("APPDATA", "")) / "Cursor" / "User" / "settings.json"

THEME_META = {
    "berserk":     {"sound_key": "Berserk",     "sound_label": "Berserk Eclipse",        "main_ico": "folder_berserk.ico"},
    "winter":      {"sound_key": "Winter",      "sound_label": "Winter Frost",           "main_ico": "folder_winter.ico"},
    "doom":        {"sound_key": "Doom",        "sound_label": "Doom Latveria",          "main_ico": "folder_doom.ico"},
    "daredevil":   {"sound_key": "Daredevil",   "sound_label": "Daredevil Radar",        "main_ico": "folder_daredevil.ico"},
    "tva":         {"sound_key": "TVA",         "sound_label": "TVA Sacred Timeline",    "main_ico": "folder_tva.ico"},
    "onepiece":    {"sound_key": "OnePiece",    "sound_label": "One Piece Nika Dawn",    "main_ico": "folder_onepiece.ico"},
    "inscryption": {"sound_key": "Inscryption", "sound_label": "Inscryption Cabin Noir", "main_ico": "folder_inscryption.ico"},
    "sekiro":      {"sound_key": "Sekiro",      "sound_label": "Sekiro Ashina Sakura",   "main_ico": "folder_sekiro.ico"},
    "eldenring":   {"sound_key": "EldenRing",   "sound_label": "Elden Ring Grace",       "main_ico": "folder_eldenring.ico"},
}

WT_SCHEMES = {
    "berserk": {
        "name": "Berserk Eclipse",
        "background": "#0B0C10",
        "foreground": "#EAE4E0",
        "cursorColor": "#E62234",
        "selectionBackground": "#5E0D15",
        "black": "#14151C",
        "red": "#D62234",
        "green": "#6C8E75",
        "yellow": "#C89B54",
        "blue": "#5A7696",
        "purple": "#9E4668",
        "cyan": "#628E94",
        "white": "#D8D2CE",
        "brightBlack": "#4A4852",
        "brightRed": "#FF3B4E",
        "brightGreen": "#89B093",
        "brightYellow": "#E0B670",
        "brightBlue": "#7A98BA",
        "brightPurple": "#C46288",
        "brightCyan": "#80B0B6",
        "brightWhite": "#F7F2EF",
    },
    "winter": {
        "name": "Winter Frost",
        "background": "#08111D",
        "foreground": "#E8F4FC",
        "cursorColor": "#6ECBFF",
        "selectionBackground": "#1B466E",
        "black": "#0F1D2E",
        "red": "#D46A7E",
        "green": "#6EC2A8",
        "yellow": "#D6C58E",
        "blue": "#5CAEE8",
        "purple": "#949CE6",
        "cyan": "#6ECBFF",
        "white": "#D4E8F5",
        "brightBlack": "#44607A",
        "brightRed": "#EE8A9C",
        "brightGreen": "#8EE0C6",
        "brightYellow": "#ECE0B2",
        "brightBlue": "#88CCFF",
        "brightPurple": "#B4BCFA",
        "brightCyan": "#A8E4FF",
        "brightWhite": "#FFFFFF",
    },
    "doom": {
        "name": "Doom Latveria",
        "background": "#101412",
        "foreground": "#D6DFDA",
        "cursorColor": "#2ECC71",
        "selectionBackground": "#164A2B",
        "black": "#171D1A",
        "red": "#C95A5A",
        "green": "#1F8A4C",
        "yellow": "#C5A85C",
        "blue": "#5B8296",
        "purple": "#8A6DA8",
        "cyan": "#4FA88B",
        "white": "#B8C2BC",
        "brightBlack": "#4D5C54",
        "brightRed": "#E07878",
        "brightGreen": "#2ECC71",
        "brightYellow": "#DFC47A",
        "brightBlue": "#7BA2B8",
        "brightPurple": "#A98BC7",
        "brightCyan": "#6EC8AC",
        "brightWhite": "#EEF4F0",
    },
    "daredevil": {
        "name": "Daredevil Radar",
        "background": "#0B0B0E",
        "foreground": "#E4DEE0",
        "cursorColor": "#FF5A5F",
        "selectionBackground": "#5A1216",
        "black": "#141216",
        "red": "#C81D25",
        "green": "#638C74",
        "yellow": "#C99A5B",
        "blue": "#5D7594",
        "purple": "#9E4B68",
        "cyan": "#5E8B94",
        "white": "#CFC8CA",
        "brightBlack": "#4C4448",
        "brightRed": "#FF5A5F",
        "brightGreen": "#80AE93",
        "brightYellow": "#E0B478",
        "brightBlue": "#7D96B8",
        "brightPurple": "#BF6888",
        "brightCyan": "#7CAAB3",
        "brightWhite": "#F5F0F2",
    },
    "tva": {
        "name": "TVA Sacred Timeline",
        "background": "#14110E",
        "foreground": "#EFE3CA",
        "cursorColor": "#F4C95D",
        "selectionBackground": "#5C3B14",
        "black": "#1E1914",
        "red": "#C95D3A",
        "green": "#7F9B58",
        "yellow": "#D48B28",
        "blue": "#68828E",
        "purple": "#A36B6E",
        "cyan": "#749684",
        "white": "#D8C9AE",
        "brightBlack": "#5C4E3E",
        "brightRed": "#E37B58",
        "brightGreen": "#9DB874",
        "brightYellow": "#F4C95D",
        "brightBlue": "#88A4B0",
        "brightPurple": "#C28A8D",
        "brightCyan": "#92B4A2",
        "brightWhite": "#FAF2E1",
    },
    "onepiece": {
        "name": "One Piece Nika Dawn",
        "background": "#1A1B2E",
        "foreground": "#F4F1EA",
        "cursorColor": "#F5B700",
        "selectionBackground": "#4A3A70",
        "black": "#141526",
        "red": "#E05A6D",
        "green": "#6AC29B",
        "yellow": "#F5B700",
        "blue": "#6E8AE6",
        "purple": "#9B5DE5",
        "cyan": "#68C4D8",
        "white": "#DDD8CE",
        "brightBlack": "#565878",
        "brightRed": "#FF7A8C",
        "brightGreen": "#8AE0B8",
        "brightYellow": "#FFD447",
        "brightBlue": "#94AEFF",
        "brightPurple": "#BC88FF",
        "brightCyan": "#90E0F0",
        "brightWhite": "#FFFFFF",
    },
    "inscryption": {
        "name": "Inscryption Cabin Noir",
        "background": "#151412",
        "foreground": "#DDD4C4",
        "cursorColor": "#6B9E78",
        "selectionBackground": "#2C4232",
        "black": "#11100E",
        "red": "#B84A39",
        "green": "#6B9E78",
        "yellow": "#E08E45",
        "blue": "#5B7482",
        "purple": "#8E6374",
        "cyan": "#668578",
        "white": "#C4B7A2",
        "brightBlack": "#4E4A42",
        "brightRed": "#D66856",
        "brightGreen": "#98D4A8",
        "brightYellow": "#F5B06E",
        "brightBlue": "#7D9AA8",
        "brightPurple": "#AD8293",
        "brightCyan": "#87A89A",
        "brightWhite": "#EFE5D4",
    },
    "sekiro": {
        "name": "Sekiro Ashina Sakura",
        "background": "#121114",
        "foreground": "#F0E6D2",
        "cursorColor": "#E0463A",
        "selectionBackground": "#4A1E28",
        "black": "#17151A",
        "red": "#E0463A",
        "green": "#6D967A",
        "yellow": "#E8C06A",
        "blue": "#6C7D9C",
        "purple": "#E89BAE",
        "cyan": "#749C9E",
        "white": "#DCD2C2",
        "brightBlack": "#524C56",
        "brightRed": "#FF6458",
        "brightGreen": "#8AB598",
        "brightYellow": "#FFE08A",
        "brightBlue": "#8C9EBD",
        "brightPurple": "#F4B8C4",
        "brightCyan": "#92BABC",
        "brightWhite": "#FFF8EC",
    },
    "eldenring": {
        "name": "Elden Ring Siofra Grace",
        "background": "#0A171F",
        "foreground": "#E6F4EE",
        "cursorColor": "#E8C97A",
        "selectionBackground": "#1B4248",
        "black": "#0D1E28",
        "red": "#D46A6A",
        "green": "#7FD8BE",
        "yellow": "#E8C97A",
        "blue": "#5FA2C4",
        "purple": "#9E84D4",
        "cyan": "#7FD8BE",
        "white": "#CFE6DF",
        "brightBlack": "#3F5E6B",
        "brightRed": "#ED8A8A",
        "brightGreen": "#A6F2DC",
        "brightYellow": "#FFF0B3",
        "brightBlue": "#85C4E3",
        "brightPurple": "#BDA6ED",
        "brightCyan": "#B4FAEA",
        "brightWhite": "#FFFFFF",
    },
}

EDITOR_COLORS = {
    "berserk": {
        "titleBar.activeBackground": "#0B0C10",
        "titleBar.activeForeground": "#EAE4E0",
        "titleBar.inactiveBackground": "#090A0D",
        "titleBar.border": "#A3162166",
        "activityBar.background": "#0E0F14",
        "activityBar.foreground": "#EAE4E0",
        "activityBar.activeBorder": "#D62234",
        "activityBarBadge.background": "#A31621",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#0F1016",
        "sideBar.border": "#22202A",
        "statusBar.background": "#0B0C10",
        "statusBar.foreground": "#EAE4E0",
        "statusBar.border": "#A3162177",
        "statusBarItem.remoteBackground": "#A31621",
        "tab.activeBorderTop": "#D62234",
        "editor.selectionBackground": "#A3162155",
        "editorCursor.foreground": "#FF384B",
        "focusBorder": "#A31621",
        "terminal.background": "#0B0C10",
        "terminal.foreground": "#EAE4E0",
        "terminalCursor.foreground": "#E62234",
    },
    "winter": {
        "titleBar.activeBackground": "#08111D",
        "titleBar.activeForeground": "#E8F4FC",
        "titleBar.inactiveBackground": "#060D17",
        "titleBar.border": "#3898D666",
        "activityBar.background": "#0A1524",
        "activityBar.foreground": "#E8F4FC",
        "activityBar.activeBorder": "#6ECBFF",
        "activityBarBadge.background": "#3898D6",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#0B1726",
        "sideBar.border": "#192E47",
        "statusBar.background": "#08111D",
        "statusBar.foreground": "#E8F4FC",
        "statusBar.border": "#3898D677",
        "statusBarItem.remoteBackground": "#2B7CB8",
        "tab.activeBorderTop": "#6ECBFF",
        "editor.selectionBackground": "#3898D64D",
        "editorCursor.foreground": "#8FD8FF",
        "focusBorder": "#3898D6",
        "terminal.background": "#08111D",
        "terminal.foreground": "#E8F4FC",
        "terminalCursor.foreground": "#6ECBFF",
    },
    "doom": {
        "titleBar.activeBackground": "#101412",
        "titleBar.activeForeground": "#D6DFDA",
        "titleBar.inactiveBackground": "#0C0F0D",
        "titleBar.border": "#1F8A4C66",
        "activityBar.background": "#121714",
        "activityBar.foreground": "#D6DFDA",
        "activityBar.activeBorder": "#2ECC71",
        "activityBarBadge.background": "#1F8A4C",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#131916",
        "sideBar.border": "#212B25",
        "statusBar.background": "#101412",
        "statusBar.foreground": "#D6DFDA",
        "statusBar.border": "#1F8A4C77",
        "statusBarItem.remoteBackground": "#1F8A4C",
        "tab.activeBorderTop": "#2ECC71",
        "editor.selectionBackground": "#1F8A4C55",
        "editorCursor.foreground": "#2ECC71",
        "focusBorder": "#1F8A4C",
        "terminal.background": "#101412",
        "terminal.foreground": "#D6DFDA",
        "terminalCursor.foreground": "#2ECC71",
    },
    "daredevil": {
        "titleBar.activeBackground": "#0B0B0E",
        "titleBar.activeForeground": "#E4DEE0",
        "titleBar.inactiveBackground": "#08080B",
        "titleBar.border": "#C81D2566",
        "activityBar.background": "#0E0D11",
        "activityBar.foreground": "#E4DEE0",
        "activityBar.activeBorder": "#FF5A5F",
        "activityBarBadge.background": "#C81D25",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#0F0D12",
        "sideBar.border": "#2B1112",
        "statusBar.background": "#0B0B0E",
        "statusBar.foreground": "#E4DEE0",
        "statusBar.border": "#C81D2577",
        "statusBarItem.remoteBackground": "#C81D25",
        "tab.activeBorderTop": "#FF5A5F",
        "editor.selectionBackground": "#C81D2555",
        "editorCursor.foreground": "#FF5A5F",
        "focusBorder": "#C81D25",
        "terminal.background": "#0B0B0E",
        "terminal.foreground": "#E4DEE0",
        "terminalCursor.foreground": "#FF5A5F",
    },
    "tva": {
        "titleBar.activeBackground": "#14110E",
        "titleBar.activeForeground": "#EFE3CA",
        "titleBar.inactiveBackground": "#100D0A",
        "titleBar.border": "#D48B2866",
        "activityBar.background": "#181410",
        "activityBar.foreground": "#EFE3CA",
        "activityBar.activeBorder": "#F4C95D",
        "activityBarBadge.background": "#D48B28",
        "activityBarBadge.foreground": "#14110E",
        "sideBar.background": "#1A1511",
        "sideBar.border": "#2B231B",
        "statusBar.background": "#14110E",
        "statusBar.foreground": "#EFE3CA",
        "statusBar.border": "#D48B2877",
        "statusBarItem.remoteBackground": "#D48B28",
        "tab.activeBorderTop": "#F4C95D",
        "editor.selectionBackground": "#D48B2850",
        "editorCursor.foreground": "#F4C95D",
        "focusBorder": "#D48B28",
        "terminal.background": "#14110E",
        "terminal.foreground": "#EFE3CA",
        "terminalCursor.foreground": "#F4C95D",
    },
    "onepiece": {
        "titleBar.activeBackground": "#1A1B2E",
        "titleBar.activeForeground": "#F4F1EA",
        "titleBar.inactiveBackground": "#141526",
        "titleBar.border": "#F5B70066",
        "activityBar.background": "#1D1E34",
        "activityBar.foreground": "#F4F1EA",
        "activityBar.activeBorder": "#F5B700",
        "activityBarBadge.background": "#9B5DE5",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#1F2038",
        "sideBar.border": "#2E3052",
        "statusBar.background": "#1A1B2E",
        "statusBar.foreground": "#F4F1EA",
        "statusBar.border": "#F5B70077",
        "statusBarItem.remoteBackground": "#9B5DE5",
        "tab.activeBorderTop": "#F5B700",
        "editor.selectionBackground": "#9B5DE548",
        "editorCursor.foreground": "#F5B700",
        "focusBorder": "#F5B700",
        "terminal.background": "#1A1B2E",
        "terminal.foreground": "#F4F1EA",
        "terminalCursor.foreground": "#F5B700",
    },
    "inscryption": {
        "titleBar.activeBackground": "#151412",
        "titleBar.activeForeground": "#DDD4C4",
        "titleBar.inactiveBackground": "#100F0D",
        "titleBar.border": "#6B9E7866",
        "activityBar.background": "#181714",
        "activityBar.foreground": "#DDD4C4",
        "activityBar.activeBorder": "#6B9E78",
        "activityBarBadge.background": "#5E9E72",
        "activityBarBadge.foreground": "#EFE5D4",
        "sideBar.background": "#1A1916",
        "sideBar.border": "#2B2D26",
        "statusBar.background": "#151412",
        "statusBar.foreground": "#DDD4C4",
        "statusBar.border": "#6B9E7877",
        "statusBarItem.remoteBackground": "#5E9E72",
        "tab.activeBorderTop": "#6B9E78",
        "editor.selectionBackground": "#6B9E7845",
        "editorCursor.foreground": "#98D4A8",
        "focusBorder": "#6B9E78",
        "terminal.background": "#151412",
        "terminal.foreground": "#DDD4C4",
        "terminalCursor.foreground": "#6B9E78",
    },
    "sekiro": {
        "titleBar.activeBackground": "#121114",
        "titleBar.activeForeground": "#F0E6D2",
        "titleBar.inactiveBackground": "#0D0C0F",
        "titleBar.border": "#E89BAE66",
        "activityBar.background": "#161418",
        "activityBar.foreground": "#F0E6D2",
        "activityBar.activeBorder": "#E0463A",
        "activityBarBadge.background": "#E0463A",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#17151A",
        "sideBar.border": "#2B252C",
        "statusBar.background": "#121114",
        "statusBar.foreground": "#F0E6D2",
        "statusBar.border": "#E89BAE66",
        "statusBarItem.remoteBackground": "#E0463A",
        "tab.activeBorderTop": "#E89BAE",
        "editor.selectionBackground": "#E0463A44",
        "editorCursor.foreground": "#F4B8C4",
        "focusBorder": "#E0463A",
        "terminal.background": "#121114",
        "terminal.foreground": "#F0E6D2",
        "terminalCursor.foreground": "#E0463A",
    },
    "eldenring": {
        "titleBar.activeBackground": "#0A171F",
        "titleBar.activeForeground": "#E6F4EE",
        "titleBar.inactiveBackground": "#071117",
        "titleBar.border": "#7FD8BE66",
        "activityBar.background": "#0C1B24",
        "activityBar.foreground": "#E6F4EE",
        "activityBar.activeBorder": "#E8C97A",
        "activityBarBadge.background": "#3B8C78",
        "activityBarBadge.foreground": "#FFFFFF",
        "sideBar.background": "#0E1E28",
        "sideBar.border": "#1B3642",
        "statusBar.background": "#0A171F",
        "statusBar.foreground": "#E6F4EE",
        "statusBar.border": "#7FD8BE66",
        "statusBarItem.remoteBackground": "#3B8C78",
        "tab.activeBorderTop": "#E8C97A",
        "editor.selectionBackground": "#7FD8BE40",
        "editorCursor.foreground": "#E8C97A",
        "focusBorder": "#7FD8BE",
        "terminal.background": "#0A171F",
        "terminal.foreground": "#E6F4EE",
        "terminalCursor.foreground": "#E8C97A",
    },
}


def strip_jsonc_comments(text: str) -> str:
    """Safely strip // and /* */ comments & trailing commas from VS Code / Terminal JSONC."""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                i += 2
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    cleaned = "".join(out)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cleaned)
    return cleaned


def reg_get(path: str, name: str):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, name)
            return val
    except OSError:
        return None


def reg_set(path: str, name: str, val, rtype=winreg.REG_SZ):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
        winreg.SetValueEx(k, name, 0, rtype, val)


def reg_delete_value(path: str, name: str):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass


def get_key_folders() -> list[tuple[str, Path, str]]:
    home = Path.home()
    return [
        ("downloads", home / "Downloads", "folder_downloads.ico"),
        ("documents", home / "Documents", "folder_documents.ico"),
        ("pictures", home / "Pictures", "folder_pictures.ico"),
        ("workspace", ROOT_DIR, "folder_main"),
    ]


def backup_extras_once():
    if EXTRAS_BACKUP_FILE.exists():
        return
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)

    data = {
        "sound_scheme": reg_get(r"AppEvents\Schemes", ""),
        "sound_events": {},
        "extra_clsids": {},
        "taskbar": {
            "TaskbarDa": reg_get(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa"),
        },
        "folder_desktop_ini": {},
        "app_backups": {},
    }

    for ev_path, _ in SOUND_EVENTS:
        data["sound_events"][ev_path] = reg_get(ev_path + r"\.Current", "")

    for key, (clsid_path, _) in EXTRA_CLSIDS.items():
        data["extra_clsids"][key] = reg_get(clsid_path, "")

    for tag, fpath, _ in get_key_folders():
        ini = fpath / "desktop.ini"
        if ini.exists():
            try:
                data["folder_desktop_ini"][str(fpath)] = ini.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                data["folder_desktop_ini"][str(fpath)] = None
        else:
            data["folder_desktop_ini"][str(fpath)] = None

    for tag, spath in (("wt", WT_SETTINGS), ("vscode", VSCODE_SETTINGS), ("cursor", CURSOR_SETTINGS)):
        if spath.exists():
            dst = BACKUPS_DIR / f"{tag}_settings.json.bak"
            shutil.copy2(spath, dst)
            data["app_backups"][tag] = str(dst)

    EXTRAS_BACKUP_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Backed up Sound, Taskbar, Extra Icons, and Editor configs -> {EXTRAS_BACKUP_FILE}")


def apply_sounds(theme: str):
    meta = THEME_META[theme]
    sounds_dir = WORLDS_DIR / theme / "sounds"
    scheme_key = meta["sound_key"]
    scheme_label = meta["sound_label"]

    reg_set(rf"AppEvents\Schemes\Names\{scheme_key}", "", scheme_label)
    reg_set(r"AppEvents\Schemes", "", scheme_key)
    for ev_path, wav_name in SOUND_EVENTS:
        wav_path = str(sounds_dir / wav_name)
        reg_set(rf"{ev_path}\{scheme_key}", "", wav_path)
        reg_set(rf"{ev_path}\.Current", "", wav_path)
    print(f"Applied '{scheme_label}' native Windows Sound Scheme.")


def revert_sounds(backup: dict):
    orig_scheme = backup.get("sound_scheme") or ".Default"
    reg_set(r"AppEvents\Schemes", "", orig_scheme)
    for ev_path, orig_val in backup.get("sound_events", {}).items():
        if orig_val is not None:
            reg_set(rf"{ev_path}\.Current", "", orig_val)
    print(f"Restored Windows Sound Scheme to '{orig_scheme}'.")


def apply_extra_icons_and_folders(theme: str):
    meta = THEME_META[theme]
    icons_dir = WORLDS_DIR / theme / "icons"
    main_ico = meta["main_ico"]

    for _, (clsid_path, ico_name) in EXTRA_CLSIDS.items():
        reg_set(clsid_path, "", f"{icons_dir / ico_name},0")

    for _, fpath, ico_name in get_key_folders():
        if not fpath.exists():
            continue
        actual_ico = main_ico if ico_name == "folder_main" else ico_name
        ico_path = icons_dir / actual_ico
        ini = fpath / "desktop.ini"
        if ini.exists():
            subprocess.run(["attrib", "-h", "-s", str(ini)], capture_output=True)
        # Preserve LocalizedResourceName for standard shell folders if present
        existing_lines = []
        if ini.exists():
            for line in ini.read_text(encoding="utf-8", errors="ignore").splitlines():
                if not line.strip().lower().startswith("iconresource="):
                    existing_lines.append(line)
        if not any(l.strip().lower() == "[.shellclassinfo]" for l in existing_lines):
            existing_lines.insert(0, "[.ShellClassInfo]")
        existing_lines.append(f"IconResource={ico_path},0")
        ini.write_text("\r\n".join(existing_lines) + "\r\n", encoding="utf-8")
        subprocess.run(["attrib", "+h", "+s", str(ini)], capture_output=True)
        subprocess.run(["attrib", "+r", str(fpath)], capture_output=True)

    # Hide taskbar Widgets clutter cleanly (skip gracefully if protected by Windows 11 ACL)
    try:
        reg_set(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa", 0, winreg.REG_DWORD)
    except PermissionError:
        pass
    print(f"Applied extra Desktop & key folder icons ({theme}).")


def revert_extra_icons_and_folders(backup: dict):
    for key, (clsid_path, _) in EXTRA_CLSIDS.items():
        orig = backup.get("extra_clsids", {}).get(key)
        if orig is not None:
            reg_set(clsid_path, "", orig)
        else:
            reg_delete_value(clsid_path, "")

    for fpath_str, orig_ini in backup.get("folder_desktop_ini", {}).items():
        fpath = Path(fpath_str)
        ini = fpath / "desktop.ini"
        if ini.exists():
            subprocess.run(["attrib", "-h", "-s", str(ini)], capture_output=True)
        if orig_ini is not None:
            ini.write_text(orig_ini, encoding="utf-8")
            subprocess.run(["attrib", "+h", "+s", str(ini)], capture_output=True)
        else:
            if ini.exists():
                ini.unlink(missing_ok=True)
            subprocess.run(["attrib", "-r", str(fpath)], capture_output=True)

    orig_da = backup.get("taskbar", {}).get("TaskbarDa")
    try:
        if orig_da is not None:
            reg_set(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa", int(orig_da), winreg.REG_DWORD)
        else:
            reg_delete_value(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarDa")
    except PermissionError:
        pass
    print("Restored extra Desktop/Folder icons and Taskbar settings.")


def apply_terminal_theme(theme: str):
    if not WT_SETTINGS.exists():
        return
    try:
        raw = WT_SETTINGS.read_text(encoding="utf-8-sig")
        cfg = json.loads(strip_jsonc_comments(raw))
    except Exception as e:
        print(f"Skipped Windows Terminal (parse note: {e})")
        return

    schemes = cfg.setdefault("schemes", [])
    # Ensure both Berserk Eclipse & Winter Frost schemes are registered cleanly
    for sc in WT_SCHEMES.values():
        schemes = [s for s in schemes if s.get("name") != sc["name"]]
        schemes.append(sc)
    cfg["schemes"] = schemes

    defaults = cfg.setdefault("profiles", {}).setdefault("defaults", {})
    defaults["colorScheme"] = WT_SCHEMES[theme]["name"]
    defaults["useAcrylic"] = True
    defaults["opacity"] = 92

    # Native 0 MB RAM Windows Terminal bottom-right World Watermark!
    wm_path = WORLDS_DIR / theme / "sprites" / "watermark.png"
    if wm_path.exists():
        defaults["backgroundImage"] = str(wm_path)
        defaults["backgroundImageOpacity"] = 0.09
        defaults["backgroundImageStretchMode"] = "none"
        defaults["backgroundImageAlignment"] = "bottomRight"
    else:
        defaults.pop("backgroundImage", None)

    WT_SETTINGS.write_text(json.dumps(cfg, indent=4), encoding="utf-8")
    print(f"Updated Windows Terminal scheme + subtle watermark -> '{WT_SCHEMES[theme]['name']}'.")


def apply_editor_theme(spath: Path, label: str, theme: str):
    if not spath.exists():
        return
    try:
        raw = spath.read_text(encoding="utf-8-sig")
        cfg = json.loads(strip_jsonc_comments(raw)) if raw.strip() else {}
    except Exception as e:
        print(f"Skipped {label} (parse note: {e})")
        return

    cfg["workbench.colorCustomizations"] = EDITOR_COLORS[theme]
    spath.write_text(json.dumps(cfg, indent=4), encoding="utf-8")
    print(f"Updated {label} workbench theme -> '{theme}'.")


def revert_apps(backup: dict):
    mapping = {"wt": WT_SETTINGS, "vscode": VSCODE_SETTINGS, "cursor": CURSOR_SETTINGS}
    for tag, dst in mapping.items():
        bak = backup.get("app_backups", {}).get(tag)
        if bak and Path(bak).exists():
            shutil.copy2(bak, dst)
            print(f"Restored {tag} settings.json from backup.")


def notify_shell():
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)


def _ensure_ps_execution_policy():
    """Ensure CurrentUser PowerShell ExecutionPolicy allows local profile scripts (zero admin, 100% reversible)."""
    ep_bak = BACKUPS_DIR / "ps_exec_policy.txt"
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        r_eff = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-ExecutionPolicy"],
            startupinfo=si, capture_output=True, text=True, timeout=8,
        )
        eff = (r_eff.stdout or "").strip()
        if eff in ("Restricted", "AllSigned", ""):
            if not ep_bak.exists():
                r_cu = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "Get-ExecutionPolicy -Scope CurrentUser"],
                    startupinfo=si, capture_output=True, text=True, timeout=8,
                )
                BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
                ep_bak.write_text((r_cu.stdout or "Undefined").strip(), encoding="utf-8")
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force"],
                startupinfo=si, capture_output=True, text=True, timeout=8,
            )
            print("Enabled PowerShell CurrentUser RemoteSigned policy so terminal banner loads cleanly.")
    except Exception:
        pass


def _revert_ps_execution_policy():
    ep_bak = BACKUPS_DIR / "ps_exec_policy.txt"
    if not ep_bak.exists():
        return
    try:
        orig = ep_bak.read_text(encoding="utf-8", errors="ignore").strip() or "Undefined"
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy {orig} -Force"],
            startupinfo=si, capture_output=True, text=True, timeout=8,
        )
        ep_bak.unlink(missing_ok=True)
        print(f"Restored PowerShell CurrentUser ExecutionPolicy to '{orig}'.")
    except Exception:
        pass


def install_dynamic_ps_prompt():
    """Install a lightweight, dynamic PowerShell prompt in BOTH PS 5.1 & PS 7+ profiles (handles OneDrive Documents + Restricted policy!)."""
    _ensure_ps_execution_policy()
    active_file_ps = str(ACTIVE_THEME_FILE).replace("'", "''")
    block = f"""{PS_FENCE_START}
$script:__Win11WorldMap = @{{
    berserk     = @('[ECLIPSE]',         'Red',        '// ECLIPSE TERMINAL :: BRAND OF SACRIFICE ACTIVE')
    winter      = @('[GLACIER]',         'Cyan',       '// GLACIER TERMINAL :: HEXAGONAL FROST NOMINAL')
    doom        = @('[LATVERIA]',        'Green',      '// LATVERIA SOVEREIGN TERMINAL :: ALL HAIL DOOM')
    daredevil   = @('[RADAR]',           'Red',        '// HELLS KITCHEN ACOUSTIC TERMINAL :: RADAR SENSE ON')
    tva         = @('[SACRED TIMELINE]', 'Yellow',     '// TVA TEMPAD v4.2 :: SACRED TIMELINE NOMINAL')
    onepiece    = @('[DAWN]',            'Yellow',     '// NIKA DAWN TERMINAL :: DRUMS OF LIBERATION')
    inscryption = @('[CABIN]',           'Green',      '// LESHYS CABIN :: DRAW A CARD :: SAGE EYES WATCH')
    sekiro      = @('[ASHINA]',          'Magenta',    '// ASHINA TEMPLE TERMINAL :: SHADOWS DIE TWICE')
    eldenring   = @('[GRACE]',           'Cyan',       '// SIOFRA STARLIGHT :: SITE OF GRACE DISCOVERED')
}}
if ($Host.Name -in @('ConsoleHost', 'Visual Studio Code Host') -and -not $env:WIN11_WORLD_BANNER_SHOWN) {{
    $env:WIN11_WORLD_BANNER_SHOWN = '1'
    $__wt = 'berserk'
    if (Test-Path '{active_file_ps}') {{
        $__wt = (Get-Content '{active_file_ps}' -Raw -ErrorAction SilentlyContinue).Trim().ToLower()
    }}
    $__wb = if ($script:__Win11WorldMap.ContainsKey($__wt)) {{ $script:__Win11WorldMap[$__wt] }} else {{ @('[WORLD]', 'Gray', '// WIN11 THEME WORLDS') }}
    Write-Host ''
    Write-Host ('  ' + $__wb[2]) -ForegroundColor $__wb[1]
    Write-Host ('  ' + ('-' * $__wb[2].Length)) -ForegroundColor DarkGray
}}
function global:prompt {{
    $t = 'berserk'
    if (Test-Path '{active_file_ps}') {{
        $t = (Get-Content '{active_file_ps}' -Raw -ErrorAction SilentlyContinue).Trim().ToLower()
    }}
    $b = if ($script:__Win11WorldMap.ContainsKey($t)) {{ $script:__Win11WorldMap[$t] }} else {{ @('[WORLD]', 'Gray', '') }}
    Write-Host ($b[0] + ' ') -NoNewline -ForegroundColor $b[1]
    Write-Host (Get-Location).Path -NoNewline -ForegroundColor Gray
    return ' > '
}}
{PS_FENCE_END}
"""
    pattern = re.compile(re.escape(PS_FENCE_START) + r".*?" + re.escape(PS_FENCE_END) + r"\r?\n?", re.DOTALL)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    for prof_path, bak_path in _get_ps_profile_targets():
        try:
            prof_path.parent.mkdir(parents=True, exist_ok=True)
            if not bak_path.exists():
                if prof_path.exists():
                    shutil.copy2(prof_path, bak_path)
                else:
                    bak_path.write_text("", encoding="utf-8")
            existing = prof_path.read_text(encoding="utf-8", errors="ignore") if prof_path.exists() else ""
            cleaned = re.sub(pattern, "", existing).rstrip()
            final_txt = (cleaned + "\n\n" + block) if cleaned else block
            prof_path.write_text(final_txt, encoding="utf-8")
        except Exception as e:
            print(f"Skipped profile {prof_path}: {e}")
    print("Updated dynamic World PowerShell prompts (PS 5.1 & PS 7+).")


def revert_dynamic_ps_prompt():
    pattern = re.compile(re.escape(PS_FENCE_START) + r".*?" + re.escape(PS_FENCE_END) + r"\r?\n?", re.DOTALL)
    for prof_path, bak_path in _get_ps_profile_targets():
        if bak_path.exists():
            content = bak_path.read_text(encoding="utf-8", errors="ignore")
            if content.strip():
                prof_path.parent.mkdir(parents=True, exist_ok=True)
                prof_path.write_text(content, encoding="utf-8")
            elif prof_path.exists():
                prof_path.unlink(missing_ok=True)
            print(f"Restored original PowerShell profile ({prof_path.parent.name}).")
        elif prof_path.exists():
            existing = prof_path.read_text(encoding="utf-8", errors="ignore")
            cleaned = re.sub(pattern, "", existing).strip()
            if cleaned:
                prof_path.write_text(cleaned + "\n", encoding="utf-8")
            else:
                prof_path.unlink(missing_ok=True)
    _revert_ps_execution_policy()


def main():
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "berserk"
    if cmd in THEME_META:
        backup_extras_once()
        ACTIVE_THEME_FILE.write_text(cmd, encoding="utf-8")
        apply_sounds(cmd)
        apply_extra_icons_and_folders(cmd)
        apply_terminal_theme(cmd)
        apply_editor_theme(VSCODE_SETTINGS, "VS Code", cmd)
        apply_editor_theme(CURSOR_SETTINGS, "Cursor", cmd)
        install_dynamic_ps_prompt()
        notify_shell()
    elif cmd == "revert":
        if not EXTRAS_BACKUP_FILE.exists():
            print("No extras backup found; nothing to revert.")
            return
        backup = json.loads(EXTRAS_BACKUP_FILE.read_text(encoding="utf-8"))
        revert_sounds(backup)
        revert_extra_icons_and_folders(backup)
        revert_apps(backup)
        revert_dynamic_ps_prompt()
        notify_shell()
    else:
        print("Usage: python world_extras.py [berserk|winter|doom|daredevil|tva|onepiece|inscryption|revert]")
        sys.exit(1)


if __name__ == "__main__":
    main()
