r"""
Zero-RAM Day/Night Auto-World Scheduler (schedule_worlds.py)
------------------------------------------------------------
Uses Windows' built-in Task Scheduler (schtasks.exe) so 0 MB RAM runs in the background.

Usage:
  python schedule_worlds.py enable --day onepiece --day-time 07:00 --night berserk --night-time 20:00
  python schedule_worlds.py disable
  python schedule_worlds.py status
"""

import json
from pathlib import Path
import subprocess
import sys

ENGINE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = ENGINE_DIR / "backups" / "schedule_config.json"
TASK_DAY = "Win11ThemeWorlds_Day"
TASK_NIGHT = "Win11ThemeWorlds_Night"
VALID = ("berserk", "winter", "doom", "daredevil", "tva", "onepiece", "inscryption", "sekiro", "eldenring")


def get_pythonw() -> str:
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return str(pyw if pyw.exists() else Path(sys.executable))


def run_schtasks(args: list[str]):
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return subprocess.run(["schtasks"] + args, startupinfo=si, capture_output=True, text=True)


def enable_schedule(day_world: str, day_time: str, night_world: str, night_time: str):
    if day_world not in VALID or night_world not in VALID:
        raise ValueError("Invalid world name.")

    pyw = get_pythonw()
    script = str(ENGINE_DIR / "switch_world_silent.pyw")

    for task_name, world, hhmm in (
        (TASK_DAY, day_world, day_time),
        (TASK_NIGHT, night_world, night_time),
    ):
        tr = f'"{pyw}" "{script}" --world {world}'
        res = run_schtasks(["/Create", "/F", "/SC", "DAILY", "/TN", task_name, "/ST", hhmm, "/TR", tr])
        if res.returncode != 0:
            raise RuntimeError(f"Failed creating task {task_name}: {res.stderr or res.stdout}")

    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps({
        "enabled": True,
        "day_world": day_world,
        "day_time": day_time,
        "night_world": night_world,
        "night_time": night_time,
    }, indent=2), encoding="utf-8")
    print(f"Scheduled Day ({day_world} @ {day_time}) and Night ({night_world} @ {night_time}) via Windows Task Scheduler (0 MB RAM).")


def disable_schedule():
    for task_name in (TASK_DAY, TASK_NIGHT):
        run_schtasks(["/Delete", "/F", "/TN", task_name])
    if CONFIG_FILE.exists():
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        cfg["enabled"] = False
        CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print("Disabled Day/Night Auto-World scheduled tasks cleanly.")


def get_status() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"enabled": False, "day_world": "onepiece", "day_time": "07:00", "night_world": "berserk", "night_time": "20:00"}


if __name__ == "__main__":
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "status"
    if cmd == "enable":
        args = sys.argv[2:]
        def arg(flag, default):
            return args[args.index(flag) + 1] if flag in args and args.index(flag) + 1 < len(args) else default
        enable_schedule(
            arg("--day", "onepiece").lower(),
            arg("--day-time", "07:00"),
            arg("--night", "berserk").lower(),
            arg("--night-time", "20:00"),
        )
    elif cmd == "disable":
        disable_schedule()
    elif cmd == "status":
        print(json.dumps(get_status()))
    else:
        print("Usage: python schedule_worlds.py [enable|disable|status]")
        sys.exit(1)
