r"""Stop a DeepSeek Harness (DSH) worker that is out of control, from the Director's own tools (5.0.0, KI-030).

DSH has no tool that interrupts or archives a subagent, and the old text sent the user to the GUI's Stop button. This
tool does what a tool can do, then names the two DSH tool calls the Director makes itself; nothing is left to the user.

  python -I -X utf8 <D>/adapters/deepseek/dsh_stop.py WO-012 --worktree <its worktree> [--director <D>]
         [--reason TEXT] [--pause] [--session ID ...] [--log-root DIR] [--cache-root DIR] [--events FILE ...]
         [--dry-run] [--json]

  1. processes  every running process whose command line names the worker's worktree (the folder, not a longer
                name that starts with it) or, when psutil is installed, whose working folder is in it, is ended with
                its whole tree by the base `tools/pause_ctl.py stop --root PID --pid-file <D>/dsh_stop.pids`, which
                ends only the PIDs listed there, checks that they are gone and logs it in <D>/stop_tree.log. This
                command and the processes that started it are never ended (the Director's shell names the worktree
                too). Long builds, servers and test loops stop here.
  2. jobs       the worker's DSH background jobs that are still open (a job/registered event with no job/settled in
                the worker's session log, found by --session or by the session whose cwd is the worktree) are listed;
                the Director ends each with the DSH tool `job_kill` (printed as NEXT lines).
  3. message    the NEXT line `send_message` asks the worker to stop where it is, write RESUME_STATE.md and wait.
  4. --pause    also turns the project's pause flag on (base `pause_ctl.py on`): dsh_dispatch starts nothing new and
                dsh_guard prints BLOCK for every command until `pause_ctl.py off` (dsh_guard is a self-check; DSH
                itself does not hold a command back). Use it when the worker keeps acting after the message; it
                pauses the other workers too.
  5. record     one line `STOP_WORKER <WO> ...` in <D>/DIRECTOR_LOG.md.
--dry-run lists what would be ended and changes nothing.

What it cannot do: end the subagent's model loop itself (no DSH tool for that), or make DSH hold back the commands of
a worker that ignores the message and the pause flag; report that plainly. The GUI's Stop is not part of this
procedure.

Last line `DSH_STOP: DONE|REMAINING|DRY_RUN|NOT_RUN order=<WO> processes=<n> remaining=<n> jobs_open=<n> pause=on|off`.
Exit 0 done (or dry run), 1 a process remains, 2 cannot run (no worktree, the base tool failed to start).
Standard library only, Python 3.9 or later.
"""
import argparse
import datetime
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
AUDIT = None  # a loaded dsh_audit module to use instead of loading one (the self-test's plain-log stand-in)
TIMEOUT = 180


