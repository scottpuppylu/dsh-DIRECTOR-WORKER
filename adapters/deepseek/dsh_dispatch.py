r"""The dispatch step of the DeepSeek Harness (DSH) director (R6 since 3.0.0-ds.8; 4.0.0 gates since ds.9).

DSH has no hook before a tool call, so nothing stops a `subagent` call by itself. The director runs this tool first,
every time it starts a worker, and calls `subagent` only after it printed GO:

  python -I -X utf8 <REPO>/DIRECTOR/adapters/deepseek/dsh_dispatch.py <REPO>/DIRECTOR/orders/WO-012.md --prompt P.md
  python -I -X utf8 <REPO>/DIRECTOR/adapters/deepseek/dsh_dispatch.py ORDER --prompt P.md --repo <REPO> [--branch B]
         [--base REF] [--root DIR] [--brief BRIEF.md] [--snapshot DIR] [--timeout S] [--tools-dir DIR]
         [--pause-flag F] [--rounds OLD NEW ...] [--config director_work.json] [--usage-file F] [--heavy]

The check-in comes first (6.0.0+ds.13, KI-405): `dsh_audit.py checkin` prints the reminders that wait for the Director, so they
arrive also when nobody ran closeout. It never stops a dispatch; when it could not look it says NOT_CHECKED and why.

4.0.0 gates first (DSH has no hook, so these stand in for the base PreToolUse / UserPromptSubmit hooks; each blocked
case prints its reason and a NEXT line):
  0. pause   (N1) the pause flag exists: --pause-flag, or the one pause_ctl.py on writes in the DIRECTOR folder of the
             order (the folder above orders/, or the order's own folder). Nothing new starts while paused.
  1. lang    (P-LANG) --prompt is the dispatch prompt (the text pasted into `subagent`); its first non-empty line
             must be `LANG: <language>`. No --prompt, an unreadable prompt or no LANG line blocks. The LOG line
             carries lang=.
  2. rounds  (R-05, DW6) tools/round_check.py --across with the --rounds files or folders (oldest first). An order
             whose CONTINUES_ROUNDS_OF names defects needs --rounds; a 4th round with no root-cause study (round_check
             exit 1) blocks. No CONTINUES_ROUNDS_OF (or NONE) and no --rounds: SKIP.
  3. usage   (N3) tools/usage_line.py check (--config / --usage-file). STOP (>= the stop line, default 85%) blocks heavy
             work: HEAVY_RESOURCE in the order not 無 / NONE (an unfilled <...> counts as heavy), or --heavy. Light
             work at STOP and any work at WRAP_UP get a NOTE. UNKNOWN usage (DSH has no official quota percent:
             USAGE_UNKNOWN) never blocks, as in the base. A config usage_line cannot read blocks.
Then, each as its own process with a time limit, reading only their exit codes and output lines:
  4. tools/spec_gate.py check --brief BRIEF   the spec gate (BRIEF.md found as gate_check.py --hash finds it:
                                              beside the order, or DIRECTOR/BRIEF.md for an order in orders/)
  -  tools/dispatch_check.py --order ORDER --dup <its title> --review-request PROMPT   reminders only: what is there already
                                              (attached to the order, so before the hash), an order number that is taken,
                                              similar open work, a verdict in a review request (6.0.0+ds.13)
  5. tools/gate_check.py --hash ORDER         the order hash and its DISPATCH line (gate_check runs the spec gate
                                              again; with --snapshot it keeps the order for --order-history)
  6. with --repo: tools/worktree.py open REPO --order <WO-ID>   one isolated worktree for this worker (it runs the
                                              spec gate a third time before git makes anything)
A step passes only on exit code 0 with the line it must print (step 5: exactly one DISPATCH line; step 6: a
WORKER_WORKTREE line). A step that times out, cannot start, is killed, exits non-zero or prints no such line blocks:
no result is never a pass. A file that is not a work order blocks too.

Prints the steps, then
  DSH_DISPATCH: GO order=<WO-ID> rev=<n> sha=<64 hex> worktree=<path|none>
  LOG: DISPATCH <WO-ID> rev=<n> sha=<64 hex> | lang=<tag>   copy into DIRECTOR_LOG.md (add class=.. effort=.. model=..)
  NEXT: subagent ...                                 what to put in the subagent call (cwd = the worktree)
or
  DSH_DISPATCH: BLOCKED step=<order|pause|lang|rounds|usage|spec_gate|hash|worktree> reason=<...>
  NEXT: <what to do before trying again>
Exit 0 GO, 1 BLOCKED, 2 usage error. Standard library only. An output that is cut says how many lines more there are and which
file below <DIRECTOR>/.dw_state/dsh_out holds all of them; else only the tools of the steps write something.

This is a guard against slips, not a security boundary: DSH can still call `subagent` without running this tool, and
an agent can run `spec_gate.py approve` itself (on Claude Code a hook blocks that; DSH has none). The checks after the
fact catch a dispatch with no DISPATCH line: `dispatch_check.py --log` and `gate_check.py --match --dispatch-log` fail,
and the `dsh_audit.py build` log has every subagent call of the session (tool=subagent).
"""
import argparse
import glob
import importlib.util
import math
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
DISPATCH_LINE = re.compile(r"^[ \t]*DISPATCH[ \t]+(\S+)[ \t]+rev=(\d+)[ \t]+sha=([0-9a-fA-F]{64})(?:[ \t]*\|[ \t]*(ACK_BY=\S+))?[ \t\r]*$", re.M)
WORKTREE_LINE = re.compile(r"^WORKER_WORKTREE:[ \t]+([^\r\n]+?)[ \t]+branch=", re.M)
ORDER_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*-\d+[A-Za-z0-9_-]*$")
LANG_LINE = re.compile(r"^LANG[ \t]*:[ \t]*([A-Za-z][A-Za-z0-9_-]*)[ \t]*$")
ORDER_FIELD = r"^[ \t]*{}[ \t]*[:=][ \t]*(.*?)[ \t]*(?:#.*)?$"
LIGHT = {"無", "无", "none", "no", "-", "n/a", "na"}
USAGE_STATE = re.compile(r"^USAGE_LINE:[ \t]+(OK|WRAP_UP|STOP|UNKNOWN|INVALID)\b", re.M)


