r"""Advisory risky-command self-check for dsh-DIRECTOR-WORKER (dshdw).

DSH has NO PreToolUse hook: nothing can block a tool call before it runs. This tool is a self-check the worker or the
Director runs voluntarily before a risky command; it repeats the categories of the base tools/hook_guard.py (a Claude Code hook)
(force push, push, delete, send/publish, pay, config, secrets) using the same rules file, but it neither hooks nor
blocks anything by itself.

  python -I -X utf8 <REPO>/DIRECTOR/adapters/deepseek/dsh_guard.py --command "git push" [--mode remind|block]
      [--profile worker|director] [--pause-flag DIR/PAUSE] [--rules FILE] [--shell bash|powershell|cmd]
      [--cwd DIR] [--json]

Only shell commands are classified (--command is one shell line). The rules file's shell rules are used, including the
secret-file read rules (cat .env, type ~/.ssh/id_rsa, ...); mcp / Write-Edit path rules are
not evaluated here. A few always-forbidden git/process patterns from hook_guard.py are built in (reset --hard,
git clean, bare git stash, branch/tag/worktree delete, killing processes by name).

4.0.0+ds.9 (D, G; DW6 and N7 from the base 4.0.0 B7): with --config FILE, --write-path PATH (repeat) or the
environment variable DW_SESSION_ROLE=director, the base tools/hook_guard.py --hook pre-tool checks run too, with the
same functions and the runtime block of FILE (the defaults without it): runtime.danger (D01-D06, rule id D0n) on the
command and the written paths, and, for a director session, every write (rule DW6, category director_write:
runtime.roles.identity_env, DW_SESSION_ROLE by default; director_may_write lists what it may still write). The
director session sets DW_SESSION_ROLE=director for the commands it runs and checks a file before writing it with
--write-path. Still advisory: DSH runs the write tools without asking this tool; the after-the-fact check is
dsh_audit.py guard.

6.0.0+ds.13 (KI-372): a push, a remote or local branch delete and a worktree remove the user agreed to are let through,
exactly that action and nothing beside it. What he meant is read by the Director, who records it once with
  python -I -X utf8 adapters/deepseek/dsh_consent.py messages       (his messages and their ids)
  python -I -X utf8 adapters/deepseek/dsh_consent.py grant --message ID -- git push origin main
and this tool asks the base tools/consent.py whether the record covers the command, with the conversation read again
from the DSH log each time. No record, a log that cannot be read, or words of the user nobody has read yet: the rule
stays, and the line says what is missing. The user is never asked to do anything for it.
Asking here uses up no yes: a yes for one time is used when the thing runs (6.0.0; git asks once more before a push).
No yes lets git reset --hard or git clean throw work away: commit a WIP first, or the user runs it himself.
A yes for one time counts in the conversation he gave it in (KI-418): DSH names the conversation of the shell in
DSH_SESSION_ID (without it: DW_SESSION_ID, set by the Director). In a worker's conversation such a yes does not count, and
a worker does not record one (rule DSH_WORKER_RECORD); a yes "from now on" (grant --always) counts for both.

What the user is asked about first (push, delete, publish or send, spend, new account, looser safety settings) and
reading a secret file are exit 2 in every mode and for everyone without that record (base 6.0.0, KI-418).

The pause (6.0.0+ds.13, KI-409) is found by itself: the flag pause_ctl.py on writes in the DIRECTOR folder of the project --cwd is
in, also from a folder below it and from a worker's worktree (then the DIRECTOR of the main checkout), and in the folder of
--config; --pause-flag names one more. While it is there a write or a run is refused, exit 2, with who paused, when, why and
what is still allowed: the base list (reading, git status / log / diff / add / commit, RESUME_STATE.md and TASK_REPORT.md,
pause_ctl.py status|procs|stop, for the Director pause_ctl.py off) and DW's own DSH checks (OWN_CHECKS).

An error inside a check (6.0.0+ds.13) is never "clean" and never a stop of everything: HOOK_ERROR names it. Exit 2: this one
command is not run, also for the Director; exit 1 when the base's small check knows it only reads or saves work. The next
command is checked as usual.

No answer (it was cut off, did not start, ended with a code that is not below) is not a yes: do not run the command, ask again.

Exit codes:
  0  clean, or the user agreed to it (NOTE says with which words): run it
  1  a reminder (one line on stdout): read it, then decide
  2  do not run it: it needs the user's yes first, it touches a secret, the project is paused, a rule matched with --mode
     block, a check broke, or the rules file cannot be read. The line says what to do instead

Examples:
  python -I -X utf8 adapters/deepseek/dsh_guard.py --command "git push origin main"          (exit 2 without his yes)
  python -I -X utf8 adapters/deepseek/dsh_guard.py --command "git status"                   (exit 0)
  python -I -X utf8 adapters/deepseek/dsh_guard.py --command "git stash"                     (exit 1; with --mode block 2)
  python -I -X utf8 adapters/deepseek/dsh_guard.py --command "cat .env" --json              (exit 2; Python code that reads it too)
"""
import argparse
import json
import os
import pathlib
import re
import sys

GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
RANK = {"deny": 0, "ask": 1, "none": 2}
MODES = ("remind", "block")
PROFILES = ("worker", "director")
# The DSH tools that only look, stop work or record: they go on while the project is paused (KI-409).
OWN_CHECKS = {"dsh_audit.py", "dsh_guard.py", "dsh_stop.py", "dsh_usage.py", "dsh_doctor.py", "dsh_consent.py", "dsh_setup_check.py"}


def tool_file(name):
    """3.0.0-ds.8: this folder first, then the base tools/ two folders up (guard_rules.json is the base's)."""
    here = pathlib.Path(__file__).resolve().parent
    for folder in (here, here.parent.parent / "tools"):
        if (folder / name).is_file():
            return folder / name
    return here.parent.parent / "tools" / name


# 5.0.0 C2W (BASE_PULLBACK_B2 section 2): the line is cut into commands and the rules are matched by the base
# tools/hook_guard.py itself (simple_commands, shell_match with path_candidates, kills_by_name), not by a copy of it
# here, so a fix in the base parser (here-documents, wrappers, pipes, brace lists, $NAME) reaches this check too.
_HOOK, _BASE = [], {}


def base_module(name):
    """A base tool as a module, loaded once."""
    if name not in _BASE:
        import importlib.util
        spec = importlib.util.spec_from_file_location(f"dsh_guard_{name}", tool_file(f"{name}.py"))
        _BASE[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_BASE[name])
    return _BASE[name]


def hook_guard():
    """The base hook_guard module, loaded once (load_hook_guard loads a fresh one for the runtime checks)."""
    if not _HOOK:
        _HOOK.append(load_hook_guard())
    return _HOOK[0]


def simple_commands(command, shell="bash"):
    """(name, args) of every simple command of a line, also those a wrapper runs: the base hook_guard.simple_commands."""
    hook = hook_guard()
    return list(hook.simple_commands(hook.FD_DUP.sub(" ", command), shell))