def load_path(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def base_tool(name):
    return HERE.parent.parent / "tools" / f"{name}.py"


def path_pattern(folder):
    """A case-blind regex for folder in a command line, / or \\ between parts, not a longer name after it."""
    parts = [re.escape(p) for p in re.split(r"[\\/]+", str(folder)) if p]
    return r"(?i)" + r"[\\/]+".join(parts) + r"(?=[\\/\"' ]|$)"


def spellings(given, resolved):
    """5.0.1 (KI-279): the worktree as given (absolute), resolved and, on Windows, by its 8.3 short name; each once."""
    forms = [os.path.abspath(str(given)), str(resolved)]
    if os.name == "nt":
        try:
            import ctypes  # noqa: PLC0415
            buf = ctypes.create_unicode_buffer(1024)
            if ctypes.windll.kernel32.GetShortPathNameW(str(resolved), buf, 1024):
                forms.append(buf.value)
        except (OSError, AttributeError, ValueError):
            pass
    return list(dict.fromkeys(forms))


def cwd_inside(pid, folder):
    """Whether the process works in folder or below it (needs psutil; False when it is missing or access is denied)."""
    try:
        import psutil  # noqa: PLC0415
        cwd = pathlib.Path(psutil.Process(pid).cwd()).resolve()
    except Exception:  # noqa: BLE001 - no psutil, gone, or not ours to read
        return False
    # 5.0.1 (KI-279): the folder resolved too, so a Windows short name (the CI runner's RUNNER~1) matches its long name
    folder = pathlib.Path(folder).resolve()
    return cwd == folder or folder in cwd.parents


def ancestors(pid, procs):
    """pid and every parent above it in the process table."""
    found = set()
    while pid in procs and pid not in found:
        found.add(pid)
        pid = procs[pid][0]
    return found


def open_jobs(audit, args, warnings):
    """[(session id, job id, kind, label)] of the worker's jobs registered and not settled."""
    if args.events:
        query = argparse.Namespace(events=args.events, session=args.session, project_dir=[], since=None, until=None,
                                   log_root=None, cache_root=None)
    else:
        query = argparse.Namespace(events=None, session=args.session,
                                   project_dir=[] if args.session else [str(args.worktree)], since=None, until=None,
                                   log_root=args.log_root, cache_root=args.cache_root)
    jobs = []
    for header_id, _, events in audit.event_sources(query, warnings, [], keep=lambda event: str(event.get("type")).startswith("job/")):
        _, _, _, worker, _ = audit.header_info(events, header_id)
        if not worker and not args.session:
            continue
        registered, settled = {}, set()
        for event in events:
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            job = data.get("jobId")
            if not isinstance(job, str):
                continue
            if event.get("type") == "job/registered":
                registered[job] = (str(data.get("kind") or ""), str(data.get("label") or "")[:80])
            elif event.get("type") == "job/settled":
                settled.add(job)
        jobs += [(header_id, job, kind, label) for job, (kind, label) in registered.items() if job not in settled]
    return jobs


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("order", help="the work order id (WO-012)")
    ap.add_argument("--worktree", required=True, help="the worker's worktree (the cwd it was started in)")
    ap.add_argument("--director", default="DIRECTOR", help="the DIRECTOR folder (logs go there)")
    ap.add_argument("--reason", default="out of control", help="why, for the log and the pause flag")
    ap.add_argument("--pause", action="store_true", help="also turn the project's pause flag on (every session)")
    ap.add_argument("--session", action="append", default=[], help="the worker's DSH session id or name")
    ap.add_argument("--log-root", "--sessions-root", dest="log_root", help="DSH session log root")
    ap.add_argument("--cache-root", help="DSH projection cache root")
    ap.add_argument("--events", nargs="+", metavar="FILE", help="plain JSONL event files instead of the logs (tests)")
    ap.add_argument("--settle", type=float, default=10.0, help="seconds pause_ctl stop waits for the processes")
    ap.add_argument("--dry-run", action="store_true", help="list what would be ended; change nothing")
    ap.add_argument("--json", action="store_true", help="print the result as one JSON line before the last line")
    args = ap.parse_args(argv)
    worktree = pathlib.Path(args.worktree)
    if not worktree.is_dir():
        print(f"DSH_STOP: NOT_RUN order={args.order} no worktree at {worktree}")
        return 2
    args.worktree = worktree.resolve()
    director = pathlib.Path(args.director)
    pause_ctl = load_path(base_tool("pause_ctl"), "dsh_stop_pause_ctl")
    # 5.0.1 (KI-279): a command line may name the worktree by its long name, as given, or by its Windows short name
    # (the CI runner's RUNNER~1); each spelling counts
    pattern = "|".join("(?:" + path_pattern(form)[4:] + ")" for form in spellings(worktree, args.worktree))
    pattern = "(?i)" + pattern
    procs = pause_ctl.snapshot()
    mine = ancestors(os.getpid(), procs)
    roots = sorted(pid for pid, row in procs.items() if pid not in mine and pid > 4
                   and (re.search(pattern, row[3] or "") or cwd_inside(pid, args.worktree)))
    top = [pid for pid in roots if procs[pid][0] not in roots]  # the tree kill takes the children
    for pid in top:
        print(f"  PROCESS {pid} {pause_ctl.clean(procs[pid][2])} {pause_ctl.clean(procs[pid][3])[:100]}")
    warnings = []
    audit = AUDIT or load_path(HERE / "dsh_audit.py", "dsh_stop_audit")
    try:
        jobs = open_jobs(audit, args, warnings)
        jobs_note = ""
    except Exception as error:  # noqa: BLE001 - no logs, no Node: the processes and the message still go ahead
        jobs, jobs_note = [], f" (jobs not read: {pause_ctl.clean(str(error))[:120]})"
    for session, job, kind, label in jobs:
        print(f"  JOB {job} {kind} session={session} {label}")
    stopped, remaining, code = 0, 0, 0
    pause = "off"
    if args.dry_run:
        state = "DRY_RUN"
    else:
        director.mkdir(parents=True, exist_ok=True)
        if top:
            pid_file = director / "dsh_stop.pids"
            pid_file.write_text(f"# {args.order} {args.worktree.name}\n" + "".join(f"{pid}\n" for pid in top),
                                encoding="utf-8")
            done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(base_tool("pause_ctl")), "stop",
                                   *[x for pid in top for x in ("--root", str(pid))], "--pid-file", str(pid_file),
                                   "--log", str(director / "stop_tree.log"), "--settle", str(args.settle)],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                                  errors="replace", timeout=TIMEOUT, stdin=subprocess.DEVNULL)
            out = done.stdout or ""
            print("\n".join("  " + line for line in out.strip().splitlines()))
            line = next((x for x in out.splitlines() if x.startswith("STOP: ")), "")
            if not line:
                print(f"DSH_STOP: NOT_RUN order={args.order} pause_ctl stop gave no STOP line (exit {done.returncode})")
                return 2
            found = dict(re.findall(r"(\w+)=(\d+)", line))
            stopped, remaining = int(found.get("stopped", 0)), int(found.get("remaining", 0))
        if args.pause:
            done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(base_tool("pause_ctl")), "on", "--director",
                                   str(director), "--by", "Director", "--reason",
                                   f"{args.order} stopped: {args.reason}"], stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=TIMEOUT,
                                  stdin=subprocess.DEVNULL)
            pause = "on" if done.returncode == 0 else "failed"
            print("  " + (done.stdout or "").strip().replace("\n", "\n  "))
        stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        with open(director / "DIRECTOR_LOG.md", "a", encoding="utf-8", newline="\n") as log:
            log.write(f"STOP_WORKER {args.order} at={stamp} processes={stopped} remaining={remaining} "
                      f"jobs_open={len(jobs)} pause={pause} reason={pause_ctl.clean(args.reason)[:120]}\n")
        state = "REMAINING" if remaining else "DONE"
        code = 1 if remaining else 0
    for session, job, _, _ in jobs:
        print(f"NEXT: job_kill({{job_id: \"{job}\", reason: \"{args.order} stopped by the Director\"}})")
    print(f"NEXT: send_message to the worker of {args.order}: stop now, leave the files as they are, write "
          "RESUME_STATE.md, reply STOPPED and wait")
    if not args.pause:
        print("NEXT: if it keeps acting, run this again with --pause (every session's commands are refused until "
              "pause_ctl.py off)")
    for note in warnings[:3]:
        print(f"  ~ {note}")
    result = {"state": state, "order": args.order, "processes": [*top], "stopped": stopped, "remaining": remaining,
              "jobs_open": [job for _, job, _, _ in jobs], "pause": pause}
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    print(f"DSH_STOP: {state} order={args.order} processes={len(top)} remaining={remaining} jobs_open={len(jobs)} "
          f"pause={pause}{jobs_note}")
    return code


if __name__ == "__main__":
    sys.exit(main())