def tools_dir(given=None):
    """The base tools/ folder: --tools-dir, else two folders up (the same in the repo and in an installed DIRECTOR/)."""
    return pathlib.Path(given) if given else HERE.parent.parent / "tools"


def load(folder, name):
    spec = importlib.util.spec_from_file_location(f"dsh_dispatch_{name}", folder / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TIMEOUT_MAX = 86400.0  # seconds per step: one day (4.0.0+ds.9 review P2-1)


def run(cmd, timeout):
    """(exit code or None, output). None means no result: the program could not start, timed out or was killed by a
    signal (a negative return code on POSIX). The caller blocks on None, as on any code other than 0."""
    try:
        done = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        return None, f"timed out after {timeout}s " + (error.output or b"").decode("utf-8", "replace")[-400:]
    except OSError as error:
        return None, f"cannot start: {error}"
    out = done.stdout.decode("utf-8", "replace")
    code = done.returncode
    if not isinstance(code, int) or isinstance(code, bool) or code < 0:
        return None, f"killed (return code {code!r}) " + out[-400:]
    return code, out


def status(code):
    """The base rule (tools/_common.gate_status): PASS only for 0, INVALID for no code, FAIL otherwise."""
    if isinstance(code, bool) or not isinstance(code, int):
        return "INVALID"
    return "PASS" if code == 0 else "FAIL"


NEXT_STEP = {
    "pause": "wait until the user lifts the pause (pause_ctl.py off --director DIR); start nothing new meanwhile",
    "lang": "write `LANG: <the user's language>` as the first line of the dispatch prompt and pass it with --prompt",
    "rounds": "write the root-cause study (ROOT_CAUSE_STUDY.md, docs/07 section 4) and record it in FIX_ROUNDS before "
              "the next set; give --rounds with every RESUME_STATE of the defect, oldest first",
    "usage": "no new heavy work at the stop line: finish what runs, save RESUME_STATE, record the next wake time "
             "(stop_gate.py wake); dispatch it after the reset, or mark the order HEAVY_RESOURCE = 無 if it is light "
             "(its words say so already? read them and add --light \"why it needs no heavy resource\")",
}


def shown(out, home, name, last=12):
    """The last lines of a base tool's output, and every reminder or warning above them (6.0.0+ds.13: the base reminds in the
    middle of its output, for example of work that is already there, KI-340; cut off, the Director never saw it). What is
    left out is counted, with the file that has it all (6.0.0+ds.13, KI-405)."""
    rows = out.strip().splitlines()
    above = [row for row in rows[:-last] if row.lstrip().startswith(("~", "WARN", "NOTE", "REMIND", "HINT"))]
    return load(HERE, "dsh_session").capped(["  " + row for row in rows], last, home, name,
                                            ["  " + row for row in above[-12:] + rows[-last:]])


def checkin(py, a, home):
    """The lines of dsh_audit.py checkin for this project: said on top of every dispatch, never a reason to stop one."""
    config = a.config or next((str(home / name) for name in ("director_work.json",) if (home / name).is_file()), None)
    code, out = run(py + [str(HERE / "dsh_audit.py"), "checkin", "--cwd", os.getcwd()] + (["--config", config] if config else []), a.timeout)
    rows = out.strip().splitlines()
    if rows and rows[0].startswith("CHECKIN: "):
        return rows
    return [f"CHECKIN: NOT_CHECKED dsh_audit.py checkin gave no result (exit={code}): {' '.join(rows[-1:])[:200]}"]


SUMMARY = re.compile(r"^(?:[A-Z_]+: (?:OK|WARN)\b|ORDER_(?:NOT_)?LOOKED_AT: |ORDER_FIELDS |OK\s+order )")  # the base's own closing lines, no reminders


def dispatch_words(py, tools, order, text, a):
    """6.0.0+ds.13 (KI-405): the lines of the base dispatch_check.py on this order, its prompt and the open work. Reminders: the
    Director reads them and decides; nothing here blocks, and a check that did not run is said."""
    if not (tools / "dispatch_check.py").is_file():
        return [f"STEP dispatch_check: NOT_CHECKED no dispatch_check.py in {tools}"]
    home = director_folder(order)
    title = next((line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("# ")), "")
    cmd = py + [str(tools / "dispatch_check.py"), "--order", str(order), "--review-request", str(a.prompt)]
    cmd += ["--config", a.config] if a.config else []
    if title and not ORDER_ID.match(title):  # a bare number says nothing about the work
        cmd += ["--dup", title, "--resume", str(pathlib.Path(glob.escape(str(home))) / "**" / "RESUME_STATE.md")] \
            + (["--repo", a.repo] if a.repo else [])
    code, out = run(cmd, a.timeout)
    rows, fields, inside = [], [], False
    for row in out.splitlines():  # the base looks at the fields of the order too (6.0.0): said after what stands in the way of the work
        inside = row.startswith("ORDER_FIELDS ") or inside and row.startswith((" ", "OK "))
        if row.strip() and not SUMMARY.match(row):
            (fields if inside else rows).append(row)
    rows += fields
    kinds = {}
    for row in rows:  # one of each kind first: three lines about one prompt do not hide that the work is already open
        kinds.setdefault(" ".join(re.findall(r"\b[A-Z][A-Z_]{2,}\b", row)[:2]), row)
    first = sorted(kinds.values(), key=lambda row: "READ_AND_GO" in row)  # how to let one through comes after what there is
    picked = [*first, *(row for row in rows if row not in first)][:4]
    state = "NOT_CHECKED" if code not in (0, 1) else "REMIND" if rows else "OK"
    return [f"STEP dispatch_check: {state} exit={code} (the fields and checks of the order are gate_check.py --order's)"] \
        + load(HERE, "dsh_session").capped(["  " + row.strip() for row in rows], 4, home, order.stem + "-dispatch_check", ["  " + row.strip() for row in picked])


def blocked(step, reason, lines):
    lines.append(f"DSH_DISPATCH: BLOCKED step={step} reason={reason}")
    if step in NEXT_STEP:
        lines.append(f"NEXT: {NEXT_STEP[step]}")
    print("\n".join(lines))
    return 1


def order_field(text, name):
    """The value of `NAME = value` / `NAME: value` in the order (first one), or None without such a line."""
    found = re.search(ORDER_FIELD.format(re.escape(name)), text, re.M)
    return found.group(1).strip() if found else None


UNFILLED = "HEAVY_RESOURCE not filled in"


def is_heavy(value, flag):
    """--heavy, or a HEAVY_RESOURCE that is not 無 / NONE (an unfilled <...> placeholder counts as heavy)."""
    if flag:
        return True, "--heavy"
    if value is None:
        return False, "no HEAVY_RESOURCE line"
    word = value.split("|")[0].split("（")[0].split("(")[0].strip().lower()
    if value.startswith("<"):
        return True, UNFILLED
    return (False, f"HEAVY_RESOURCE={value}") if word in LIGHT else (True, f"HEAVY_RESOURCE={value}")


def prompt_lang(path):
    """(tag, None) from the first non-empty line `LANG: <tag>` of the dispatch prompt, or (None, why)."""
    if not path:
        return None, "no_prompt (give --prompt FILE: the dispatch prompt pasted into subagent)"
    try:
        text = pathlib.Path(path).read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        return None, f"prompt_unreadable:{type(error).__name__}"
    for line in text.splitlines():
        if line.strip():
            got = LANG_LINE.match(line.strip())
            return (got.group(1), None) if got else (None, "no_LANG_line (the first line is not `LANG: <tag>`)")
    return None, "prompt_empty"


def director_folder(order):
    """The DIRECTOR folder of an order: the folder above orders/, else the order's own folder."""
    return order.parent.parent if order.parent.name.lower() == "orders" else order.parent


def dispatch(a):
    tools = tools_dir(a.tools_dir)
    order = pathlib.Path(a.order)
    lines = []
    needed = ("spec_gate.py", "gate_check.py", "round_check.py", "usage_line.py")
    for name in needed + (("worktree.py",) if a.repo else ()):
        if not (tools / name).is_file():
            return blocked("order", f"tool_missing:{tools / name}", lines)
    if not order.is_file():
        return blocked("order", f"order_not_found:{order}", lines)
    try:
        gate = load(tools, "gate_check")
        text = order.read_bytes().decode("utf-8-sig")
        if not gate.is_order(text, order):
            return blocked("order", "not_a_work_order (no GOVERNANCE line, not in orders/, not named WO-<n>)", lines)
        brief = gate.find_brief(order, a.brief)
    except Exception as error:  # a broken tool or an unreadable order is no result
        return blocked("order", f"cannot_read:{type(error).__name__}", lines)
    py = [sys.executable, "-I", "-X", "utf8"]

    home = director_folder(order)
    lines += checkin(py, a, home)
    own = load(HERE, "dsh_guard").flag_of(home)
    given = pathlib.Path(a.pause_flag) if a.pause_flag else own
    flag = given if given.exists() else own  # --pause-flag adds one, it never hides the project's own
    if flag.exists():
        try:
            why = flag.read_text(encoding="utf-8", errors="replace").strip().splitlines()[:1]
        except OSError:
            why = []
        lines.append(f"STEP pause: FAIL flag={flag}")
        return blocked("pause", "paused" + (f" ({why[0][:120]})" if why else ""), lines)
    lines.append(f"STEP pause: PASS flag={flag} (not there)")

    lang, why = prompt_lang(a.prompt)
    if lang is None:
        lines.append("STEP lang: FAIL")
        return blocked("lang", why, lines)
    lines.append(f"STEP lang: PASS lang={lang}")

    continues = order_field(text, "CONTINUES_ROUNDS_OF")
    named = continues and not continues.startswith("<") and continues.strip().upper() != "NONE"
    if named and not a.rounds:
        lines.append(f"STEP rounds: FAIL CONTINUES_ROUNDS_OF={continues}")
        return blocked("rounds", "no_rounds (the order continues the rounds of a defect: give --rounds OLD NEW ...)",
                       lines)
    if a.rounds:
        code, out = run(py + [str(tools / "round_check.py"), "--across"] + [str(r) for r in a.rounds], a.timeout)
        lines.append(f"STEP rounds: {status(code)} exit={code}")
        lines += shown(out, home, order.stem + "-rounds")
        if status(code) != "PASS":
            return blocked("rounds", f"{status(code)} exit={code} (round_check --across: a 4th round with no "
                                     "root-cause study, or no RESUME_STATE)", lines)
    else:
        lines.append("STEP rounds: SKIP (no CONTINUES_ROUNDS_OF and no --rounds)")

    heavy, basis = is_heavy(order_field(text, "HEAVY_RESOURCE"), a.heavy)
    cmd = py + [str(tools / "usage_line.py"), "check"] + (["--config", a.config] if a.config else []) \
        + (["--usage-file", a.usage_file] if a.usage_file else [])
    code, out = run(cmd, a.timeout)
    state = USAGE_STATE.findall(out)
    state = state[-1] if state else None
    lines.append(f"STEP usage: {state or 'INVALID'} exit={code} heavy={'yes' if heavy else 'no'} ({basis})")
    lines += shown(out, home, order.stem + "-usage", 6)
    if code is None or state in (None, "INVALID") or (code != 0 and state != "STOP"):
        return blocked("usage", f"usage_line gave no result (exit={code}); fix --config / --usage-file", lines)
    if state == "STOP" and heavy:
        # 6.0.0+ds.13 (KI-404): only 無 / NONE is known as light; other words (不需要, 只讀檔) are read by the Director, never guessed here
        light = (a.light or "").strip()
        if a.heavy or basis == UNFILLED or not light:
            return blocked("usage", f"stop_line_heavy ({basis})", lines)
        lines.append(f"  read by the Director as light work: {light[:200]}")
    if state in ("STOP", "WRAP_UP"):
        lines.append(f"NOTE usage {state}: wrap up, start nothing heavy, save RESUME_STATE")

    code, out = run(py + [str(tools / "spec_gate.py"), "check", "--brief", str(brief)]
                    + (["--snapshot-dir", a.brief_snapshots] if a.brief_snapshots else []), a.timeout)
    lines.append(f"STEP spec_gate: {status(code)} exit={code}")
    lines += shown(out, home, order.stem + "-spec_gate")
    if status(code) != "PASS":
        return blocked("spec_gate", f"{status(code)} exit={code} (talk the spec through; when the user has said yes "
                                    "in the chat, the Director runs adapters/deepseek/dsh_approve.py)", lines)

    lines += dispatch_words(py, tools, order, text, a)

    code, out = run(py + [str(tools / "gate_check.py"), "--hash", str(order), "--brief", str(brief)]
                    + (["--snapshot", a.snapshot] if a.snapshot else []), a.timeout)
    found = DISPATCH_LINE.findall(out)
    lines.append(f"STEP hash: {status(code)} exit={code} dispatch_lines={len(found)}")
    lines += shown(out, home, order.stem + "-hash")
    if status(code) != "PASS":
        return blocked("hash", f"{status(code)} exit={code}", lines)
    if len(found) != 1:
        return blocked("hash", f"dispatch_lines={len(found)} (need exactly 1)", lines)
    wo, rev, sha, ack = found[0]

    where = "none"
    if a.repo:
        if not ORDER_ID.match(wo):
            return blocked("worktree", f"order id {wo!r} cannot name a worktree folder", lines)
        cmd = py + [str(tools / "worktree.py"), "open", a.repo, "--order", wo, "--base", a.base, "--brief", str(brief)]
        cmd += (["--branch", a.branch] if a.branch else []) + (["--root", a.root] if a.root else [])
        code, out = run(cmd, a.timeout)
        made = WORKTREE_LINE.findall(out)
        lines.append(f"STEP worktree: {status(code)} exit={code}")
        lines += shown(out, home, order.stem + "-worktree")
        if status(code) != "PASS":
            return blocked("worktree", f"{status(code)} exit={code}", lines)
        if len(made) != 1:
            return blocked("worktree", "no WORKER_WORKTREE line", lines)
        where = made[0]
    lines.append(f"DSH_DISPATCH: GO order={wo} rev={rev} sha={sha} worktree={where}")
    lines.append(f"LOG: DISPATCH {wo} rev={rev} sha={sha} | lang={lang}" + (f" | {ack}" if ack else "")
                 + (f" | light={a.light.strip()[:200]}" if heavy and not a.heavy and basis != UNFILLED and (a.light or "").strip() else ""))
    lines.append(f"NEXT: subagent with the order {order} (ORDER_SHA256 {sha})"
                 + (f", cwd {where}; the worker's first step is worktree.py cwd {where}" if a.repo else
                    "; read-only work, or give --repo for a worktree")
                 + f"; paste the prompt {a.prompt} as is (LANG first)")
    print("\n".join(lines))
    return 0


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("order", help="the work order (DIRECTOR/orders/WO-<n>.md)")
    ap.add_argument("--prompt", help="the dispatch prompt (text for subagent); its first line must be LANG: <tag>")
    ap.add_argument("--pause-flag", metavar="FILE", help="pause flag (default PAUSE in the order's DIRECTOR folder)")
    ap.add_argument("--rounds", nargs="+", metavar="PATH",
                    help="RESUME_STATE files or folders of the defect, oldest first (round_check --across)")
    ap.add_argument("--config", help="director_work.json (runtime.usage for usage_line.py)")
    ap.add_argument("--usage-file", help="usage JSON (instead of runtime.usage.file; dsh_usage.py writes one)")
    ap.add_argument("--heavy", action="store_true", help="count this dispatch as heavy work whatever the order says")
    ap.add_argument("--light", metavar="WHY", help="you read what HEAVY_RESOURCE says and it is light work: one line why (kept in the LOG line)")
    ap.add_argument("--brief", help="the brief the spec gate checks (default: found as gate_check.py --hash finds it)")
    ap.add_argument("--brief-snapshots", metavar="DIR", help="spec_gate --snapshot-dir (default brief-history/)")
    ap.add_argument("--snapshot", metavar="DIR", help="keep the order in DIR (gate_check --hash --snapshot)")
    ap.add_argument("--repo", help="make the worker's worktree of this checkout (worktree.py open)")
    ap.add_argument("--branch", help="the worker branch (default wt/<wo>; use the order's NEW_BRANCH)")
    ap.add_argument("--base", default="HEAD", help="the start commit (the order's BASE_REF)")
    ap.add_argument("--root", help="the folder that holds the worktrees (default <REPO>/../<repo name>-wt, base worktree.py 5.0.0 KI-094; an old <REPO>/../wt that holds a worktree of this repo stays the default)")
    ap.add_argument("--timeout", type=float, default=120.0, help="seconds per step (default 120)")
    ap.add_argument("--tools-dir", help="the base tools folder (default: tools/ two folders above this file)")
    a = ap.parse_args(argv)
    if not math.isfinite(a.timeout) or not 0 < a.timeout <= TIMEOUT_MAX:  # 4.0.0+ds.9 review P2-1: nan / inf
        ap.error(f"--timeout must be a number of seconds above 0 and at most {TIMEOUT_MAX:g}")
    return dispatch(a)


if __name__ == "__main__":
    sys.exit(main())