def git_rule(args):
    """(rule id, reason) for the git commands that are always forbidden (ported from hook_guard.py), or None."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in GIT_OPTS_WITH_VALUE else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]
    if sub == "reset" and "--hard" in rest:
        return "DSH_GIT_DISCARD", "git reset --hard is forbidden (docs/08); use a WIP commit or git restore on named files"
    if sub == "clean" and not {"-n", "--dry-run"} & set(rest):
        return "DSH_GIT_DISCARD", "git clean is forbidden (docs/08)"
    if sub == "stash":
        action = rest[0] if rest else ""
        if action in ("", "pop", "drop", "clear", "save") or action.startswith("-"):
            return "DSH_GIT_DISCARD", "bare git stash is forbidden (docs/08); use git stash push -u -m MARK and git stash apply SHA"
        if action == "push" and not any(a in ("-m", "--message") or a.startswith("--message=") for a in rest):
            return "DSH_GIT_DISCARD", "git stash push needs -m UNIQUE_MARK (docs/08)"
    if sub == "worktree" and rest[:1] in (["remove"], ["prune"]):
        return "DSH_GIT_DELETE_REF", "deleting a worktree needs the PO's approval (docs/08)"
    if sub == "branch" and {"-d", "-D", "--delete"} & set(rest):
        return "DSH_GIT_DELETE_REF", "deleting a branch needs the PO's approval (docs/08)"
    if sub == "tag" and {"-d", "--delete"} & set(rest):
        return "DSH_GIT_DELETE_REF", "deleting a tag needs the PO's approval (docs/08)"
    return None


# 5.0.0 C4V (DSH6, KI-192): the built-in rules have their own DSH_ ids. They were G03 / G04 / G12, G-numbers that
# belong to the base (tools/RULE_IDS.json): the base defines no G03 / G04, and its G12 is another rule (no work order
# formats or wipes a disk), so a reader of a DSH block took the base rule's reason. A1 (KI-251): the table below is
# what rules_purpose_check.py reads for them (VARIANT.json block_rule_modules): why each one stops, why a reminder is
# not enough, the allowed way, and calls that must pass (false_block_probe runs each through builtin_hits).
BLOCK_RULES = [
    {"id": "DSH_GIT_DISCARD",
     "purpose": "work that is not committed is not thrown away (git reset --hard, git clean, a bare git stash)",
     "why_not_remind": "the lost changes cannot be brought back, so a reminder read after the run is too late",
     "exit": "commit a WIP first, or git restore the named files; git stash push -u -m MARK keeps it findable; "
             "the user's yes does not let reset --hard or clean go (as 5.1.0), he runs them himself",
     "negatives": ["git reset --soft HEAD~1", "git clean -n", "git stash push -u -m WIP-1", "git status",
                   "git restore docs/a.md"]},
    {"id": "DSH_GIT_DELETE_REF",
     "purpose": "a worktree, branch or tag is not deleted without the PO (docs/08)",
     "why_not_remind": "a deleted branch or worktree takes work other sessions still use; the PO decides that",
     "exit": "with the PO's words on record (dsh_consent.py grant) exactly that branch or worktree is let through; "
             "without them the Director asks the PO once, records the answer and goes on (docs/08); a tag stays",
     "negatives": ["git branch -a", "git tag --list", "git worktree list", "git branch new-topic"]},
    {"id": "DSH_KILL_BY_NAME",
     "purpose": "processes are not ended by name (taskkill /IM, Stop-Process -Name, pkill, killall)",
     "why_not_remind": "a name matches other sessions' and the user's processes too; they end with no warning",
     "exit": "end your own process by its id: Stop-Process -Id N, taskkill /PID N, kill N",
     "negatives": ["Stop-Process -Id 4242", "taskkill /PID 4242", "kill 4242", "Get-Process -Name node"]},
    {"id": "DSH_WORKER_RECORD",
     "purpose": "what the user agreed to is recorded only in a conversation he wrote in (KI-372, KI-418)",
     "why_not_remind": "a worker's record would let a push or a delete go that he never agreed to; it cannot be taken back",
     "exit": "report the message and the command to the conversation that sent you this work; the Director records it there",
     "negatives": ["python dsh_consent.py messages", "python dsh_consent.py status", "echo 'dsh_consent.py grant'",
                   "git log --grep 'dsh_consent.py grant'"]},
]


def false_block_probe(rule_id, negative):
    """5.0.0 C4V (A1, KI-251): whether the built-in rule RULE_ID stops the command line NEGATIVE (bash, or PowerShell
    for a line that starts with a PowerShell verb); rules_purpose_check.py needs every negative to pass."""
    text = negative if isinstance(negative, str) else " ".join(map(str, negative))
    shell = "powershell" if text.split(" ", 1)[0].lower() in ("stop-process", "get-process") else "bash"
    if rule_id == "DSH_WORKER_RECORD":
        return bool(records(text, shell))
    return any(hit[1] == rule_id for hit in builtin_hits(simple_commands(text, shell)))


def builtin_hits(commands):
    """Always-forbidden git / process patterns; (decision, id, category, reason) triples."""
    hits = []
    for name, rest in commands:
        if name == "git":
            found = git_rule(rest)
            if found:
                hits.append(("deny", found[0], "git", found[1]))
        elif hook_guard().kills_by_name(name, rest):
            hits.append(("deny", "DSH_KILL_BY_NAME", "process",
                         "ending processes by name is forbidden (docs/08); stop your own PID with Stop-Process -Id N"))
    return hits


def as_list(value):
    return [value] if isinstance(value, dict) else list(value or [])


def load_rules(path):
    """The rules JSON, checked enough to run; raises ValueError with one clear message."""
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("rules"), list) \
            or not data["rules"]:
        raise ValueError(f"{path}: needs schema_version 1 and a non-empty rules list")
    for number, rule in enumerate(data["rules"], 1):
        if not isinstance(rule, dict) or not isinstance(rule.get("id"), str) or not isinstance(rule.get("reason"), str) \
                or not isinstance(rule.get("match"), (dict, list)):
            raise ValueError(f"{path}: rule {number} needs id, reason and match")
    return data


def rule_decision(rule, profile):
    decision = (rule.get("decision") or {}).get(profile) if isinstance(rule.get("decision"), dict) else None
    return decision if decision in ("deny", "ask") else "none"


def rule_hits(data, commands, cwd, home, profile):
    """(decision, id, category, reason) for every shell rule that matches one of the commands."""
    hits = []
    for rule in data["rules"]:
        decision = rule_decision(rule, profile)
        if decision == "none":
            continue
        for m in as_list(rule.get("match")):
            if not isinstance(m, dict) or m.get("kind") != "shell":
                continue
            if any(hook_guard().shell_match(m, name, rest, cwd, home) for name, rest in commands):
                hits.append((decision, rule["id"], rule.get("category") or "", rule["reason"]))
                break
    return hits


def python_hits(data, command, shell, cwd, home, profile):
    """6.1.0+ds.15 (base KI-563): the secret rule under which Python code written on this line reads a credential file, as `cat` of that file."""
    hook, rules = hook_guard(), [r for r in data["rules"] if r.get("category") == "secret"]
    found = hook.python_secret(command, shell, None, cwd, hook.secret_by_name(rules, cwd, home)) if command else None
    return [(rule_decision(r, profile), r["id"], "secret", f"{r['reason']}（這一行的 Python 程式碼會讀 {found[1]}）") for r in rules
            if found and r["id"] == found[0] and rule_decision(r, profile) != "none"]


def strictest(hits):
    """The most severe hit, then the lowest rule id (G01 before G02, G10 before G20 ...)."""
    def key(hit):
        match = re.search(r"(\d+)", hit[1])
        return (RANK.get(hit[0], 3), int(match.group(1)) if match else 0, hit[1])
    return sorted(hits, key=key)[0] if hits else None


def load_hook_guard():
    """The base tools/hook_guard.py as a module (its 4.0.0 B7 functions: danger rules, director writes)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("dsh_guard_hook_guard", tool_file("hook_guard.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def director_env_set():
    """True when DW_SESSION_ROLE (the base default runtime.roles.identity_env) says director."""
    return os.environ.get("DW_SESSION_ROLE", "").strip().lower() == "director"


def main_checkout(folder):
    """The folder of the main checkout when FOLDER is in a git repository (a worker's worktree has no DIRECTOR of its own)."""
    hook = hook_guard()
    try:
        shared = hook.common_dir(folder)
    except hook.GitSilent:
        import shutil
        if shutil.which("git"):  # git is there and gave no answer: the one who asked says what is not known
            raise
        return None
    return str(pathlib.Path(shared).parent) if shared else None


def flag_of(director):
    """The pause flag of a DIRECTOR folder; its name is pause_ctl.py's."""
    return base_module("pause_ctl").flag_of(director)


def directors_of(folder, unread=None):
    """The DIRECTOR folders that rule FOLDER: of the project it is in and of the main checkout of its worktree. When git gives no
    answer, the second is not known: that goes into the list UNREAD, or is raised without one."""
    out = []
    for find in (lambda: folder, lambda: main_checkout(folder)):
        try:
            start = find()
        except hook_guard().GitSilent as error:
            if unread is None:
                raise
            unread += [] if out else [f"NOT_CHECKED whether this project is paused: {error}. Look before you write"]
            continue
        state = base_module("notices").home(start) if start else None
        if state is not None and state.parent not in out:
            out.append(state.parent)
    return out


def pause_flags(folder, unread=None):
    return [flag_of(director) for director in directors_of(folder, unread)]


def own_check(command, shell):
    """Whether every command of a line is one of OWN_CHECKS run by Python, with nothing written by the line itself."""
    hook = hook_guard()
    if not command or hook.has_redirect(command, shell):
        return False
    commands = simple_commands(command, shell)
    scripts = [next((word for word in rest if word.endswith(".py")), "") for _, rest in commands]
    return bool(commands) and all(re.fullmatch(r"(?i)py|python[0-9.]*(?:\.exe)?", name) and re.split(r"[\\/]", script)[-1] in OWN_CHECKS
                                  for (name, _), script in zip(commands, scripts))


def pause_allowed(call, data, profile):
    """The base pause verdict (hook_guard.pause_verdict) on one call, and DW's own DSH checks beside it."""
    shell = "powershell" if call["tool_name"] == "PowerShell" else "bash"
    return hook_guard().pause_verdict(call, data, profile) or own_check((call.get("tool_input") or {}).get("command"), shell)


def calls_of(command, write_paths, shell, cwd):
    """The command and the files about to be written, as the calls the base hook gets."""
    session = os.environ.get("DW_SESSION_ID", "")
    calls = [{"tool_name": "PowerShell" if shell == "powershell" else "Bash", "tool_input": {"command": command}, "cwd": cwd,
              "session_id": session, "look": True}] if command else []
    return calls + [{"tool_name": "Write", "tool_input": {"file_path": path, "content": ""}, "cwd": cwd, "session_id": session, "look": True}
                    for path in write_paths]


def conversation(cwd, folders=()):
    """(the copy of the conversation this shell belongs to, "") or (None, why there is none). 6.0.0+ds.13 (KI-418): never the conversation a
    record came from: that made every worker look like the one the user spoke to. The copies of the conversations on record are made
    again first, so what the user said a moment ago counts; a record whose conversation cannot be read now is left out."""
    hook = hook_guard()
    consent = hook.load_consent()
    reader = consent.platform_reader()
    if reader is None or not hasattr(reader, "copy_of"):
        return None, "VARIANT.json names no consent_reader, so the conversation cannot be read"
    session = reader.caller()
    if not session:
        return None, ("DSH did not say which conversation this shell belongs to (no DSH_SESSION_ID), so nobody knows whether the user spoke here: "
                      "the Director sets DW_SESSION_ID to the number `dsh_consent.py messages` prints after 對話, and runs this again")
    path, unread = reader.copy_of(session), {}
    if path is None:
        return None, f"the DSH log of this conversation ({session}: {reader.why_not(session)}) cannot be read now: run this once more"
    for book in consent.books(consent.places(cwd, *folders)):
        if book["session"] != session and reader.copy_of(book["session"]) is None:
            unread[book["session"]] = reader.why_not(book["session"])
    if unread:
        every = consent.books
        consent.books = lambda where: [book for book in every(where) if book["session"] not in unread]
        hook.load_consent = lambda: consent
    named = ", ".join(f"{one} ({why})" for one, why in unread.items())
    return path, f"the DSH log of {named} cannot be read now, so the yes recorded there does not count" if named else ""


UNREAD = "TRANSCRIPT_UNREADABLE"  # the base's word for a call that names no conversation


def consented(command, shell, cwd, data=None, profile="worker", look=False):
    """6.0.0+ds.13 (KI-372): (the line with every action the user agreed to taken out, [(action, his words, when)], [why the others are
    not], the conversation or None) by the base hook_guard.released, which asks consent.py. DATA: the rules, so that a delete or a publish
    command he agreed to counts too. LOOK: it is only asked whether this may run, so a yes for one time is not used up (dsh_push_check.py
    asks again when git sends). The DSH log is read only when the line has something a yes can cover. Raises nothing."""
    hook = hook_guard()
    try:
        # 6.1.0+ds.15: the tool and the line as it was given: a yes for several repositories (base KI-535) counts only when the whole line is known
        call = {"cwd": cwd, "look": look, "tool_name": "PowerShell" if shell == "powershell" else "Bash", "tool_input": {"command": command}}
        line, done, notes = hook.released(call, command, shell, data=data, profile=profile) if command else (command, [], [])
        if not any(UNREAD in note for note in notes):
            return line, done, notes, None
        pieces = hook.release_pieces(command, shell, cwd)
        path, why = conversation(cwd, [folder for p in pieces for folder in ((p[2] or {}).get("folder"), p[5]) if folder])
        if path is None:
            return command, [], [why], None
        line, done, notes = hook.released(dict(call, session_id=path.stem, transcript_path=str(path)), command, shell, data=data, profile=profile)
        return line, done, notes + ([why] if why and notes else []), str(path)
    except Exception as error:  # noqa: BLE001 - no release then; the rules below judge the line as it is
        return command, [], [f"the record of the user's words could not be checked ({type(error).__name__}: {error})"[:300]], None


def first_ask(call, data, profile, notes, path):
    """6.0.0+ds.13 (KI-418): what the user is asked about first and has not agreed to, the base rule of every platform (hook_guard.asks_first):
    (rule id, what it is, the text), or None. PATH: the conversation, when it was looked for already. A file that is about to be written
    comes without its new text, so how a settings file changes is not known and not judged here."""
    hook = hook_guard()
    shell = call["tool_name"] != "Write"
    hits = hook.decide(data, profile, call, str(tool_file("guard_rules.json")))
    if not shell:
        named = {r.get("id"): r.get("category") for r in data["rules"]}
        hits = [hit for hit in hits if named.get(hit[1]) != "config"]
    ask = lambda one: hook.asks_first(one, data, profile, hits, notes)  # noqa: E731
    stop = ask(dict(call, transcript_path=path) if path else call)
    if stop and not path and not shell:  # his yes for this one file may be on record
        path = conversation(call["cwd"])[0]
        stop = ask(dict(call, transcript_path=str(path))) if path else stop
    return stop


def records(line, shell):
    """Does this line record what the user meant: the base consent_run, which knows dsh_consent.py (VARIANT.json consent_command)."""
    return "consent" in line and hook_guard().consent_run(line, shell)


def worker_records(call):
    """Why this command may not record what the user meant (the base consent_writer: not from a conversation he wrote nothing in), or None."""
    hook = hook_guard()
    line = call["tool_input"].get("command") or ""
    if not records(line, "powershell" if call["tool_name"] == "PowerShell" else "bash"):
        return None
    path, why = conversation(call["cwd"])
    if path is None:
        return None if "no DSH_SESSION_ID" in why else why
    return hook.consent_writer(dict(call, transcript_path=str(path)), line, None, "")


def runtime_hits(config, command, write_paths, shell, cwd, home):
    """4.0.0+ds.9 (D, G): what base hook_guard.py --hook pre-tool would decide for this command and these file
    writes, with the runtime block of config: runtime.danger (N7, D01-D06) and, when this session is the director
    (DW6: runtime.roles.identity_env, DW_SESSION_ROLE=director by default, or its session id listed), every write.
    ([(decision, rule, category, reason)], [rule problem]); raises ValueError for an unreadable config."""
    hook = load_hook_guard()
    settings, _ = hook.load_runtime().load_runtime(config)
    rules, problems = hook.danger_rules(settings.get("danger") or {})
    roles = dict(settings.get("roles") or {})
    hits = []
    for call in calls_of(command, write_paths, shell, cwd):
        lines, written, call_cwd, gits = hook.call_facts(call, list(roles.get("write_tools") or []) + ["Write"])
        if hook.is_director(call, roles):
            what = hook.director_write(roles, written, gits, call_cwd, home)
            if what:
                hits.append(("deny", "DW6", "director_write", f"{what}: this session is the director "
                             "(runtime.roles); the Director dispatches and reviews, a worker changes files"))
        hit = hook.danger_hit(rules, lines, written, call_cwd, home, call)
        if hit:
            hits.append(("deny", hit["id"], "danger", f"{hit['what']}: {hit['reason']}"))
    return hits, problems


def goes_unchecked(call):
    """(whether this call may go although its check broke, the way to repair) by the base safe_hook_guard.small_check, which needs none of
    the files that may be broken: reading, saving work and the repair itself."""
    try:
        safe = base_module("safe_hook_guard")
        return bool(call) and safe.small_check(call), safe.way_out()
    except Exception:  # noqa: BLE001 - not even that one: nothing is known, nothing runs
        return False, ""


def main(argv=None):
    """6.0.0+ds.13: check() behind a net: a crash is said (HOOK_ERROR), never exit 0 and never a Python traceback. AR-031, KI-419: it stops
    the Director too; what only reads or saves work goes, and the line says that nothing looked at it."""
    seen = {}
    try:
        return check(argv, seen)
    except Exception as error:  # noqa: BLE001
        what = " ".join(f"{type(error).__name__}: {error}".split())[:200]
        goes, way = goes_unchecked(seen.get("call"))
        code = 1 if goes and seen.get("mode") != "block" else 2
        text = (f"HOOK_ERROR dsh_guard could not check this command ({what}), so no rule looked at it; "
                + ("it only reads or saves work, so it may run" if code == 1 else "do not run it, the Director neither; a worker reports it")
                + f"; other commands are checked as usual. {way}").strip()
        if seen.get("json"):
            print(json.dumps({"tool": "dsh_guard", "version": 1, "advisory": True, "hit": True, "rule": "HOOK_ERROR",
                              "decision": "ask" if code == 1 else "deny", "reason": text, "exit_code": code},
                             ensure_ascii=False, indent=1))
        else:
            print(f"{'REMIND' if code == 1 else 'BLOCK '} {text}")
        return code


def check(argv, seen):
    """The exit code of one call; seen gets what main needs when something in here breaks."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # before parse_args: --help prints during parsing
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--command", help="the shell command to check (one line)")
    ap.add_argument("--write-path", action="append", default=[], help="4.0.0+ds.9: a file about to be written or "
                    "edited (repeat); checked with the runtime rules (director writes, runtime.danger paths)")
    ap.add_argument("--config", help="4.0.0+ds.9: director_work.json whose runtime.danger / runtime.roles the base "
                    "hook_guard.py checks also apply (they apply too, with the defaults, when DW_SESSION_ROLE=director "
                    "or --write-path is given)")
    ap.add_argument("--mode", choices=MODES, default="remind",
                    help="remind (default): exit 1 with one warning; block: exit 2 (still only advisory)")
    ap.add_argument("--profile", choices=PROFILES, default="worker", help="which decision of each rule applies")
    ap.add_argument("--pause-flag", help="one more pause flag file to look at (the project's own is found without it)")
    ap.add_argument("--rules", help="rules file (default: guard_rules.json beside this tool)")
    ap.add_argument("--shell", choices=("bash", "powershell", "cmd"),
                    default="powershell" if os.name == "nt" else "bash",
                    help="how to read the command line (default: powershell on Windows, bash elsewhere)")
    ap.add_argument("--cwd", help="folder relative paths are read from (default: the current folder)")
    ap.add_argument("--json", action="store_true", help="print one JSON object instead of a warning line")
    a = ap.parse_args(argv)
    seen.update(profile=a.profile, mode=a.mode, json=a.json)
    if not a.command and not a.write_path:
        ap.error("give --command, --write-path or both")
    cwd = a.cwd or os.getcwd()
    calls = calls_of(a.command, a.write_path, a.shell, cwd)
    seen["call"] = calls[0] if len(calls) == 1 else None
    home = hook_guard().rule_path(str(pathlib.Path.home()), None)
    rules_path = pathlib.Path(a.rules).expanduser() if a.rules else tool_file("guard_rules.json")
    flags = [pathlib.Path(a.pause_flag).expanduser()] if a.pause_flag else []
    flags += [flag_of(pathlib.Path(a.config).expanduser().resolve().parent)] if a.config else []
    unread = []
    flags += pause_flags(cwd, unread)
    profile = "director" if a.profile == "director" or director_env_set() else "worker"
    paused = next((flag for flag in flags if flag.exists()), None)
    pause_text = None
    if paused is not None:
        data = json.loads(rules_path.read_text(encoding="utf-8-sig")) if rules_path.is_file() else None
        if not all(pause_allowed(call, data, profile) for call in calls):
            pause_text = hook_guard().pause_message(base_module("pause_ctl").read_flag(paused), data)
    result = {"tool": "dsh_guard", "version": 1, "advisory": True, "mode": a.mode, "profile": a.profile,
              "shell": a.shell, "command": a.command, "write_paths": a.write_path, "cwd": cwd, "paused": paused is not None,
              "not_checked": unread}
    exit_code = 0
    if pause_text:
        result.update(hit=True, decision="deny", rule=None, category="pause", reason=pause_text,
                      pause_flag=str(paused), exit_code=2)
        exit_code = 2
    else:
        try:
            data = load_rules(rules_path)
        except ValueError as error:
            print(f"NOT_RUN dsh_guard: {error}", file=sys.stderr)
            return 2
        shell = "powershell" if a.shell == "powershell" else "bash"
        line, approved, notes, path = consented(a.command, shell, cwd, data, a.profile, look=True)
        if approved:
            result["approved"] = [{"action": what, "words": said, "said_at": at} for what, said, at in approved]
        commands = simple_commands(line or "", a.shell)  # 2>&1 joins streams, it is not a redirect
        hits = builtin_hits(commands) + rule_hits(data, commands, cwd, home, a.profile) + python_hits(data, a.command, shell, cwd, home, a.profile)
        stop = None
        for call in calls:
            left = dict(call, tool_input={"command": line}) if call["tool_name"] != "Write" else call
            why = worker_records(call) if call["tool_name"] != "Write" else None
            stop = stop or ("DSH_WORKER_RECORD", "worker_record", why) if why else stop or first_ask(left, data, a.profile, notes, path)
        if stop and stop[0] == "builtin":  # the id of the rule here that says the same
            stop = (next((hit[1] for hit in hits if hit[1].startswith("DSH_GIT")), "DSH_GIT_DISCARD"), *stop[1:])
        if a.config or a.write_path or director_env_set():  # 4.0.0+ds.9 (D, G): the base runtime checks
            try:
                extra, problems = runtime_hits(a.config, line, a.write_path, a.shell, cwd, home)
            except ValueError as error:
                print(f"NOT_RUN dsh_guard: {error}", file=sys.stderr)
                return 2
            hits += extra
            result["runtime"] = {"config": a.config, "director": director_env_set(), "rule_problems": problems}
        if notes:  # why the user's words do not cover it, beside the rule that stays
            more = f" (not released: {'; '.join(dict.fromkeys(notes))})"
            hits = [(decision, rule, category, why + more if category in ("force_push", "push") or rule == "DSH_GIT_DELETE_REF" or
                     rule == "DW6" and why.startswith("git ") else why) for decision, rule, category, why in hits]
        secret = next((hit for hit in hits if hit[0] == "deny" and hit[2] in hook_guard().HARD_DENY), None)
        top = strictest(hits)
        if stop or secret:  # KI-418: in every mode; a secret rule too, as in the base
            rule_id, category, reason = stop or (secret[1], secret[2], f"{secret[3]} (a secret rule: stopped in every mode)")
            result.update(hit=True, decision="deny", rule=rule_id, category=category, reason=reason, asks_first=bool(stop),
                          matches=[{"decision": h[0], "rule": h[1], "category": h[2], "reason": h[3]}
                                   for h in sorted(hits, key=lambda h: h[1])], exit_code=2)
            exit_code = 2
        elif top is None:
            result.update(hit=False, decision="none", rule=None, category=None, reason=None, exit_code=0)
        else:
            decision, rule_id, category, reason = top
            result.update(hit=True, decision=decision, rule=rule_id, category=category, reason=reason,
                          matches=[{"decision": h[0], "rule": h[1], "category": h[2], "reason": h[3]}
                                   for h in sorted(hits, key=lambda h: h[1])], exit_code=2 if a.mode == "block" else 1)
            exit_code = result["exit_code"]
    for row in result.get("approved", []) if not a.json else []:
        print(f"NOTE  dsh_guard: the user agreed to `{row['action']}` ({row['said_at']}): {row['words']}")
    for row in unread if not a.json else []:
        print(f"NOTE  dsh_guard: {row}")
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif pause_text:
        print(f"BLOCK  dsh_guard: {pause_text} (pause flag {paused})")
    elif result["hit"]:
        label = "BLOCK " if exit_code == 2 else "REMIND"
        note = " (DSH stops nothing by itself: do not run it)" if exit_code == 2 else " (advisory: DSH has no hook, the command will run)"
        print(f"{label} dsh_guard: {result['rule']} {result['category']}: {result['reason']}{note}")
    else:
        print("OK    dsh_guard: no deny/ask rule matched (advisory self-check; DSH blocks nothing by itself)")
    return exit_code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
