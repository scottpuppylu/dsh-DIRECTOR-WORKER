r"""Make sure the DeepSeek Harness (DSH) desktop app is open at WAKE_AT, without asking the user (5.0.0, KI-029).

A wake scheduled with DSH's schedule_create reaches the session only while the desktop app is open (closed: the
latest missed message is sent when it opens). The old fallback asked the user to set up the system scheduler by hand.
This tool does that step itself: one one-time system task that opens DSH at WAKE_AT, recorded so that only the tasks
it made are ever removed.

  python -I -X utf8 <D>/adapters/deepseek/dsh_wake.py arm --wake-at 2026-12-12T15:30:00+08:00 [--director <D>]
  python -I -X utf8 <D>/adapters/deepseek/dsh_wake.py list [--director <D>]
  python -I -X utf8 <D>/adapters/deepseek/dsh_wake.py disarm (--task NAME | --all) [--director <D>]

arm     WAKE_AT is the time stop_gate.py wake wrote (ISO 8601; with no offset it is local time). It must be in the
        future and within --max-days (default 8). The task (name DW-dsh-wake-<yyyymmdd-HHMMSS>) runs once, only while
        the user is signed in (no password is stored), also later if the PC was asleep at that time, opens
        --open (default dsh://open, the URL the DSH installer registers; it opens or focuses the app) and deletes
        itself an hour after its time. The record is <D>/dsh_wake.json.
list    the recorded tasks, each with its time and whether that time has passed.
disarm  removes a recorded task (or all of them) and its record. A name this tool did not record is refused: it never
        removes a task someone else made.

The scheduler is Windows `schtasks.exe` (Create /XML, so the time does not depend on the system's date format).
DSH_WAKE_SCHTASKS (a JSON list, e.g. ["python", "stub.py"]) replaces it: the self-test uses a stand-in and never makes
a real task. On a system without schtasks the result is NOT_RUN (the schedule_create wake still works while the app is
open).

What this does not do: open the app is all it does. A wake needs the schedule_create message too; with the schedule
tools turned off (DSH `minimal` preset) opening the app does not continue the work by itself (README, 未實測).

Last line `DSH_WAKE: ARMED|LISTED|DISARMED|FAIL|NOT_RUN ...`. Exit 0 done, 1 the scheduler failed or the name is
not ours, 2 cannot run (bad time, no schtasks, a record that cannot be read).
Standard library only, Python 3.9 or later.
"""
import argparse
import datetime
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

PREFIX = "DW-dsh-wake-"
RECORD = "dsh_wake.json"
TIMEOUT = 60
TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>{description}</Description></RegistrationInfo>
  <Triggers>
    <TimeTrigger>
      <StartBoundary>{start}</StartBoundary>
      <EndBoundary>{end}</EndBoundary>
      <Enabled>true</Enabled>
    </TimeTrigger>
  </Triggers>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <DeleteExpiredTaskAfter>PT1H</DeleteExpiredTaskAfter>
    <ExecutionTimeLimit>PT5M</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>{command}</Command><Arguments>{arguments}</Arguments></Exec>
  </Actions>
