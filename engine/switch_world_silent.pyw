r"""
Silent headless world switcher invoked by Windows Task Scheduler for Day/Night Auto-World.
Runs completely windowless (0 MB RAM left behind once switched).
Usage: pythonw.exe engine\switch_world_silent.pyw --world berserk
"""

import ctypes
from pathlib import Path
import subprocess
import sys

ENGINE_DIR = Path(__file__).resolve().parent
ROOT_DIR = ENGINE_DIR.parent
VALID = {"berserk", "winter", "doom", "daredevil", "tva", "onepiece", "inscryption", "sekiro", "eldenring"}
SWITCH_MUTEX = "Local\\Win11ThemeWorlds_SwitchMutex_v1"
ERROR_ALREADY_EXISTS = 183


def run_hidden(cmd):
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    subprocess.run(cmd, cwd=str(ROOT_DIR), startupinfo=si, capture_output=True)


def main():
    world = None
    if "--world" in sys.argv:
        idx = sys.argv.index("--world")
        if idx + 1 < len(sys.argv):
            world = sys.argv[idx + 1].lower()
    if world not in VALID:
        return

    # Prevent overlapping concurrent world switches (zero process/hook storms on rapid clicks!)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    hmtx = k32.CreateMutexW(None, False, SWITCH_MUTEX)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        if hmtx:
            k32.CloseHandle(hmtx)
        return

    try:
        py = str(Path(sys.executable).with_name("python.exe"))
        pyw = str(Path(sys.executable).with_name("pythonw.exe"))
        if not Path(pyw).exists():
            pyw = py

        run_hidden([py, str(ENGINE_DIR / "cursor_vfx.pyw"), "--stop"])
        run_hidden([py, str(ENGINE_DIR / "taskbar_studio.py"), "sync-icons", world, "--no-restart"])
        run_hidden(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE_DIR / "apply_world.ps1"), "-World", world])
        run_hidden([py, str(ENGINE_DIR / "world_extras.py"), world])
        run_hidden([py, str(ENGINE_DIR / "cursor_manager.py"), world])

        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        if "--portal" in sys.argv and (ENGINE_DIR / "portal_transition.pyw").exists():
            subprocess.Popen([pyw, str(ENGINE_DIR / "portal_transition.pyw"), "--theme", world], cwd=str(ROOT_DIR), creationflags=flags)

        want_vfx = "--vfx" in sys.argv
        want_amb = "--ambient" in sys.argv
        if want_vfx or want_amb:
            vargs = [pyw, str(ENGINE_DIR / "cursor_vfx.pyw"), "--theme", world]
            if want_amb:
                vargs.append("--ambient")
            if not want_vfx:
                vargs.append("--no-cursor-vfx")
            subprocess.Popen(vargs, cwd=str(ROOT_DIR), creationflags=flags)
    finally:
        if hmtx:
            k32.CloseHandle(hmtx)


if __name__ == "__main__":
    main()