</Task>
"""


class CannotRun(Exception):
    """exit 2"""


def scheduler():
    """The scheduler command (a list), or None when this system has none."""
    custom = os.environ.get("DSH_WAKE_SCHTASKS")
    if custom:
        try:
            command = json.loads(custom)
        except ValueError as error:
            raise CannotRun(f"DSH_WAKE_SCHTASKS is not a JSON list: {error}") from error
        if not (isinstance(command, list) and command and all(isinstance(x, str) for x in command)):
            raise CannotRun("DSH_WAKE_SCHTASKS is not a JSON list of strings")
        return command
    if os.name != "nt":
        return None
    found = shutil.which("schtasks")
    return [found] if found else None


def call(command, args):
    done = subprocess.run(command + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                          timeout=TIMEOUT)
    return done.returncode, done.stdout.decode("utf-8", "replace").strip()


_BASE_RUNTIME = []


def base_runtime():
    """The base tools/_runtime.py (two folders up), loaded once."""
    if not _BASE_RUNTIME:
        path = pathlib.Path(__file__).resolve().parent.parent.parent / "tools" / "_runtime.py"
        spec = importlib.util.spec_from_file_location("dsh_wake_base_runtime", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _BASE_RUNTIME.append(module)
    return _BASE_RUNTIME[0]


def parse_time(text):
    """A local-time datetime with tzinfo from an ISO 8601 text: the base tools/_runtime.parse_iso with local=True
    (5.0.0 C2W, BASE_PULLBACK_B2; Z, +hh:mm and a fraction of any length work on Python 3.9 too, no zone = local)."""
    moment = base_runtime().parse_iso(text, local=True)
    if moment is None:
        raise CannotRun(f"--wake-at {text!r} is not an ISO 8601 time")
    return moment.astimezone()


def record_path(a):
    return pathlib.Path(a.record) if a.record else pathlib.Path(a.director) / RECORD


def read_record(path):
    if not path.is_file():
        return {"schema": "dw-dsh-wake/1", "tasks": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CannotRun(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise CannotRun(f"{path} is not a dsh_wake record")
    return data


def write_record(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def open_action(url):
    """(command, arguments) of the task action that opens url (the default browser handler for dsh://)."""
    if url.lower().endswith(".exe"):
        return url, ""
    return "explorer.exe", f'"{url}"'


def cmd_arm(a, command):
    moment = parse_time(a.wake_at)
    now = datetime.datetime.now().astimezone()
    if moment <= now:
        raise CannotRun(f"--wake-at {moment.isoformat(timespec='seconds')} is not in the future (now "
                        f"{now.isoformat(timespec='seconds')}); run stop_gate.py wake again for a new WAKE_AT")
    if moment - now > datetime.timedelta(days=a.max_days):
        raise CannotRun(f"--wake-at is more than {a.max_days} days away; a wake is for the next reset or poll")
    name = PREFIX + moment.strftime("%Y%m%d-%H%M%S")
    path = record_path(a)
    data = read_record(path)
    if any(task.get("name") == name for task in data["tasks"]):
        print(f"  KEPT {name}: already recorded for this time")
        print(f"DSH_WAKE: ARMED task={name} at={moment.isoformat(timespec='seconds')} new=0")
        return 0
    program, arguments = open_action(a.open)
    start = moment.replace(tzinfo=None).isoformat(timespec="seconds")
    end = (moment + datetime.timedelta(minutes=30)).replace(tzinfo=None).isoformat(timespec="seconds")
    xml = TASK_XML.format(description=escape(f"DIRECTOR-WORK: open DeepSeek Harness once at WAKE_AT so the "
                                             f"schedule_create wake is delivered ({a.why})"),
                          start=start, end=end, command=escape(program), arguments=escape(arguments))
    folder = pathlib.Path(tempfile.mkdtemp(prefix="dsh-wake-"))
    try:
        xml_file = folder / "task.xml"
        xml_file.write_text(xml, encoding="utf-16")
        code, out = call(command, ["/Create", "/TN", name, "/XML", str(xml_file)])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if code != 0:
        print(f"  SCHEDULER exit {code}: {out[-300:]}")
        print(f"DSH_WAKE: FAIL task={name} scheduler exit {code} (nothing recorded)")
        return 1
    data["tasks"].append({"name": name, "wake_at": moment.isoformat(timespec="seconds"), "open": a.open,
                          "why": a.why, "armed_at": now.isoformat(timespec="seconds")})
    write_record(path, data)
    print(f"  TASK {name} runs once at {start} local, opens {a.open}, removes itself an hour later")
    print(f"DSH_WAKE: ARMED task={name} at={moment.isoformat(timespec='seconds')} new=1 record={path.name}")
    return 0


def cmd_list(a):
    data = read_record(record_path(a))
    now = datetime.datetime.now().astimezone()
    for task in data["tasks"]:
        passed = parse_time(task.get("wake_at", "1970-01-01T00:00:00+00:00")) <= now
        print(f"  {task.get('name')} at={task.get('wake_at')} {'passed' if passed else 'pending'}")
    print(f"DSH_WAKE: LISTED tasks={len(data['tasks'])}")
    return 0


def not_there(command, name):
    """Does the scheduler answer, and know no task NAME? Asked again after a /Delete that failed (6.0.0+ds.13, KI-404): the words of
    its message depend on the language of the system. A scheduler that answers nothing at all says nothing about the task."""
    return call(command, ["/Query", "/TN", name])[0] != 0 and call(command, ["/Query"])[0] == 0


def cmd_disarm(a, command):
    path = record_path(a)
    data = read_record(path)
    names = [task.get("name") for task in data["tasks"]]
    if not a.all and a.task not in names:
        print(f"DSH_WAKE: FAIL {a.task} is not a task this tool recorded in {path.name}; not removed")
        return 1
    chosen = names if a.all else [a.task]
    left, problems = [], 0
    for task in data["tasks"]:
        if task.get("name") not in chosen:
            left.append(task)
            continue
        code, out = call(command, ["/Delete", "/TN", task["name"], "/F"])
        gone = code == 0 or not_there(command, task["name"])
        print(f"  {'REMOVED' if gone else 'KEPT'} {task['name']}" + ("" if gone else f": exit {code} {out[-200:]}"))
        if gone:
            continue
        left.append(task)
        problems += 1
    data["tasks"] = left
    write_record(path, data)
    print(f"DSH_WAKE: {'DISARMED' if not problems else 'FAIL'} removed={len(chosen) - problems} left={len(left)}")
    return 1 if problems else 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    for name in ("arm", "list", "disarm"):
        p = sub.add_parser(name)
        p.add_argument("--director", default="DIRECTOR", help="the DIRECTOR folder (the record is <D>/dsh_wake.json)")
        p.add_argument("--record", help="the record file instead of <D>/dsh_wake.json")
        if name == "arm":
            p.add_argument("--wake-at", required=True, help="WAKE_AT from stop_gate.py wake (ISO 8601)")
            p.add_argument("--open", default="dsh://open", help="what the task opens (default dsh://open)")
            p.add_argument("--why", default="usage poll", help="a few words for the task description")
            p.add_argument("--max-days", type=float, default=8.0, help="the latest WAKE_AT allowed (default 8 days)")
        if name == "disarm":
            which = p.add_mutually_exclusive_group(required=True)
            which.add_argument("--task", help="the recorded task name")
            which.add_argument("--all", action="store_true", help="every recorded task")
    a = ap.parse_args(argv)
    try:
        if a.action == "list":
            return cmd_list(a)
        command = scheduler()
        if command is None:
            print("DSH_WAKE: NOT_RUN no schtasks on this system; the schedule_create wake still reaches the session "
                  "while the DSH app is open")
            return 2
        return cmd_arm(a, command) if a.action == "arm" else cmd_disarm(a, command)
    except CannotRun as error:
        print(f"DSH_WAKE: NOT_RUN {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
