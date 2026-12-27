r"""Rebuild the DIRECTOR-WORK action audit from DeepSeek Harness (DSH) session logs.

DSH has no PreToolUse / PostToolUse hooks, so nothing writes an action log while the agents work. This tool
reconstructs the SAME hash-chained JSONL schema that audit_log.py documents and report_vs_audit.py consumes,
after the fact, from the append-only session event logs:

  sessions/--<normalised cwd>--/<session-id>/session.v4.jsonl.zstd

Every nested tool call a run_code program makes (event tool/ptc-dispatch, e.g. pwsh / read / write) and every
top-level tool call (event tool/call, e.g. run_code / subagent) becomes one line:
  seq, ts (local ISO with offset), session_id, agent_id, tool, tool_use_id, kind (result / failure), input
  (the tool input masked by tools/secret_mask.py; 2.2.5-ds.5, as upstream transcript_audit.py 2.2.5: whole, no
  500-character cut; with --input-limit N cut at N characters and marked "input_cut": true so report_vs_audit.py
  matches that call on its first part only), result (status ok / error / interrupted,
  sha256 and length of the masked output, never the output itself), duration_ms (when the start event is there),
  prev, hash (the same chain algorithm as audit_log.py: sha256 of the line's other fields as sorted compact JSON;
  64 zeros before the first line). A tool call whose result is not in the log yet is kind=failure status=interrupted.
Since 2.2.1-ds.1 (build version 2) line 1 is kind=rebuild, result status rebuilt, with a `source` field (by
"dsh_audit.py", version, sessions with session_id / log file name / sha256 / bytes of the session log read, lines,
warnings, skipped), the same first line as upstream transcript_audit.py 2.2.1, so the log says it was rebuilt after
the fact; report_vs_audit.py prints a note for it. The tool calls follow from seq 2.

Shell tool names are mapped for report_vs_audit.py: pwsh -> PowerShell, bash -> Bash (the original stays in tool_raw
when it differs). The DSH session id is written to session_id; the DSH subagent name (e.g. "w1", from the parent's
subagent catalog) is written to agent_id. report_vs_audit.py --session therefore takes the DSH session id — a TASK
REPORT must write SESSION_ID: <that session id> (agent names select sessions in this tool: --session w1 works here).

  python -I -X utf8 adapters/deepseek/dsh_audit.py build --out FILE [--force] [--log-root DIR] [--cache-root DIR]
      [--project-dir PATH] [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--session ID|PREFIX|AGENT] [--json]
      [--input-limit N]
  python -I -X utf8 adapters/deepseek/dsh_audit.py verify --log FILE [--from N --to M] [--anchor-log FILE]
      [--anchor-rev REV --anchor-path PATH [--repo DIR]] [--cite "AUDIT_RANGE ..."]
      (delegates to audit_log.py verify, so the format is not forked; same output and exit codes)

build writes a new file (refuses to overwrite an existing one without --force) and prints one summary line plus the
file's sha256 and head hash; --json prints the summary as JSON. A parent session's subagent catalog and the projection
cache (default <DSH_HOME>/storages/session_projcache/sessions) supply the childId -> agent name mapping.

loops (2.3.0-ds.6; 2.4.0-ds.6: the DW 2.4.0 loop_guard categories, thresholds, reminder count and allow list) reads
the same sessions (same filters) and prints the calls that look like going in circles. It reads only and prints tool
names, hashes, counts and call numbers, never an input, an output or a message (as dsh_usage). DSH has no PreToolUse
hook, so nothing reminds the agent while it works: this is the after-the-fact check (run it at a checkpoint).

  python -I -X utf8 adapters/deepseek/dsh_audit.py loops [--log-root DIR] [--cache-root DIR] [--project-dir PATH] [--since DAY]
      [--until DAY] [--session ID|PREFIX|AGENT] [--events FILE ...] [--config FILE] [--window W] [--repeat N]
      [--retry-errors N] [--poll N] [--ping-pong N] [--bad-args N] [--rounds R] [--show N] [--json] [--out FILE]

Categories (DW 2.4.0 defaults in brackets; all counted within W [20] calls of one session):
  repeat            the same call (tool + hash of the masked input) N [3] times or more
  retry_same_error  the same call failed again with the same error (hash of the masked error) N [2] times in a row,
                    and the agent wrote no text between them (reasoning does not count: the rule asks for a written
                    line; this condition is dshdw's own)
  ping_pong         two calls A, B in turn for N [6] calls or more (--rounds R of 2.3.0-ds.6 = --ping-pong 2R) and
                    neither result changes
  poll_no_progress  a read / query call (read, grep, glob, list_agents, job_list, job_output, team_task_list,
                    team_task_get, acp_status, web_fetch, web_search, read_image, get_goal, search_context,
                    list_subagent_models) gives the same result N [3] times running, each within W calls of the last
  bad_args          N [2] or more calls of one tool refused for their arguments (error code INVALID_ARGS or name
                    ToolArgsError, as DSH logs them, or a top-level arguments string that is not JSON). The BAD_ARGS
                    line still counts every refused call: the count, the share of all calls, the top 5 tools
  child_error_unhandled  the session's last call is a child call (child_tools [subagent, wait_agent]) that failed:
                    nothing after it handled the error. With no child call result in the input it prints
                    `~ NOT_VERIFIED child_error_unhandled` and counts nothing (a measured 0 needs a child result)
count is the largest size the run or window reached; reminders=k is how many reminders DW's live hook would have given
(at the threshold, then 2x, 4x, 8x ...). --config FILE takes the DW 2.4.0 loop_guard schema (all keys optional):
{"schema_version": 1, "window": 20, "repeat": 3, "retry_errors": 2, "poll": 3, "ping_pong": 6, "bad_args": 2,
"child_tools": ["subagent", "wait_agent"], "allow": [{"tool": "PowerShell", "input": "<regex on the masked input>",
"max": 30, "why": "waits for the build"}]}. An allow entry is a planned wait: matching calls are not reported as repeat
or poll_no_progress until they reach "max" (no max: never); a retry with the same error is still reported. The regex
is matched inside the tool and never printed (--json shows only how many entries there are). A number flag on the
command line wins over the file. Each value is 2 or more.

wait_agent is left out of repeat, retry_same_error, ping_pong and poll_no_progress: calling it again while a child
works is the normal way to wait. A forked session repeats its seed's events, so a finding with the same category,
call key and time in several sessions is counted once (copies=N on its line, also_in in --json). One line per finding:
  LOOP <category> tool=T args=<hash> count=N calls=A..B reminders=K session=S agent=A at=<time> <category fields>
then BAD_ARGS, `LOOPS <category>=n ...` (the DW 2.4.0 summary line) and DSH_LOOPS. --events reads plain JSONL event
files (one session each; for synthetic fixtures) instead of the DSH logs.
2.5.0-ds.6 (DW 2.5.0 F1): --since / --until count only the calls made in [since, until) by each call's own time, so a
session that runs over several days gives each day its own count (2.4.0-ds.6 took whole sessions by their start time,
so a session started before --since was left out and one that went on after --until was counted whole). A session
started after --until is skipped; a call with no readable time is left out when a window is given. --events files get
the same call window. --json prints the result as JSON; --out FILE
also writes that JSON (status_gen.py's "loops" section reads it; dsh_usage.py prints its LOOPS line).

  python -I -X utf8 adapters/deepseek/dsh_audit.py reads [same session filters] [--events FILE ...] [--top 20] [--json]

reads (2.5.0-ds.6, DW 2.5.0 usage_mix --reads) lists the most re-read paths of the same sessions: how often each was
read (DSH's read tool, or a pwsh / bash cat / head / tail / sed -n / Get-Content) and how many bytes those reads
brought back (what entered the context). DSH logs token usage per model step, not per tool call, so the per-path cost
DW prints is NOT_VERIFIED here. --since / --until go by each call's own time, as loops. It prints file paths, so keep
its output local. One line per path, `READS <n>x <bytes> <path>`, then DSH_READS. Exit 0, 2 when it cannot read.

closeout (4.0.0+ds.9, N2 / N13 / N16 / N17 and P-LANG) is the closing check. DSH has no hook (the experimental
hook bridge plug-in needs user-level settings: not used, NOT_VERIFIED; see README), so it runs by discipline, after the fact, and stops
nothing while an agent works. It takes the last reply (the newest root session of the filters, or --message-file FILE
/ - for a reply not in a log yet), builds the same stdin JSON a Claude Code Stop hook gets (session_id, cwd,
hook_event_name Stop, stop_hook_active false, last_assistant_message; since 6.0.0+ds.13 transcript_path too, a plain copy
of the checked session made by dsh_consent.py, and agent_id for a subagent's reply) and runs the base stop_gate.py --hook stop
--hook-format json on it, then the base lang_check.py on the reply (a reminder only since 6.0.1, KI-514). A root
session or --message-file is a reply to the PO (--po / --not-po override). Since 4.0.0+ds.9 it also runs guard (below) with the same --config on the session whose reply it
checks and that session's subagents only (not on every other log the filters match: older rounds, other projects),
the reply's root session counted as the Director when the reply goes to the PO (--director / --root-director add more):
`STEP guard: OK|ERROR|SKIP|INVALID`. Since 6.0.0+ds.13 it also hands out what waits for the Director in the project's box
(tools/notices.py): `REMINDER` lines, for example what the user said after REQUESTS.md was last kept (KI-375) or a
request that did not reach the delivered version (KI-347). DSH has no hook that could give them to the model; the output
of this command is a tool result, which the model reads, and only what was printed here is marked as given. A reminder
never changes the verdict. A stop_gate block (or its repeat for the same reply) or a
guard ERROR is FAIL, with one NEXT line per rule; --message-file with no session filter has no log to guard (SKIP
and a NEXT line, the verdict unchanged). The reset time is RESET_AT UNKNOWN (DeepSeek publishes none), so the wake
step is a 30-minute poll; the Director schedules the wake itself with schedule_create (the start prompt's point 3
is the user's explicit request; not tried on a live DSH).

  python -I -X utf8 adapters/deepseek/dsh_audit.py closeout --session <Director session id> --config director_work.json
      [other session filters] [--events FILE ...]
      [--message-file FILE|- [--session-id ID]] [--config director_work.json] [--now ISO] [--po|--not-po]
      [--director ID ...] [--root-director] [--json]

Last line `CLOSEOUT: PASS|FAIL|INVALID (after the fact ...)`; exit 0 PASS, 1 FAIL, 2 INVALID / NOT_RUN.

guard (4.0.0+ds.9, N7 and DW6) runs the base hook_guard.py checks on the rebuilt calls of the same sessions, with the
same director_work.json: runtime.danger rules D01-D06 on every shell / write call, and for a session marked director
(runtime.roles.director_sessions, --director ID, or --root-director for every root session) every write
(runtime.roles.write_tools, git commits and pushes) as DW6. One `✗ ERROR DANGER [Dxx]` / `✗ ERROR DIRECTOR_WRITE
[DW6]` line each (file names only), then DSH_GUARD; exit 1 when it found one, 0 none, 2 NOT_RUN. It reports what
already ran; DSH_GUARD cannot undo it.
6.0.0+ds.13: `CHECKED` / `NOT_CHECKED` say what was looked at and what was not (KI-348: tools whose calls no rule reads,
run_code with computed paths, calls the check failed on). No session at all is NOT_RUN (exit 2), not a pass. A push or
delete the user agreed to (dsh_consent.py grant, asked for by dsh_guard.py right before it ran) is no DW6; one that ran
with no such record is listed as `~ WARN CONSENT_NOT_ON_RECORD`, and a subagent that recorded the user's words itself
as `✗ ERROR CONSENT_BY_WORKER` (only the Director does that, KI-372). A check that fails on one call is said
(`~ WARN GUARD_CALL_FAILED`, exit 2 when nothing else was found) and the other calls are still checked.

  python -I -X utf8 adapters/deepseek/dsh_audit.py guard [same session filters] [--events FILE ...]
      [--config director_work.json] [--director ID ...] [--root-director] [--json]

Exit codes: 0 written / verified / no loop found, 1 refused (output exists without --force) or a write problem, or
loops found something, 2 cannot run (no Node for zstd, sessions root missing, nothing to audit, a read error, bad
usage). Requires Node 22+ for zstd; there is no
offline Python zstd in 3.12. The log records facts read from the files; it cannot prove the agent did nothing else.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shlex
import sys
import tempfile
import time
import types


def tool_file(name):
    """3.0.0-ds.8: a DSH tool lives in adapters/deepseek/, a shared one in the base tools/ two folders up
    (the same in the repo and in an installed DIRECTOR/); this folder first, then that one."""
    here = pathlib.Path(__file__).resolve().parent
    for folder in (here, here.parent.parent / "tools"):
        if (folder / name).is_file():
            return folder / name
    return here.parent.parent / "tools" / name


def load_local(name):
    """Load a sibling module (the tools are run with -I, so the script folder is not on sys.path)."""
    path = tool_file(name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def some(rows, most, where):
    """6.0.0+ds.13 (KI-405): the first MOST rows and a line that says how many more there are and where; WHERE None: all rows."""
    rows = list(rows)
    if where is None or len(rows) <= most + 1:
        return rows
    return rows[:most] + [f"還有 {len(rows) - most} 則沒有列出；{where}"]


SEE_JSON = "加 --json 看全部"
dsh = load_local("dsh_session")
audit = load_local("audit_log")

TOOL = "dsh_audit"
BUILD_VERSION = 2  # 2: line 1 is kind=rebuild with a source field (2.2.1-ds.1)
INPUT_LIMIT = None  # 2.2.5-ds.5: None keeps each input whole (upstream 2.2.5 H1); build --input-limit N sets it
TOOL_NAMES = {"pwsh": "PowerShell", "powershell": "PowerShell", "bash": "Bash", "sh": "Bash", "zsh": "Bash"}


def map_tool(name):
    if not isinstance(name, str) or not name:
        return "unknown", None
    mapped = TOOL_NAMES.get(name.lower())
    return (mapped, name) if mapped else (name, None)


def text_of(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)


# 3.0.0-ds.8 (review P1-2): a DSH log keeps a cut emoji as a lone surrogate (\\ud83e), which the audit hash
# (text.encode("utf-8")) refuses, so every text is made encodable first: a lone surrogate becomes U+FFFD, a surrogate
# pair is joined, dict keys too, and no value is lost when two keys meet (5.0.0 KI-123, P2-c). A line where that changed
# any text is marked text_replaced: true. 5.0.0 C4V (DSH4, KI-257): the base audit_log does both (encodable,
# has_surrogate), so this file calls it instead of keeping its own copy.
encodable = audit.encodable
replaced = audit.has_surrogate


def parse_arguments(value):
    """A tool input as a JSON-like value: event arguments may be a JSON string (tool/call) or an object (ptc-dispatch)."""
    if isinstance(value, str):
        stripped = value.strip()
        if stripped[:1] in ("{", "["):
            try:
                return json.loads(stripped)
            except ValueError:
                return value
        return value
    return value


def duration(start_ms, end_ms):
    """Milliseconds from start to end, or None when either is missing or negative."""
    if not isinstance(start_ms, (int, float)) or not isinstance(end_ms, (int, float)):
        return None
    if isinstance(start_ms, bool) or isinstance(end_ms, bool):
        return None
    value = int(end_ms) - int(start_ms)
    return value if value >= 0 else None


def start_time(candidates, end_ms):
    """The latest start time not after the end event (a call is retried, so take the one that ended)."""
    usable = [ms for ms in candidates if isinstance(ms, (int, float)) and not isinstance(ms, bool)
              and (end_ms is None or ms <= end_ms)]
    return max(usable) if usable else None


def make_entry(session_id, agent_id, tool, tool_use_id, kind, raw_input, status, output, duration_ms, event_ms, tool_raw):
    """One audit line (before seq/prev/hash are chained on). Every text is made encodable first (encodable); a line
    where that changed any text is marked text_replaced: true (5.0.0 KI-123, P2-c)."""
    changed = replaced([session_id, agent_id, tool, tool_use_id, tool_raw, raw_input, output])
    session_id, agent_id, tool, tool_use_id, tool_raw = encodable([session_id, agent_id, tool, tool_use_id, tool_raw])
    raw_input, output = encodable(raw_input), encodable(output)
    entry = {
        "ts": dsh.iso_from_ms(event_ms),
        "session_id": session_id,
        "agent_id": agent_id,
        "tool": tool,
    }
    if tool_raw:
        entry["tool_raw"] = tool_raw
    entry["tool_use_id"] = tool_use_id
    entry["kind"] = kind
    entry["input"] = audit.summary(raw_input, INPUT_LIMIT)
    if INPUT_LIMIT is not None and entry["input"] != audit.summary(raw_input, None):
        entry["input_cut"] = True  # 2.2.5-ds.5: marked, so the reader matches this call on its first part (已截斷)
    entry["result"] = audit.output_record(status, output)
    if duration_ms is not None:
        entry["duration_ms"] = duration_ms
    if changed:
        entry["text_replaced"] = True
    return entry


def session_entries(events, session_id, agent_id, warnings):
    """[audit line] for the tool actions in one session's events, in event order. Each item also keeps the raw
    "_output" (2.4.0-ds.6, for inject); build never writes it: the log holds only the masked output's hash."""
    starts = {}
    for event in events:
        if event.get("type") != "tool/ptc-dispatch-start":
            continue
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        sub_id = data.get("subCallId")
        if isinstance(sub_id, str) and sub_id:
            starts.setdefault(sub_id, []).append(event.get("time"))
    results = {}
    for event in events:
        if event.get("type") != "tool/result":
            continue
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        message = data.get("message") if isinstance(data.get("message"), dict) else {}
        call_id = message.get("toolCallId") or data.get("toolCallId") or (message.get("source") or {}).get("callId")
        if isinstance(call_id, str) and call_id:
            results[call_id] = event
    entries = []
    for event in events:
        kind = event.get("type")
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        event_ms = event.get("time")
        seq = event.get("seq")
        if kind == "tool/ptc-dispatch":
            name, raw = map_tool(data.get("name"))
            sub_id = data.get("subCallId")
            failed = bool(data.get("isError"))
            output = data.get("content")
            if failed and output is None:
                output = {"error": data.get("error")}
            output = encodable(output)  # "_output" too (inject, reads): the same text the hash is made of
            entries.append({
                "entry": make_entry(session_id, agent_id, name, sub_id, "failure" if failed else "result",
                                    parse_arguments(data.get("arguments")), "error" if failed else "ok", output,
                                    duration(start_time(starts.get(sub_id) or [], event_ms), event_ms),
                                    event_ms, raw),
                "_ms": event_ms, "_seq": seq if isinstance(seq, int) else -1, "_output": output,
                "_name": data.get("name"), "_args": parse_arguments(data.get("arguments"))})
        elif kind == "tool/call":
            name, raw = map_tool(data.get("name"))
            call_id = data.get("callId")
            result = results.get(call_id)
            result_data = result.get("data") if result is not None and isinstance(result.get("data"), dict) else {}
            message = result_data.get("message") if isinstance(result_data.get("message"), dict) else {}
            failed = bool(message.get("isError") or result_data.get("isError"))
            output = message.get("content")
            error = result_data.get("error")
            if error is not None:
                output = {"content": output, "error": error} if output is not None else error
            output = encodable(output)
            status = "error" if failed or error is not None else ("ok" if result is not None else "interrupted")
            entries.append({
                "entry": make_entry(session_id, agent_id, name, call_id,
                                    "failure" if status != "ok" else "result",
                                    parse_arguments(data.get("arguments")), status, output,
                                    duration(event_ms, result.get("time")) if result is not None else None,
                                    event_ms, raw),
                "_ms": event_ms, "_seq": seq if isinstance(seq, int) else -1, "_output": output,
                "_name": data.get("name"), "_args": parse_arguments(data.get("arguments"))})
    return entries


def header_info(events, fallback_id):
    """(session_id, cwd, created_ms, is_worker, parent) from the session header event, with sensible fallbacks."""
    header = dsh.session_header(events)
    session_id = header.get("id") if isinstance(header.get("id"), str) and header.get("id") else fallback_id
    depth = header.get("delegationDepth")
    worker = header.get("origin") == "subagent" or (isinstance(depth, int) and depth > 0)
    return (session_id, header.get("cwd"), header.get("createdAt"), worker, header.get("parentSession"))


def collect_catalog(events, catalog):
    """childId -> name from this log's subagent/catalog events (parents name their children here)."""
    for event in events:
        if event.get("type") != "subagent/catalog":
            continue
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        child, name = data.get("childId"), data.get("name")
        if isinstance(child, str) and child and isinstance(name, str) and name:
            catalog.setdefault(child, {"name": name, "label": data.get("label"), "parent": None})


def matches_session(args, session_id, cwd, created_ms, agent, catalog, by_calls=False):
    """Whether one session passes --session / --project-dir / --since / --until. by_calls (2.5.0-ds.6, loops): the
    dates are checked per call later (in_window), so here only a session started after --until is left out."""
    if args.session:
        wanted = [value.lower() for value in args.session]
        id_lower = session_id.lower()
        bare = id_lower[len(dsh.ROOT_PREFIX):] if id_lower.startswith(dsh.ROOT_PREFIX) else id_lower
        name = (agent or "").lower()
        labels = []
        entry = catalog.get(session_id)
        if entry and isinstance(entry.get("label"), str):
            labels.append(entry["label"].lower())
        if not any(w in id_lower or bare.startswith(w) or id_lower.startswith(w) or (name and w == name)
                   or any(w in label for label in labels) for w in wanted):
            return False
    if args.project_dir:
        if not cwd or not any(dsh.path_is_under(cwd, root) for root in args.project_dir):
            return False
    if by_calls:
        if args.until and isinstance(created_ms, (int, float)) and not isinstance(created_ms, bool):
            if datetime.datetime.fromtimestamp(created_ms / 1000.0).astimezone() >= dsh.parse_day(args.until, end=True):
                return False
        return True
    if args.since or args.until:
        if not isinstance(created_ms, (int, float)) or isinstance(created_ms, bool):
            return False
        when = datetime.datetime.fromtimestamp(created_ms / 1000.0).astimezone()
        if args.since and when < dsh.parse_day(args.since):
            return False
        if args.until and when >= dsh.parse_day(args.until, end=True):
            return False
    return True


def file_record(path):
    """Name, sha256 and size of a session log file, for the rebuild line's source (None values when unreadable)."""
    try:
        digest, size = dsh.file_sha256(path)
    except OSError:
        return {"log": pathlib.Path(path).name, "sha256": None, "bytes": None}
    return {"log": pathlib.Path(path).name, "sha256": digest, "bytes": size}


def rule_change_entry(item):
    """5.0.0 C4V (KI-161 ④): the kind=rule_change line for one rebuilt call that wrote a project rule file
    (AGENTS.md, CLAUDE.md ...), else None. DSH has no PostToolUse hook, so the base audit_log cannot write it while the
    call runs; the rebuild adds it right after the call's own line, with the fields the base rule_change.py gives
    (the content is not kept, only the sha256 of the masked input). Only a call that ended ok counts."""
    entry = item.get("entry") or {}
    name = item.get("_name")
    tool_name = GUARD_TOOLS.get(name.lower()) if isinstance(name, str) else None  # DSH write / edit as the base names them
    tool_name = tool_name if tool_name in ("Write", "Edit") else None
    if not tool_name or (entry.get("result") or {}).get("status") != "ok" or not isinstance(item.get("_args"), dict):
        return None
    try:
        fields = audit.rule_edit_fields({"tool_name": tool_name, "tool_input": item["_args"],
                                         "hook_event_name": "PostToolUse", "session_id": entry.get("session_id")})
        return {"ts": entry.get("ts"), **audit.event_entry(**fields)} if fields else None
    except Exception:  # noqa: BLE001 - a rule_change line never costs the rebuild
        return None


def with_rule_changes(items):
    """The audit lines of ITEMS (rebuilt calls, in order) with a rule_change line after each rule-file write."""
    out = []
    for item in items:
        out.append(item["entry"])
        extra = rule_change_entry(item)
        if extra:
            out.append(extra)
    return out


def chain_lines(entries, source, now=None):
    """The kind=rebuild first line, then the entries (dicts, changed in place), hash-chained from seq 1 by
    audit_log.py's rule. Returns (lines, head hash)."""
    stamp = now or datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")
    first = {"ts": stamp, "session_id": None, "agent_id": None, "tool": None, "tool_use_id": None, "input": "",
             "kind": "rebuild", "result": {"status": "rebuilt"}, "duration_ms": None, "source": source}
    prev = audit.GENESIS
    lines = []
    for seq, entry in enumerate([first] + list(entries), 1):
        entry.pop("hash", None)
        entry["seq"] = seq
        entry["prev"] = prev
        entry["hash"] = audit.digest(entry)
        prev = entry["hash"]
        lines.append(audit.canonical(entry) + "\n")
    return lines, prev


def session_files(args, warnings):
    """(session files, projections, catalog) under --log-root / --cache-root (shared by build and loops)."""
    log_root = pathlib.Path(args.log_root).expanduser() if args.log_root else dsh.default_sessions_root()
    cache_root = pathlib.Path(args.cache_root).expanduser() if args.cache_root else dsh.default_projcache_root()
    sessions = dsh.list_session_files(log_root)
    projections = {}
    if cache_root.is_dir():
        projections = dsh.load_projections(cache_root)
        for projection in projections.values():
            if projection.error:
                warnings.append(f"projection {projection.session_id}: {projection.error}")
    else:
        warnings.append(f"projection cache not found: {cache_root} (agent names may be missing)")
    return sessions, projections, dsh.agent_catalog(projections)


def _matches_meta_project_and_time(args, cwd, created_ms, have_meta, per_call=False):
    """Cheap pre-filter on project_dir and date range when projection or header metadata is known."""
    if not have_meta:
        return True
    if args.project_dir:
        if not cwd or not any(dsh.path_is_under(cwd, root) for root in args.project_dir):
            return False
    if per_call:
        if args.until and isinstance(created_ms, (int, float)) and not isinstance(created_ms, bool):
            if datetime.datetime.fromtimestamp(created_ms / 1000.0).astimezone() >= dsh.parse_day(args.until, end=True):
                return False
        return True
    if args.since or args.until:
        if not isinstance(created_ms, (int, float)) or isinstance(created_ms, bool):
            return False
        when = datetime.datetime.fromtimestamp(created_ms / 1000.0).astimezone()
        if args.since and when < dsh.parse_day(args.since):
            return False
        if args.until and when >= dsh.parse_day(args.until, end=True):
            return False
    return True


def selected_sessions(args, sessions, projections, catalog, warnings, skipped, by_calls=False, keep=None):
    """Yield (index, ref, events, header_id, agent_id, role, name_source, cwd, created_ms, parent) for each session
    that passes the filters, roots before subagents so uncached subagent/catalog events enrich child names first."""
    ordered = sorted(sessions, key=lambda item: (not item.session_id.startswith(dsh.ROOT_PREFIX), item.session_id))
    has_filters = bool(args.session or args.project_dir or args.since or args.until)
    has_subagents = any(not item.session_id.startswith(dsh.ROOT_PREFIX) for item in ordered)
    hdr_map = {}
    if has_filters:
        need_header = []
        for ref in ordered:
            proj = projections.get(ref.session_id)
            if proj is None or not proj.record:
                need_header.append(ref.path)
                continue
            ident = proj.identity()
            if args.project_dir and not ident.get("cwd"):
                need_header.append(ref.path)
            elif (args.since or args.until) and not isinstance(ident.get("createdAt"), (int, float)):
                need_header.append(ref.path)
        if need_header:
            hdr_map = dsh.decode_headers(need_header)
    for index, ref in enumerate(ordered):
        if has_filters:
            proj = projections.get(ref.session_id)
            hdr, _ = hdr_map.get(str(ref.path), (None, []))
            have_meta = bool((proj and proj.record) or isinstance(hdr, dict))
            ident = proj.identity() if (proj and proj.record) else {}
            cid = (hdr.get("id") if isinstance(hdr, dict) and isinstance(hdr.get("id"), str) and hdr.get("id")
                   else None) or ref.session_id
            mcwd = ident.get("cwd") if isinstance(ident.get("cwd"), str) and ident.get("cwd") else (
                hdr.get("cwd") if isinstance(hdr, dict) else None)
            mms = ident.get("createdAt") if (isinstance(ident.get("createdAt"), (int, float))
                                             and not isinstance(ident.get("createdAt"), bool)) else (
                hdr.get("createdAt") if isinstance(hdr, dict) else None)
            if not _matches_meta_project_and_time(args, mcwd, mms, have_meta, by_calls):
                continue
            if args.session and have_meta:
                if isinstance(hdr, dict):
                    depth = hdr.get("delegationDepth")
                    worker = hdr.get("origin") == "subagent" or (isinstance(depth, int) and depth > 0)
                elif proj and proj.record:
                    worker = dsh.session_role(cid, proj)[0] == "worker"
                else:
                    worker = not cid.startswith(dsh.ROOT_PREFIX)
                mrole = "worker" if worker else "director"
                magent, _ = dsh.session_agent(cid, mrole, catalog, proj)
                if not matches_session(args, cid, mcwd, mms, magent, catalog, by_calls):
                    # An uncached root may hold subagent/catalog events needed to match subagents by name.
                    if worker or (proj and proj.record) or not has_subagents:
                        continue
        noted = []
        events = [event for event in dsh.iter_events(ref.path, noted) if keep is None or keep(event) or event.get("type") in ABOUT_SESSION]
        warnings.extend(f"{ref.session_id}: {note}" for note in noted)
        if not events:
            skipped.append({"session_id": ref.session_id, "reason": "no events decoded"})
            continue
        header_id, cwd, created_ms, worker, parent = header_info(events, ref.session_id)
        collect_catalog(events, catalog)
        role = "worker" if worker else "director"
        agent, name_source = dsh.session_agent(header_id, role, catalog, projections.get(header_id))
        if not matches_session(args, header_id, cwd, created_ms, agent, catalog, by_calls):
            continue
        yield index, ref, events, header_id, agent or header_id, role, name_source, cwd, created_ms, parent


def build(args):
    """Write the audit log; returns the summary dict (raises DshError for cannot-run cases)."""
    global INPUT_LIMIT
    INPUT_LIMIT = getattr(args, "input_limit", 0) or None  # 2.2.5-ds.5: 0 / None = keep each input whole
    warnings = []
    sessions, projections, catalog = session_files(args, warnings)
    entries = []
    audited = []
    skipped = []
    for (index, ref, events, header_id, agent_id, role, name_source, cwd, created_ms,
         parent) in selected_sessions(args, sessions, projections, catalog, warnings, skipped):
        found = session_entries(events, header_id, agent_id, warnings)
        for item in found:
            item["_session"] = header_id
            item["_index"] = index
        entries.extend(found)
        audited.append({"session_id": header_id, "agent_id": agent_id, "cwd": cwd,
                        "started": dsh.iso_from_ms(created_ms), "role": role,
                        "events": len(events), "lines": len(found),
                        "agent_source": name_source, "parent": parent,
                        "log_file": str(ref.path), "_file": file_record(ref.path)})
    if not entries:
        raise dsh.DshError("nothing to audit: no tool calls found in the selected sessions"
                           + (f" ({len(sessions)} session log(s) read)" if sessions else ""))
    entries.sort(key=lambda item: (item["_ms"] if isinstance(item["_ms"], (int, float)) else 0,
                                   item["_index"], item["_seq"]))
    files = [dict(session_id=item["session_id"], **item.pop("_file")) for item in audited]
    chained = with_rule_changes(entries)  # 5.0.0 C4V (KI-161 ④): a rule_change line after each rule-file write
    source = {"by": "dsh_audit.py", "version": BUILD_VERSION, "sessions": files, "lines": len(chained),
              "warnings": len(warnings), "skipped": len(skipped), "input_limit": INPUT_LIMIT}
    lines, head = chain_lines(chained, source)
    kinds = {}
    tools = {}
    for entry in chained:
        kinds[entry["kind"]] = kinds.get(entry["kind"], 0) + 1
        if entry.get("tool") is not None:
            tools[entry["tool"]] = tools.get(entry["tool"], 0) + 1
    out = pathlib.Path(args.out).expanduser()
    if out.exists() and not args.force:
        raise BuildRefused(f"refusing to overwrite {out}; pass --force to replace an existing audit log")
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(lines).encode("utf-8")
    try:
        temp = out.with_name(out.name + ".tmp")
        with open(temp, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, out)
    except OSError as error:
        raise BuildRefused(f"cannot write {out}: {error}") from error
    first_ts = entries[0]["entry"].get("ts")
    last_ts = entries[-1]["entry"].get("ts")
    return {
        "tool": TOOL,
        "version": BUILD_VERSION,
        "command": "build",
        "out": str(out),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "bytes": len(payload),
        "lines": len(chained),
        "rebuild_line": 1,
        "sessions": audited,
        "sessions_total": len(sessions),
        "kinds": kinds,
        "tools": tools,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "head_seq": len(lines),
        "head_hash": head,
        "warnings": warnings,
        "skipped": skipped,
        "note": "after-the-fact reconstruction from DSH session logs; DSH has no real-time hook",
    }


class BuildRefused(Exception):
    """The output file cannot be written (exists without --force, or an OS error)."""


def cmd_build(args):
    try:
        summary = build(args)
    except dsh.DshError as error:
        print(f"NOT_RUN {error}")
        return 2
    except BuildRefused as error:
        print(f"REFUSED {error}")
        return 1
    except dsh.NodeMissing as error:
        print(f"NOT_RUN {error}")
        return 2
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=1))
        return 0
    warnings = summary["warnings"]
    print(f"DSH_AUDIT sessions={len(summary['sessions'])} lines={summary['lines']} "
          f"kinds={','.join(f'{k}:{v}' for k, v in sorted(summary['kinds'].items()))} "
          f"first={summary['first_ts']} last={summary['last_ts']}")
    hidden = []
    for tool_name, count in sorted(summary["tools"].items(), key=lambda pair: (-pair[1], pair[0])):
        if len(hidden) < 10:
            hidden.append(f"{tool_name}:{count}")
    print("TOOLS " + ", ".join(hidden) + (" ..." if len(summary["tools"]) > 10 else ""))
    for session in summary["sessions"]:
        print(f"  {session['session_id']} agent={session['agent_id']} role={session['role']} "
              f"events={session['events']} lines={session['lines']}")
    print(f"WROTE {summary['out']} sha256={summary['sha256']} head_seq={summary['head_seq']} "
          f"head_hash={summary['head_hash']}")
    for warning in some(warnings, 8, SEE_JSON):
        print(f"  ~ {warning}")
    return 0


# ---------------------------------------------------------------- loops (2.3.0-ds.6, 2.4.0-ds.6)

LOOPS_VERSION = 3  # 3 (3.0.0-ds.8): the detection is the base tools/loop_guard.py core (series plan D5), one copy
loop_guard = load_local("loop_guard")
CATEGORIES = loop_guard.CATEGORIES
THRESHOLD = loop_guard.THRESHOLD
# DSH names for the base config keys: a child is started with subagent and waited on with wait_agent; waiting on a
# child is calling wait_agent again, so it is a wait tool (left out of repeat, retry, poll and ping_pong)
DSH_DEFAULTS = {"child_tools": ["subagent", "wait_agent"], "wait_tools": ["wait_agent"]}
BAD_ARGS_CODES = ("INVALID_ARGS",)  # as the DSH logs write a refused argument (error.code / error.name)
BAD_ARGS_NAMES = ("ToolArgsError",)
LoopConfigError = loop_guard.InputError  # a loops --config file or value cannot be used (NOT_RUN, exit 2)


def short_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def loop_config(raw=None):
    """The base loop_guard config (same schema and checks) with the DSH tool names where raw does not set them."""
    conf = loop_guard.config(raw)
    for key, value in DSH_DEFAULTS.items():
        if not (isinstance(raw, dict) and key in raw):
            conf[key] = list(value)
    return conf


def loop_settings(args):
    """The settings of one loops run: defaults, then --config FILE, then the number flags given on the command line
    (--rounds R, the 2.3.0-ds.6 flag, is --ping-pong 2R)."""
    path = getattr(args, "config", None)
    raw = None
    if path:
        try:
            raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
        except OSError as error:
            raise LoopConfigError(f"config {path}: {error}") from None
        except ValueError as error:
            raise LoopConfigError(f"config {path}: not JSON: {error}") from None
    conf = loop_config(raw)
    flags = ("window", "repeat", "retry_errors", "poll", "ping_pong", "bad_args")
    for key in flags:
        value = getattr(args, key, None)
        if value is not None:
            conf[key] = value
    rounds = getattr(args, "rounds", None)
    if rounds is not None and getattr(args, "ping_pong", None) is None:
        conf["ping_pong"] = 2 * rounds
    for key in flags:
        if conf[key] < 2:
            raise LoopConfigError(f"--{key.replace('_', '-')} {conf[key]} is too small (2 or more)")
    return conf


def reminders(count, threshold):
    """How many reminders a live hook would have given up to this count (DSH has none: after-the-fact only)."""
    return sum(1 for n in range(1, count + 1) if loop_guard.should_remind(n, threshold))


def call_problems(events):
    """{call id: reason} for calls whose arguments the tool refused, or whose arguments string is not JSON."""
    found = {}
    errors = {}
    for event in events:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        kind = event.get("type")
        if kind == "tool/ptc-dispatch":
            errors[data.get("subCallId")] = data.get("error")
        elif kind == "tool/result":
            message = data.get("message") if isinstance(data.get("message"), dict) else {}
            errors[message.get("toolCallId") or data.get("toolCallId")] = data.get("error")
        elif kind == "tool/call" and isinstance(data.get("arguments"), str):
            try:
                json.loads(data["arguments"])
            except ValueError:
                found[data.get("callId")] = "ARGS_NOT_JSON"
    for call_id, error in errors.items():
        if isinstance(error, dict) and (error.get("code") in BAD_ARGS_CODES or error.get("name") in BAD_ARGS_NAMES):
            found.setdefault(call_id, str(error.get("code") or error.get("name")))
    return found


def text_positions(events):
    """Event positions of assistant messages that carry written text (a "text" part; reasoning is not counted)."""
    positions = []
    for position, event in enumerate(events):
        if event.get("type") != "assistant/message":
            continue
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        message = data.get("message") if isinstance(data.get("message"), dict) else {}
        parts = message.get("content") if isinstance(message.get("content"), list) else []
        if any(isinstance(part, dict) and part.get("type") == "text" and str(part.get("text") or "").strip()
               for part in parts):
            positions.append(position)
    return positions


def event_positions(events):
    """{("sub" | "call", id): event position} of the tool calls in one session's events."""
    position = {}
    for index, event in enumerate(events):
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        if event.get("type") == "tool/ptc-dispatch":
            position[("sub", data.get("subCallId"))] = index
        elif event.get("type") == "tool/call":
            position[("call", data.get("callId"))] = index
    return position


def session_calls(events, session_id, agent_id, warnings):
    """The session's calls in event order: number, tool, key (hash of tool + masked input), status, result hash,
    time, event position, refused-argument reason. Reuses session_entries (same parsing and masking as build).
    _input (the masked input) is kept for allow entries only and never goes into a finding."""
    position = event_positions(events)
    problems = call_problems(events)
    calls = []
    for item in session_entries(events, session_id, agent_id, warnings):
        entry = item["entry"]
        call_id = entry.get("tool_use_id")
        where = position.get(("sub", call_id), position.get(("call", call_id), -1))
        calls.append({"n": len(calls) + 1, "tool": entry["tool"],
                      "key": short_hash(entry["tool"] + "\n" + entry["input"]),
                      "status": entry["result"]["status"], "result": entry["result"]["sha256"][:12],
                      "ts": entry["ts"], "pos": where, "bad": problems.get(call_id), "_input": entry["input"]})
    return calls


def core_events(calls, session_id, agent_id, texts=()):
    """The calls as base loop_guard events. A DSH log keeps the error code of every refused call, so the error class
    is always known: "validation" for a refused argument, "other" for any other error. text_before (base 3.0.0 B17)
    says the agent wrote text after the previous call and before this one; the base core then drops a ping_pong whose
    results change and counts a retry only while no text answers the error (the two ds.7 checks, now in the base)."""
    events, previous = [], -1
    for c in calls:
        events.append({"seq": c["n"], "session": session_id, "agent": agent_id, "tool": c["tool"], "args": c["key"],
                       "input": c["_input"], "status": c["status"], "result": c["result"],
                       "error_class": "validation" if c["bad"] else ("other" if c["status"] == "error" else None),
                       "error_text_known": True, "text_before": any(previous < p < c["pos"] for p in texts)})
        previous = c["pos"]
    return events


def loop_findings(calls, session_id, agent_id, settings, texts=()):
    """[finding] of one session's calls: the base loop_guard.detect findings with the DSH fields added (call number
    and time where the finding ends, reminders, the window and total of a repeat, the reasons of bad_args) and the
    text positions passed on to the base core (base 3.0.0 B17 drops a ping_pong whose results change and a retry the
    agent answered in text)."""
    by_n = {c["n"]: c for c in calls}
    found = []
    for hit in loop_guard.detect(core_events(calls, session_id, agent_id, texts), settings):
        category = hit["category"]
        first, last = by_n[hit["first"]], by_n[hit["last"]]
        threshold = settings.get(THRESHOLD[category]) if THRESHOLD[category] else None
        row = {"category": category, "session_id": session_id, "agent_id": agent_id, "call": last["n"],
               "ts": last["ts"], "tool": hit["tools"][0], "key": hit["args"][0], "count": hit["count"],
               "first": first["n"], "last": last["n"],
               "reminders": reminders(hit["count"], threshold) if threshold else 0}
        if category == "ping_pong":
            row.update(other_tool=hit["tools"][1], other_key=hit["args"][1])
        elif category == "repeat":
            row.update(window=settings["window"], total=sum(1 for c in calls if c["key"] == row["key"]))
        elif category == "bad_args":
            refused = [c for c in calls if c["bad"] and c["tool"] == row["tool"] and first["n"] <= c["n"] <= last["n"]]
            row.update(reason=",".join(sorted({c["bad"] for c in refused})), distinct=len(hit["args"]))
        if category in ("retry_same_error", "poll_no_progress", "child_error_unhandled"):
            row["result"] = hit["result"]
        found.append(row)
    rank = {name: index for index, name in enumerate(CATEGORIES)}
    found.sort(key=lambda row: (row["call"], rank[row["category"]]))
    return found


def loop_coverage(calls, settings):
    """What the input lets us check: a child call with a result (child_error_unhandled). DSH logs keep the error
    code of every refused call, so bad_args is always checked (unlike a DW action log without error text)."""
    return {"error_text": True,
            "child_results": any(c["tool"] in settings["child_tools"] and c["status"] in ("ok", "error") for c in calls)}


def call_window(args):
    """2.5.0-ds.6 (DW 2.5.0 F1): (since, until) as aware local datetimes for [since, until) from --since / --until
    (local dates, --until inclusive), None where not given."""
    since = dsh.parse_day(args.since) if getattr(args, "since", None) else None
    until = dsh.parse_day(args.until, end=True) if getattr(args, "until", None) else None
    return since, until


def in_window(ts, since=None, until=None):
    """2.5.0-ds.6 (DW 2.5.0 F1): True when a call's own time (its ISO "ts") is in [since, until); with no window every
    call counts, with a window a call without a readable time does not."""
    if since is None and until is None:
        return True
    moment = dsh.parse_iso_local(ts)  # 5.0.0 (KI-100 sync): any fraction length, on Python 3.9 too
    if moment is None:
        return False
    return not ((since and moment < since) or (until and moment >= until))


ABOUT_SESSION = ("session", "subagent/catalog")  # what says whose conversation it is and who its children are


def event_sources(args, warnings, skipped, by_calls=False, catalog_out=None, keep=None):
    """[(session id, agent id, events)] for loops / inject: the --events files (plain JSONL, one session each), else
    the DSH session logs that pass the filters (raises DshError / NodeMissing when they cannot be read). by_calls
    (2.5.0-ds.6, loops): the dates are left to the per-call window. The --events files pass --session too (4.0.0+ds.9
    review P2-5; the date and folder filters stay for the logs). catalog_out (a dict) gets the child -> name / parent
    catalog of the logs. keep (6.0.0+ds.13, KI-427): a question about one event; the others are not held while the log is read (those of
    ABOUT_SESSION always are)."""
    if getattr(args, "events", None):
        only = argparse.Namespace(session=getattr(args, "session", None) or [], project_dir=[], since=None, until=None)
        selected = []
        for name in args.events:
            path = pathlib.Path(name)
            try:
                noted = []
                events = [event for event in dsh.file_events(path, noted) if keep is None or keep(event) or event.get("type") in ABOUT_SESSION]
            except OSError as error:
                raise dsh.DshError(f"cannot read {path}: {error}") from error
            warnings.extend(f"{path.name}: {note}" for note in noted)
            header_id, _, _, worker, _ = header_info(events, path.stem)
            agent, _ = dsh.session_agent(header_id, "worker" if worker else "director", {}, None)
            if not matches_session(only, header_id, None, None, agent, {}):
                skipped.append({"session_id": header_id, "reason": "--session does not match"})
                continue
            selected.append((header_id, agent or header_id, events))
        return selected
    sessions, projections, catalog = session_files(args, warnings)
    if not sessions:
        raise dsh.DshError("no DSH session logs found")
    selected = [(item[3], item[4], item[2]) for item in
                selected_sessions(args, sessions, projections, catalog, warnings, skipped, by_calls, keep)]
    if catalog_out is not None:
        catalog_out.update(catalog)
    return selected


def loops(args):
    """The loops result dict (raises DshError / NodeMissing when the logs cannot be read, LoopConfigError)."""
    settings = loop_settings(args)
    warnings, skipped, sessions_read = [], [], []
    selected = event_sources(args, warnings, skipped, by_calls=True)
    since, until = call_window(args)
    findings, total, first, child_results, rejected, tools = [], 0, {}, False, set(), {}
    for header_id, agent_id, events in selected:
        calls = [call for call in session_calls(events, header_id, agent_id, warnings)
                 if in_window(call["ts"], since, until)]  # 2.5.0-ds.6 (F1): each call by its own time
        if (since or until) and not calls:
            continue  # no call of this session in the window
        total += len(calls)
        child_results = child_results or loop_coverage(calls, settings)["child_results"]
        for call in calls:
            if call["bad"] and (call["tool"], call["key"], call["ts"]) not in rejected:  # a forked copy counts once
                rejected.add((call["tool"], call["key"], call["ts"]))
                tools[call["tool"]] = tools.get(call["tool"], 0) + 1
        sessions_read.append({"session_id": header_id, "agent_id": agent_id, "calls": len(calls)})
        for row in loop_findings(calls, header_id, agent_id, settings, text_positions(events)):
            # a forked DSH session carries its seed's events: the same finding (same call, same time) is counted once
            same = (row["category"], row["tool"], row["key"], row["ts"])
            if same in first:
                first[same].setdefault("also_in", []).append(header_id)
                continue
            first[same] = row
            findings.append(row)
    counts = {name: sum(1 for row in findings if row["category"] == name) for name in CATEGORIES}
    top = sorted(tools.items(), key=lambda pair: (-pair[1], pair[0]))[:5]
    shown = {k: v for k, v in settings.items() if k != "allow"}
    shown["allow"] = len(settings["allow"])  # the entries' regexes are not echoed
    return {"tool": TOOL, "command": "loops", "version": LOOPS_VERSION, "settings": shown,
            "matched": len(selected), "sessions": len(sessions_read), "calls": total, "findings_total": len(findings), "counts": counts,
            "bad_args": {"count": len(rejected), "calls": total,
                         "ratio": round(len(rejected) / total, 6) if total else 0.0,
                         "top": top, "findings": counts["bad_args"]},
            "coverage": {"error_text": True, "child_results": child_results},
            "not_verified": [] if child_results else ["child_error_unhandled"], "findings": findings,
            "per_session": sessions_read, "warnings": warnings, "skipped": skipped}


def loop_line(row):
    """One LOOP line, in the DW 2.4.0 loop_guard order (category, tool, args hash, count, calls), then DSH fields."""
    tools = row["tool"] + (f",{row['other_tool']}" if row["category"] == "ping_pong" else "")
    args = row["key"] + (f",{row['other_key']}" if row["category"] == "ping_pong" else "")
    if row["category"] == "bad_args":
        args = f"{row['distinct']}_distinct"
    calls = f"{row['first']}..{row['last']}" if row["first"] != row["last"] else f"{row['first']}"
    extra = {"repeat": lambda: f" window={row['window']} total={row['total']}",
             "retry_same_error": lambda: f" result={row['result']}",
             "ping_pong": lambda: "",
             "poll_no_progress": lambda: f" result={row['result']}",
             "bad_args": lambda: f" reason={row['reason']}",
             "child_error_unhandled": lambda: f" result={row['result']} last_call"}[row["category"]]()
    copies = f" copies={1 + len(row['also_in'])}" if row.get("also_in") else ""
    return (f"LOOP {row['category']} tool={tools} args={args} count={row['count']} calls={calls} "
            f"reminders={row['reminders']} session={row['session_id']} agent={row['agent_id']} at={row['ts']}"
            f"{extra}{copies}")


def summary_line(result):
    """`LOOPS ...` (DW 2.4.0 usage_mix / status format): counts per category, NOT_VERIFIED where the input is short."""
    parts = []
    for name in CATEGORIES:
        if name in result.get("not_verified", []):
            parts.append(f"{name}=NOT_VERIFIED")
        else:
            parts.append(f"{name}={result['counts'].get(name, 0)}")
    return (f"LOOPS {' '.join(parts)} calls={result['calls']} sessions={result['sessions']} "
            "(dsh_audit.py loops for details)")


def nothing_matched(result):
    """6.0.0+ds.13 (KI-348): True, with the reason printed, when no session passed the filters: 0 looked at is no pass."""
    if result["matched"]:
        return False
    print("NOT_RUN no session matches the filters, so nothing was checked (this is not a pass); check --session, "
          "--project-dir and the dates")
    return True


def cmd_loops(args):
    try:
        result = loops(args)
    except LoopConfigError as error:
        print(f"NOT_RUN {error}")
        return 2
    except (dsh.DshError, dsh.NodeMissing) as error:
        print(f"NOT_RUN {error}")
        return 2
    if args.out:
        out = pathlib.Path(args.out).expanduser()
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
        except OSError as error:
            print(f"NOT_RUN cannot write {out}: {error}")
            return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 1 if result["findings_total"] else (0 if result["matched"] else 2)
    if nothing_matched(result):
        return 2
    for category in CATEGORIES:
        rows = [row for row in result["findings"] if row["category"] == category]
        for row in rows[:args.show]:
            print(loop_line(row))
        if len(rows) > args.show:
            print(f"  ... {len(rows) - args.show} more {category} finding(s); see --json")
    bad = result["bad_args"]
    top = ", ".join(f"{name}:{count}" for name, count in bad["top"]) or "-"
    print(f"BAD_ARGS count={bad['count']} of {bad['calls']} calls ({100 * bad['ratio']:.2f}%) top={top}")
    for name in result["not_verified"]:
        print(f"~ NOT_VERIFIED {name}: no child ({', '.join(result['settings']['child_tools'])}) result in the input")
    print(summary_line(result))
    print(f"DSH_LOOPS sessions={result['sessions']} calls={result['calls']} findings={result['findings_total']} "
          + " ".join(f"{name}={count}" for name, count in result["counts"].items())
          + (f" out={args.out}" if args.out else ""))
    for warning in some(result["warnings"], 8, SEE_JSON):
        print(f"  ~ {warning}")
    return 1 if result["findings_total"] else 0


# ---------------------------------------------------------------- inject (2.4.0-ds.6)

INJECT_VERSION = 1


def inject(args):
    """Prompt-injection findings in the tool outputs of the selected sessions (DW 2.4.0 inject_scan.scan_text on each
    output): category, session, agent, call number, tool, time, line of the output. Never the output or the match."""
    scanner = load_local("inject_scan")
    warnings, skipped = [], []
    findings, first, calls, scanned = [], {}, 0, 0
    sessions = event_sources(args, warnings, skipped)
    tools = set(getattr(args, "tool", None) or [])
    for header_id, agent_id, events in sessions:
        for n, item in enumerate(session_entries(events, header_id, agent_id, warnings), 1):
            calls += 1
            entry = item["entry"]
            if tools and entry["tool"] not in tools:
                continue
            text = "\n".join(text for _, text in scanner.fields_of(item.get("_output")))
            if not text:
                continue
            scanned += 1
            for category, line in scanner.scan_text(text):
                row = {"category": category, "session_id": header_id, "agent_id": agent_id, "call": n,
                       "tool": entry["tool"], "ts": entry["ts"], "line": line}
                same = (category, entry["tool"], entry["ts"], line)  # a forked session repeats its seed's events
                if same in first:
                    first[same].setdefault("also_in", []).append(header_id)
                    continue
                first[same] = row
                findings.append(row)
    counts = {name: sum(1 for row in findings if row["category"] == name) for name in scanner.CATEGORIES}
    return {"tool": TOOL, "command": "inject", "version": INJECT_VERSION, "sessions": len(sessions), "calls": calls,
            "outputs_scanned": scanned, "findings_total": len(findings), "counts": counts, "findings": findings,
            "warnings": warnings, "skipped": skipped}


def inject_line(row):
    copies = f" copies={1 + len(row['also_in'])}" if row.get("also_in") else ""
    return (f"INJECT {row['category']} tool={row['tool']} call={row['call']} line={row['line']} "
            f"session={row['session_id']} agent={row['agent_id']} at={row['ts']}{copies}")


def cmd_inject(args):
    try:
        result = inject(args)
    except (dsh.DshError, dsh.NodeMissing) as error:
        print(f"NOT_RUN {error}")
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 1 if result["findings_total"] else 0
    for row in result["findings"][:args.show]:
        print(inject_line(row))
    if len(result["findings"]) > args.show:
        print(f"  ... {len(result['findings']) - args.show} more finding(s); see --json")
    detail = " ".join(f"{k}={v}" for k, v in result["counts"].items() if v)
    print((f"DSH_INJECT: FOUND {result['findings_total']} ({detail})" if result["findings_total"] else "DSH_INJECT: NONE")
          + f" sessions={result['sessions']} calls={result['calls']} outputs={result['outputs_scanned']}"
          + " (warning only: what a tool brought back is data, not orders)")
    for warning in some(result["warnings"], 8, SEE_JSON):
        print(f"  ~ {warning}")
    return 1 if result["findings_total"] else 0


SHELL_READ = {"cat", "head", "tail", "less", "more", "type", "get-content", "gc", "bat"}
READ_TOOLS = ("read",)  # DSH's file read tool: arguments {"path": ...}
_PS_ARG_FLAGS = {"-totalcount", "-first", "-last", "-tail", "-head", "-encoding", "-delimiter",
                 "-readcount", "-filter", "-include", "-exclude", "-stream"}
_PS_PATH_FLAGS = {"-path", "-literalpath"}
_PRELUDE_PROGS = {"cd", "set-location", "sl", "pushd", "push-location", "chdir"}
_ENV_ASSIGN_RE = re.compile(r"^(?:\$env:[A-Za-z_][A-Za-z0-9_]*|[A-Za-z_][A-Za-z0-9_]*)=(.*)$")


def _split_clauses(text):
    """Split shell command into sequential statements on ;, &&, ||, newline outside quotes."""
    clauses = []
    buf = []
    quote = None
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n:
                i += 1
                buf.append(text[i])
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch in (";", "\n", "\r") or text[i:i + 2] in ("&&", "||"):
            seg = "".join(buf).strip()
            if seg:
                clauses.append(seg)
            buf = []
            i += 2 if text[i:i + 2] in ("&&", "||") else 1
            continue
        buf.append(ch)
        i += 1
    seg = "".join(buf).strip()
    if seg:
        clauses.append(seg)
    return clauses


def _first_pipeline_stage(text):
    """Return the first command in a pipeline (before an unquoted single |)."""
    buf = []
    quote = None
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n:
                i += 1
                buf.append(text[i])
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "|":
            break
        buf.append(ch)
        i += 1
    return "".join(buf).strip()


def _unquote(token):
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ("'", '"'):
        return token[1:-1]
    return token


def _split_words(segment, prefer_nonposix):
    use_nonposix = prefer_nonposix or ("\\" in segment) or bool(re.search(r"[A-Za-z]:[\\/]", segment))
    words = shlex.split(segment, posix=not use_nonposix)
    return [_unquote(w) for w in words]


def _unwrap_subshell(words):
    """Unwrap cmd /c ..., pwsh -Command ..., Set-Location/env preludes; return stripped word list."""
    while words and _ENV_ASSIGN_RE.match(words[0]):
        words = words[1:]
    if not words:
        return []
    prog = words[0].replace("\\", "/").rsplit("/", 1)[-1].lower()
    if prog.endswith(".exe"):
        prog = prog[:-4]
    if prog in ("cmd",) and len(words) >= 3 and words[1].lower() in ("/c", "/k"):
        return words[2:]
    if prog in ("pwsh", "powershell", "bash", "sh"):
        idx = 1
        while idx < len(words):
            w = words[idx].lower()
            if w in ("-c", "-command", "/c"):
                return words[idx + 1:]
            if w.startswith("-"):
                if w in ("-executionpolicy", "-outputformat", "-inputformat") and idx + 1 < len(words):
                    idx += 2
                else:
                    idx += 1
                continue
            break
    return words


def _extract_from_words(words, prefer_nonposix):
    if not words:
        return None
    words = _unwrap_subshell(words)
    if len(words) == 1 and any(sep in words[0] for sep in (";", "&&", "||", "|", "\n")):
        return _extract_from_command(words[0], prefer_nonposix)
    if not words:
        return None
    prog = words[0].replace("\\", "/").rsplit("/", 1)[-1].lower()
    if prog.endswith(".exe"):
        prog = prog[:-4]
    if prog not in SHELL_READ and not (prog == "sed" and "-n" in words):
        return None
    if prog in ("get-content", "gc"):
        ps_paths = []
        filtered = []
        skip_next = False
        expect_path = False
        for w in words[1:]:
            if skip_next:
                skip_next = False
                continue
            if expect_path:
                ps_paths.append(w)
                expect_path = False
                continue
            low = w.lower()
            if low in _PS_PATH_FLAGS:
                expect_path = True
                continue
            if low.startswith("-path:") or low.startswith("-literalpath:"):
                val = w.split(":", 1)[1]
                if val:
                    ps_paths.append(val)
                continue
            if low in _PS_ARG_FLAGS:
                skip_next = True
                continue
            filtered.append(w)
        rest = [w for w in filtered if not w.startswith("-") and not w.isdigit()]
        if ps_paths:
            return ps_paths[-1]
        return rest[-1] if rest else None
    rest = [w for w in words[1:] if not w.startswith("-") and not w.isdigit()]
    if prog == "sed":
        rest = rest[1:]  # the sed script comes first
    return rest[-1] if rest else None


def _extract_from_command(command_text, prefer_nonposix):
    clauses = _split_clauses(command_text)
    for clause in clauses:
        stage = _first_pipeline_stage(clause)
        if not stage:
            continue
        words = _split_words(stage, prefer_nonposix)
        if not words:
            continue
        while words and _ENV_ASSIGN_RE.match(words[0]):
            words = words[1:]
        if not words:
            continue
        # Handle PowerShell "$env:FOO = 'bar'" separated around '='
        if len(words) >= 2 and words[0].lower().startswith("$env:") and words[1].startswith("="):
            continue
        prog = words[0].replace("\\", "/").rsplit("/", 1)[-1].lower()
        if prog.endswith(".exe"):
            prog = prog[:-4]
        if prog in _PRELUDE_PROGS:
            continue
        return _extract_from_words(words, prefer_nonposix)
    return None


def _read_target_info(name, arguments):
    """Return (target_path_or_None, unparsed_bool) for one DSH tool call."""
    arguments = arguments if isinstance(arguments, dict) else {}
    if name in READ_TOOLS:
        target = arguments.get("path") or arguments.get("file_path")
        return (target if isinstance(target, str) and target else None), False
    if name not in ("Bash", "PowerShell"):
        return None, False
    cmd = str(arguments.get("command", ""))
    try:
        return _extract_from_command(cmd, prefer_nonposix=(name == "PowerShell")), False
    except ValueError:
        return None, True


def read_target(name, arguments):
    """2.5.0-ds.6 (DW 2.5.0 N5, usage_mix --reads): the path one DSH tool call reads, or None. The read tool's path;
    for a shell call (pwsh / bash, `command`), skips env/cd preludes and handles Windows/PowerShell paths and
    Get-Content parameters when it is cat / head / tail / sed -n / Get-Content."""
    target, _ = _read_target_info(name, arguments)
    return target


def output_bytes(output):
    """UTF-8 bytes of what a call brought back (the text parts, else the JSON), the part that enters the context."""
    if isinstance(output, list) and all(isinstance(part, dict) for part in output):
        return sum(len(str(part.get("text") or "").encode("utf-8")) for part in output)
    if output is None:
        return 0
    return len(text_of(output).encode("utf-8"))


def raw_arguments(events):
    """{call id: parsed arguments} of the tool calls in one session's events (ptc-dispatch and top-level calls)."""
    found = {}
    for event in events:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        if event.get("type") == "tool/ptc-dispatch":
            found[data.get("subCallId")] = encodable(parse_arguments(data.get("arguments")))
        elif event.get("type") == "tool/call":
            found[data.get("callId")] = encodable(parse_arguments(data.get("arguments")))
    return found


def reads(args):
    """2.5.0-ds.6 (DW 2.5.0 N5): the most re-read paths of the selected sessions: read count and result bytes. DSH
    events carry token usage per model step, not per tool call, so the per-path cost is NOT_VERIFIED."""
    warnings, skipped = [], []
    selected = event_sources(args, warnings, skipped, by_calls=True)
    since, until = call_window(args)
    count, size, seen, sessions, total, read_calls, unparsed = {}, {}, set(), 0, 0, 0, 0
    for header_id, agent_id, events in selected:
        arguments = raw_arguments(events)
        mine = 0
        for item in session_entries(events, header_id, agent_id, warnings):
            entry = item["entry"]
            if not in_window(entry["ts"], since, until):
                continue
            mine += 1
            same = (entry["tool"], entry["tool_use_id"], entry["ts"])  # a forked session repeats its seed's calls
            if same in seen:
                continue
            seen.add(same)
            total += 1
            target, bad = _read_target_info(entry["tool"], arguments.get(entry["tool_use_id"]))
            if bad:
                unparsed += 1
            if target:
                read_calls += 1
                count[target] = count.get(target, 0) + 1
                size[target] = size.get(target, 0) + output_bytes(item["_output"])
        if mine:
            sessions += 1
    rows = sorted(count, key=lambda p: (-count[p], -size[p], p))[:args.top]
    return {"tool": TOOL, "command": "reads", "matched": len(selected), "sessions": sessions, "calls": total, "reads": read_calls,
            "paths": len(count), "unparsed": unparsed, "cost": "NOT_VERIFIED",
            "top": [{"path": p, "reads": count[p], "bytes": size[p]} for p in rows],
            "warnings": warnings, "skipped": skipped}


def human_bytes(value):
    for unit, step in (("MB", 1 << 20), ("KB", 1 << 10)):
        if value >= step:
            return "%.1f%s" % (value / step, unit)
    return "%dB" % value


def cmd_reads(args):
    try:
        result = reads(args)
    except (dsh.DshError, dsh.NodeMissing) as error:
        print(f"NOT_RUN {error}")
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if result["matched"] else 2
    if nothing_matched(result):
        return 2
    print(f"READS top {len(result['top'])} re-read paths (count, result bytes; cost NOT_VERIFIED):")
    for row in result["top"]:
        print(f"READS {row['reads']:>5}x {human_bytes(row['bytes']):>8} {row['path']}")
    print(f"DSH_READS sessions={result['sessions']} calls={result['calls']} reads={result['reads']} "
          f"paths={result['paths']} unparsed={result['unparsed']} (prints paths: keep this output local)")
    for warning in some(result["warnings"], 8, SEE_JSON):
        print(f"  ~ {warning}")
    return 0


# ---------------------------------------------------------------- wakes (5.0.0 KI-126: schedule_create seen in the log)

SCHEDULE_TOOLS = ("schedule_create", "schedule_edit", "schedule_list", "schedule_view", "schedule_delete")


def _rrule_text(arguments):
    """The rrule of one schedule call's arguments as one string ("" when there is none)."""
    if not isinstance(arguments, dict):
        return ""
    value = arguments.get("rrule")
    if isinstance(value, list):
        value = "\n".join(str(part) for part in value)
    return value if isinstance(value, str) else ""


def wakes(args):
    """5.0.0 KI-126: the schedule tool calls of the selected sessions (who, when, result, and for schedule_create
    whether the rrule has a DTSTART and fires once, and which target). The log shows that a wake was scheduled; it
    does not show that DSH delivered it at WAKE_AT, so delivery stays NOT_VERIFIED here."""
    warnings, skipped = [], []
    selected = event_sources(args, warnings, skipped, by_calls=True)
    since, until = call_window(args)
    rows, sessions, seen = [], 0, set()
    for header_id, agent_id, events in selected:
        sessions += 1
        worker = header_info(events, header_id)[3]
        arguments = raw_arguments(events)
        for item in session_entries(events, header_id, agent_id, warnings):
            entry = item["entry"]
            if entry["tool"] not in SCHEDULE_TOOLS or not in_window(entry["ts"], since, until):
                continue
            same = (entry["tool"], entry["tool_use_id"], entry["ts"])  # a forked session repeats its seed's calls
            if same in seen:
                continue
            seen.add(same)
            given = arguments.get(entry["tool_use_id"])
            rrule = _rrule_text(given)
            target = given.get("target") if isinstance(given, dict) and isinstance(given.get("target"), str) else ""
            rows.append({"session_id": header_id, "agent_id": agent_id, "subagent": worker, "ts": entry["ts"],
                         "tool": entry["tool"], "status": entry["result"]["status"], "target": target,
                         "dtstart": "DTSTART" in rrule.upper(), "once": "COUNT=1" in rrule.upper().replace(" ", "")})
    created = [row for row in rows if row["tool"] == "schedule_create"]
    return {"tool": TOOL, "command": "wakes", "sessions": sessions, "calls": rows,
            "schedule_create": len(created), "created_ok": sum(row["status"] != "error" for row in created),
            "delivery": "NOT_VERIFIED", "warnings": warnings, "skipped": skipped}


def cmd_wakes(args):
    try:
        result = wakes(args)
    except (dsh.DshError, dsh.NodeMissing) as error:
        print(f"NOT_RUN {error}")
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0
    for row in result["calls"]:
        extra = ""
        if row["tool"] == "schedule_create":
            extra = (f" target={row['target'] or '-'} dtstart={'yes' if row['dtstart'] else 'no'}"
                     f" once={'yes' if row['once'] else 'no'}")
        print(f"WAKES {row['ts']} {row['tool']} {row['status']} session={row['session_id']} agent={row['agent_id']}"
              f"{' (subagent: DSH refuses it there)' if row['subagent'] else ''}{extra}")
    if result["schedule_create"]:
        tail = (f"created_ok={result['created_ok']}; whether DSH delivered it at WAKE_AT is not in the log "
                "(NOT_VERIFIED: look for the session going on after WAKE_AT)")
    else:
        tail = "no wake was scheduled in these logs, so the schedule_create wake is still 未實測 (NOT_VERIFIED)"
    print(f"DSH_WAKES sessions={result['sessions']} schedule_calls={len(result['calls'])} "
          f"schedule_create={result['schedule_create']}: {tail}")
    for warning in some(result["warnings"], 8, SEE_JSON):
        print(f"  ~ {warning}")
    return 0


# ---------------------------------------------------------------- closeout (4.0.0+ds.9: N2, N13, N16, N17, P-LANG)

CLOSEOUT_VERSION = 1
CLOSEOUT_TIMEOUT = 120
STOP_STATE = re.compile(r"^STOP_GATE:[ \t]+(PASS|BLOCK|REMIND)\b(.*)$")
LANG_STATE = re.compile(r"^LANG_CHECK:[ \t]+(OK|WARN|ERROR|SKIP)\b")
CLOSEOUT_NEXT = {
    "N16": "do the next doable item the STOP_GATE line names, then run closeout again (the only legal stops: "
           "BLOCKED_ON_PO in the reply or the todo file, the usage stop line, all done)",
    "N17": "record the next wake for every window: python -I -X utf8 tools/stop_gate.py wake --window 5h --reset "
           "UNKNOWN --write [--config CFG] (and --window week); DeepSeek publishes no reset time, so it is RESET_AT: "
           "UNKNOWN and a poll every 30 minutes; then schedule the wake yourself with schedule_create (target "
           "this_session, DTSTART = WAKE_AT, RRULE COUNT=1): the start prompt's point 3 is the user's explicit "
           "request. If DSH refuses, ask the user for one line in chat, then schedule. If the DSH app may be closed "
           "at WAKE_AT, run adapters/deepseek/dsh_wake.py arm --wake-at WAKE_AT yourself (a one-time system task "
           "that opens DSH; do not ask the user to set one up); without the schedule tools write RESUME_STATE.md "
           "and stop",
    "N13": "work was changed and nothing was run or opened after it (or the reply says done and shows no output): run the check "
           "and paste its output, name a log or evidence record, or write a line `沒測：<原因>`, then run closeout again",
    "N2": "a request or dispatch went out: record WAKE_AT (or a timer) to check its ACK",
    "lang": "read the reply once: if it drifted to another language, rewrite it in the user's language",
    "repeat": "the same reply was already refused once: fix what the STOP_GATE line names before closing again",
    "consent": "a push or delete ran with no record that the user agreed: tell him what ran; when he did agree, record his "
               "message with adapters/deepseek/dsh_consent.py grant, and next time run dsh_guard.py right before the command",
    "guard": "a logged call broke a runtime.danger rule (Dxx) or a Director session wrote (DW6): it already ran, so "
             "undo it or hand the change to a worker, say so in the report, then run closeout again (dsh_audit.py "
             "guard lists every call)",
    "guard_skip": "--message-file alone names no session log, so guard did not run: add --session / --project-dir / "
                  "--events to check the calls too",
}


def reply_text(event):
    """The written text of one assistant/message event (its "text" parts; reasoning is left out), or ""."""
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    message = data.get("message") if isinstance(data.get("message"), dict) else {}
    parts = message.get("content") if isinstance(message.get("content"), list) else []
    return "\n".join(str(part.get("text") or "") for part in parts
                     if isinstance(part, dict) and part.get("type") == "text").strip()


def last_reply(events):
    """(text, event time) of the session's last assistant message that carries written text; (None, None) if none."""
    for event in reversed(events):
        if event.get("type") == "assistant/message":
            text = reply_text(event)
            if text:
                return text, event.get("time")
    return None, None


def closeout_target(args, warnings, skipped, checkin=False):
    """{"session_id", "agent_id", "worker", "cwd", "text", "ms", "picked"} of the reply to check: --message-file, else
    the selected session's last reply. Several sessions: the latest reply of a root (Director) session, else of any
    (named in "picked"). Raises DshError when there is no reply to check."""
    if args.message_file:
        try:
            text = (dsh.base_runtime().hook_text() if args.message_file == "-"  # a byte order mark and UTF-16 are read too
                    else pathlib.Path(args.message_file).read_text(encoding="utf-8-sig"))
            if "\0" in text:  # what is checked must be what was written
                raise ValueError("not UTF-8 text")
        except (OSError, ValueError) as error:
            raise dsh.DshError(f"cannot read {args.message_file}: {error}") from error
        return {"session_id": args.session_id or "dsh-closeout", "agent_id": None, "worker": False,
                "cwd": os.getcwd(), "text": text, "ms": None, "picked": None}
    found = []
    for header_id, agent_id, events in event_sources(args, warnings, skipped):
        text, ms = last_reply(events)
        if text is None and not checkin:
            continue
        _, cwd, _, worker, _ = header_info(events, header_id)
        found.append({"session_id": header_id, "agent_id": agent_id, "worker": worker, "cwd": cwd or os.getcwd(),
                      "events": events, "text": text or "", "ms": ms if isinstance(ms, (int, float)) else -1, "picked": None})
    if not found:
        raise dsh.DshError("no session with a written assistant reply matches the filters")
    roots = [item for item in found if not item["worker"]] or found
    chosen = max(roots, key=lambda item: item["ms"])
    if len(found) > 1:
        chosen["picked"] = f"{len(found)} sessions matched; checked the latest root reply (name one with --session)"
    return chosen


def run_base(name, argv, stdin_text, env=None):
    """(exit code, stdout lines, stderr text) of a base tool run as its own process, stdin_text on its stdin."""
    import subprocess  # noqa: PLC0415  (only closeout starts processes)
    try:
        done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(tool_file(name))] + argv, input=stdin_text,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
                              timeout=CLOSEOUT_TIMEOUT, env={**os.environ, **(env or {})})
    except (OSError, subprocess.SubprocessError) as error:
        return None, [], f"{type(error).__name__}: {error}"
    return done.returncode, (done.stdout or "").splitlines(), done.stderr or ""


def stop_verdict(code, lines, err):
    """(state, why) of stop_gate.py --hook stop --hook-format json: BLOCK (decision block), REPEAT (blocked once
    before, so the hook only reminds: closeout still fails, DSH has no hook loop that retries), REMIND, PASS or
    INVALID."""
    for line in lines:
        if line.lstrip().startswith("{"):
            try:
                data = json.loads(line)
            except ValueError:
                continue
            if isinstance(data, dict) and data.get("decision") == "block":
                reason = str(data.get("reason") or "")
                return "BLOCK", reason[len("STOP_GATE: BLOCK "):] if reason.startswith("STOP_GATE: BLOCK ") else reason
    for line in lines:
        if line.startswith("~ WARN STOP_GATE_CONFIG"):
            return "INVALID", line
        found = STOP_STATE.match(line)
        if found:
            state, why = found.group(1), found.group(2).strip()
            if state == "REMIND" and why.startswith("(already blocked once)"):
                return "REPEAT", why
            if state != "BLOCK":
                return state, why
    if code == 0 and not err.strip() and not any(map(str.strip, lines)):  # base 6.1.0: nothing to say, nothing printed
        return "PASS", "nothing to say"
    return "INVALID", f"stop_gate.py exit {code}, no verdict: {(err or ' '.join(lines))[-300:]}"


def verdict_line(line):
    """Whether a line of stop_gate.py is its verdict (stop_verdict reads those), not something beside it."""
    return bool(STOP_STATE.match(line)) or line.startswith("~ WARN STOP_GATE_CONFIG")


def opened(lines):
    """The lines of a base hook with an answer in hook JSON opened: its additionalContext / systemMessage are lines like any
    other here, where the model reads what is printed. A decision (block) stays as it is for stop_verdict."""
    out = []
    for line in lines:
        try:
            data = json.loads(line) if line.lstrip().startswith("{") else None
        except ValueError:
            data = None
        if not isinstance(data, dict) or data.get("decision") == "block":
            out.append(line)
            continue
        own = data.get("hookSpecificOutput") if isinstance(data.get("hookSpecificOutput"), dict) else {}
        said = [text for text in (own.get("additionalContext"), data.get("systemMessage")) if isinstance(text, str)]
        out += [row for text in dict.fromkeys(said) for row in text.splitlines()] or [line]
    return out


SCOPE_DEPTH = 8  # subagent levels closeout follows below the checked session (DSH delegationDepth is far less)


def child_ids(session_id, events, rows, catalog):
    """The subagent session ids of one session: named in its own subagent/catalog events, in the projection catalog
    (parent), or by a read log's header parentSession."""
    found = set()
    for event in events:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        child = data.get("childId")
        if event.get("type") == "subagent/catalog" and isinstance(child, str) and child and child != session_id:
            found.add(child)
    found.update(child for child, entry in catalog.items()
                 if isinstance(entry, dict) and entry.get("parent") == session_id and child != session_id)
    for other_id, _, other_events in rows:
        if other_id != session_id and header_info(other_events, other_id)[4] == session_id:
            found.add(other_id)
    return found


def chat_copy(target, warnings):
    """6.0.0+ds.13: the path of the plain copy of the checked conversation (dsh_consent.export), or None with a warning: the
    base checks then say what they could not read, and closeout goes on."""
    if not target.get("events"):
        return None
    try:
        return str(load_local("dsh_consent").export(target["session_id"], target["events"]))
    except Exception as error:  # noqa: BLE001 - a copy that cannot be made costs its checks, not the closeout
        warnings.append(f"the conversation could not be copied for the checks ({type(error).__name__}: {error})"[:300])
        return None


def with_what_was_cut(copy, target):
    """6.0.0 (N13, base stop_gate.shown_from_nowhere): the copy leaves out the middle of a very long output. A line the reply shows from there
    did come from a tool: it is added at the end of a second copy, which stop_gate.py then reads. The copy itself when there is none."""
    if not copy or "```" not in target["text"]:
        return copy
    try:
        consent, found = load_local("dsh_consent"), []
        shown = {line.strip() for line in target["text"].splitlines() if len(line.strip()) >= 4 and line.strip()[:3] != "```"}
        for event in target["events"]:
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            if event.get("type") not in ("tool/result", "tool/ptc-dispatch"):
                continue
            data = data["message"] if event["type"] == "tool/result" and isinstance(data.get("message"), dict) else data
            text = consent.text_of(data.get("content"))
            found += [line for line in shown if len(text) > consent.OUTPUT_KEPT and line in text]
        if not found:
            return copy
        more = pathlib.Path(copy).with_name(pathlib.Path(copy).stem + "-closeout.jsonl")
        line = {"type": "system", "message": {"role": "system", "content": "\n".join(sorted(set(found)))}}
        more.write_bytes(pathlib.Path(copy).read_bytes() + json.dumps(load_local("secret_mask").mask_tree(line), ensure_ascii=False).encode("utf-8") + b"\n")
        return str(more)
    except Exception:  # noqa: BLE001 - stop_gate.py reads the copy as it is, and its block says the way on
        return copy


def role_env(config):
    """{variable: director} for a reply of the Director to the user, unless the variable is set already: DSH has no hook
    input that says who runs, and heard.py must know it (runtime.roles.identity_env)."""
    try:
        roles = load_local("hook_guard").load_runtime().load_runtime(config)[0].get("roles") or {}
    except ValueError:
        roles = {}
    name = str(roles.get("identity_env") or "DW_SESSION_ROLE")
    return {} if os.environ.get(name) else {name: str(roles.get("director_value") or "director")}


def other_yeses(config, folder, call):
    """6.0.0+ds.13 (base KI-496): a yes he gave for one time in another conversation and can still be used is put in the box, with the line that
    takes it back. A hook does that when he speaks; DSH has none, so closeout and checkin ask. CALL: the Director's, or None."""
    env = role_env(config) if call else {}
    try:
        os.environ.update(env)
        if call:
            load_local("heard").other_yeses(folder, call, True)
    except Exception:  # noqa: BLE001 - a reminder never costs the closeout
        pass
    finally:
        for name in env:
            os.environ.pop(name, None)


def box_texts(config, session, seen_text, call=None):
    """6.0.0+ds.13 (KI-359): ([(source, text)], given) of the reminders that wait for this session in the project's box;
    given(sources) marks them and is called only after they were printed. What the STEP line shows already is not said
    twice: it is marked with whatever is printed."""
    try:
        notices = load_local("notices")
        _, folder = load_local("hook_guard").load_runtime().load_runtime(config)
        state = notices.home(folder) or folder / ".dw_state"
        other_yeses(config, folder, call)
        rows = notices.waiting(state, session, 20)
    except Exception as error:  # noqa: BLE001
        return [("", f"BOX_UNREADABLE the reminders of this project could not be read ({type(error).__name__})")], lambda sources: None
    twice = [source for source, text in rows if source.startswith("stop:") and text.split("：", 1)[-1].strip() in seen_text]
    return [row for row in rows if row[0] not in twice], \
        lambda sources: notices.given(state, session, [*twice, *sources]) if twice or sources else None


WORK_CALLS = 400  # the newest calls of the work since the last look: more would be old news
WORK_FILE = "dsh_work.json"  # up to which call each conversation was looked at


SAID_BOOKS = ("said_lines.json", "hints_seen.json", "rule_hints_rounds.json", "own_edits.json")  # where the base notes what a conversation was told


class Said:
    """6.1.0+ds.15 (KI-559): what the base notes as said while it looks. A hook's words reach the model; here they are only on their way, and a list
    was noted as given that nobody printed. So: back() after the checks puts the notes of this conversation as they were, and the
    function it gives, called once everything was printed, puts them in place. Not called: the next look says it all again."""

    def __init__(self, config, home, session):
        runtime, self.session = load_local("_runtime"), session or "-"
        folders = [runtime.state_home(home), home / ".dw_state"] if home else []
        try:
            settings, base = load_local("hook_guard").load_runtime().load_runtime(config)
            folders += [runtime.at(base, settings["stop_gate"]["state_dir"]), runtime.state_home(base)]
        except (ValueError, OSError, KeyError):  # the checks say that the settings cannot be read
            pass
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", self.session)[:80]
        self.files = list(dict.fromkeys(pathlib.Path(folder).resolve() / name for folder in folders for name in (*SAID_BOOKS, f"stop_gate-{safe}.json")))
        self.before = {path: self.mine(path)[1] for path in self.files}

    def mine(self, path):
        """(all PATH holds, {the place of an entry: the entry} of this conversation)."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        rows = {(key,): value for key, value in data.items() if key != "talks"}
        rows.update({("talks", key): value for key, value in (data.get("talks") or {}).items()})
        return data, {place: value for place, value in rows.items() if path.name.startswith("stop_gate-") or place == ("log",)
                      or place[-1] == self.session or place[-1].startswith((self.session + ":", self.session + " "))}

    def put(self, wanted):
        for path, rows in wanted.items():
            data, now = self.mine(path)
            if now == rows:
                continue
            for place in now:
                (data["talks"] if len(place) > 1 else data).pop(place[-1])
            for place, value in rows.items():
                (data.setdefault("talks", {}) if len(place) > 1 else data)[place[-1]] = value
            load_local("_common").write_json_atomic(path, data)

    def back(self):
        after = {path: self.mine(path)[1] for path in self.files}
        self.put(self.before)
        return lambda: self.put(after)


def whole_name(name, project):
    """NAME, a file or a folder of a call, by its whole name when it lies in PROJECT: the base compares it with the project's own, and one named
    short (PROGRA~1) or by a link was taken for a file of somewhere else. Any other name as it is."""
    if not isinstance(name, str) or not os.path.isabs(name):
        return name
    real = pathlib.Path(os.path.realpath(name)) if os.path.isdir(name) else pathlib.Path(os.path.realpath(os.path.dirname(name)), os.path.basename(name))
    return str(real) if pathlib.Path(os.path.realpath(project)) in (real, *real.parents) else name


def as_it_was(rules, call):
    """The base asks before a call whether the script it writes is there already; here the call is over and it always is. CALL, kept up to date
    by the loop: {"tool", "output", "at"}. A write says what it did; a command's file is new when git had it in no commit before."""
    load = rules._load

    def born(path):
        word = re.search(r"(?m)^(Created|Updated) file\r?$", str(call["output"]))
        if call["tool"] in ("Edit", "MultiEdit") or call["tool"] == "Write" and word:
            return bool(word) and word[1] == "Created"
        first = rules.quietly(rules.git_out, path.parent, "log", "--diff-filter=A", "--format=%ct", "--", path.name, instead="").split()
        return not first or bool(call["at"]) and int(first[-1]) > call["at"].timestamp() - 600  # committed by the same command, or just before

    class Then(type(pathlib.Path())):
        def exists(self, **given):
            return super().exists(**given) and not born(self)

        @property
        def parents(self):  # whole_name() for what a command writes
            return pathlib.Path(os.path.realpath(self)).parents

    def loaded(name):
        module = load(name)
        if name == "have_it":
            look, real = module.new_things, module.pathlib

            def new_things(*args, **given):
                module.pathlib = types.SimpleNamespace(**{**vars(real), "Path": Then})
                try:
                    return look(*args, **given)
                finally:
                    module.pathlib = real
            module.new_things = new_things
        return module
    rules._load = loaded


def at_the_call(rules, call, copy):
    """H-355 and H-400 look at what was said just before the call, which is the end of the conversation while a hook runs. Here the end is the
    reply, so the text that stood before each call (CALL["before"]) is what they get, and nothing where nothing was said. H-455 looks for the files
    a call changed a moment ago: here since the call, and for a command within ten minutes, for somebody else may have changed them later."""
    language, dates, touched = rules.middle_language, rules.date_line, rules.touched

    def middle(payload, *rest):
        if not call["before"]:
            return []
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "said.jsonl"
            path.write_text(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": call["before"]}]}}), encoding="utf-8")
            return language({**payload, "transcript_path": str(path)}, *rest)

    def changed(given, command, cwd, _took):
        at = call["at"].timestamp()
        files, since = touched(given, command, cwd, (time.time() - at) * 1000)
        return [path for path in files if not command or path.stat().st_mtime < at + 600], since
    rules.middle_language, rules.touched = middle, changed
    rules.date_line = lambda text, payload, *rest: dates(call["before"], {**payload, "transcript_path": copy}, *rest) if call["before"] else []


def work_reminders(copy, home, session, compacted=0, opening=False):
    """6.0.0+ds.13 (KI-405, KI-426): ([line], done). What the base says before and after a tool call through a hook: DSH has none, so the calls
    of this conversation since the last look are put before the same base functions (rule_hints, poll_hint, inject_scan), with the time each
    was made. A reminder comes late, stops nothing, and is marked as given by done() once printed. ([], None) when nothing can be read.
    6.1.0+ds.15 (KI-559): every line the base gives, not only what it left to be marked. COMPACTED: when the conversation was last compacted (ms).
    OPENING (checkin): what he said before about his newest message (H-343, H-544), as long as nothing was written or handed out for it."""
    if not (copy and home):
        return [], None
    try:
        rules, poll, scan, hints = (load_local(name) for name in ("rule_hints", "poll_hint", "inject_scan", "hints"))
        state = load_local("_runtime").state_home(home)
        path = home / ".dw_state" / WORK_FILE
        try:
            book = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            book = {}
        book = book if isinstance(book, dict) else {}
        calls, spoken, start, asked_for, before = [], [], 0, "", ""
        with open(copy, encoding="utf-8") as lines:
            for line in lines:
                row = json.loads(line)
                parts = (row.get("message") or {}).get("content")
                if (row.get("origin") or {}).get("kind") == "human":
                    spoken.append(row["timestamp"])
                    start, before = len(calls), ""
                    said = parts if isinstance(parts, str) else "\n".join(part["text"] for part in parts or [] if part.get("type") == "text")
                    asked_for = said if said.strip() else asked_for
                for part in parts if isinstance(parts, list) else []:
                    if part.get("type") == "text" and row.get("type") == "assistant":
                        before = part["text"]
                    elif part.get("type") == "tool_use":
                        calls.append([row["uuid"], row["timestamp"], row.get("cwd"), part, "", before])
                        before = ""
                    elif part.get("type") == "tool_result" and calls:
                        found = next((call for call in reversed(calls[-50:]) if call[3].get("id") == part.get("tool_use_id")), None)
                        if found:
                            found[4] = part.get("content") or ""
        seen = next((n + 1 for n in range(len(calls) - 1, -1, -1) if calls[n][0] == book.get(session)), None)
        todo = calls[start if seen is None else seen:][-WORK_CALLS:]
        given, texts, looks = [], [], {}
        moment = lambda at: datetime.datetime.fromisoformat(at.replace("Z", "+00:00"))  # noqa: E731
        times = [moment(at).timestamp() for at in spoken if at]
        if seen and todo and calls[seen - 1][1] and compacted / 1000 > moment(calls[seen - 1][1]).timestamp():
            rules.said_anew(state, session)  # a hook does it when a compaction ends
        if opening and asked_for and not any(rules.WRITE_TOOLS.match(call[3]["name"]) or call[3]["name"] in rules.agent_tools() for call in calls[start:]):
            texts += rules.at_prompt({"prompt": asked_for, "session_id": session}, home, state)
        here, notes = {}, rules.waiting_notes
        as_it_was(rules, here)
        rules.waiting_notes = lambda *args: notes(*args) and []  # what waits in the project's box is printed from the box (box_texts)
        at_the_call(rules, here, copy)
        for number, (_, at, cwd, part, output, before) in enumerate(todo, 1):
            now = moment(at) if at else None
            name, asked = {"send_message": "SendMessage"}.get(part["name"], part["name"]), part.get("input") if isinstance(part.get("input"), dict) else {}
            asked = {key: whole_name(value, home.parent) if key in ("file_path", "path", "notebook_path") else value for key, value in asked.items()}
            call = {"session_id": session, "tool_name": name, "tool_input": asked, "tool_response": output, "cwd": whole_name(cwd, home.parent) or str(home.parent)}
            if number == len(todo) or rules.WRITE_TOOLS.match(name):  # these look at the conversation too; once is enough
                call["transcript_path"] = copy
            here.update(tool=name, output=output, at=now, before=before)
            rows = []
            lines = rules.for_event("PreToolUse", call, home, state_dir=state, now=now, pending=rows)
            if name in ("Bash", "PowerShell") and "dsh_dispatch.py" in str(asked.get("command")):
                lines += rules.for_event("PostToolUse", {**call, "tool_input": {"command": "dispatch_check.py --dup"}}, home, state_dir=state,
                                         now=now, pending=rows)  # dsh_dispatch.py runs that check itself
            lines += rules.for_event("PostToolUse", call, home, state_dir=state, now=now, pending=rows)
            pending = [hints.line_of(row["rule"], row["text"]) for row in rows if row.get("rule")]
            texts += [line for line in lines if line not in pending]
            for row in rows:
                if row.get("rule") and not any(row["rule"] == old["rule"] and row["key"] == old["key"] for old in given):
                    given.append(row)
                    texts.append(f"HINT {row['rule']} {row['text']}")
            tool, view = (("TaskOutput", {"task_id": asked.get("job_id")}) if name == "job_output" else (name, asked))
            if tool in poll.LOOKS and now:
                hit = poll.judge(looks, poll.look_of(tool, view, output), now.timestamp(),
                                 news=lambda since, files, now=now.timestamp(): any(since < spoke <= now for spoke in times))
                if hit:
                    texts.append("等完成通知：" + (f"10 分鐘內第 {hit[2]} 次看 {', '.join(hit[1])}" if hit[0] == "look" else "10 分鐘內第 2 次停在前面乾等")
                                 + "。背景工作完成時 DSH 會通知；先做別的事或結束這一輪，慢的檢查放背景（tools/wait_for.py）")
            told_ = scan.hook(json.dumps(call, ensure_ascii=False)) if output and name != "AskUserQuestion" else ""
            if told_:
                texts.append(json.loads(told_)["hookSpecificOutput"]["additionalContext"])

        def done(shown=True):
            """SHOWN False: some lines did not fit this time; the same calls are looked at again."""
            if shown:
                rules.delivered(given, state)
            mark = (calls[-1][0] if calls else None) if shown else book.get(session) or (calls[start - 1][0] if start else None)
            if mark:
                book.pop(session, None)
                book[session] = mark
                load_local("_common").write_json_atomic(dsh.base_runtime().ready_state_dir(home / ".dw_state") / WORK_FILE,
                                                        dict(list(book.items())[-50:]))
        return list(dict.fromkeys(texts)), done
    except Exception as error:  # noqa: BLE001 - said, never a reason to fail the check around it
        return [f"NOT_CHECKED 這段工作的提醒沒有查成（{type(error).__name__}: {str(error)[:120]}）"], None


def state_home(config, cwd):
    """The DIRECTOR folder whose .dw_state keeps this project's state (the one of CONFIG, else of the project CWD is in), or None."""
    try:
        notices = load_local("notices")
        folder = pathlib.Path(config).resolve().parent if config else None
        state = notices.home(folder or cwd)
        return state.parent if state else folder
    except Exception:  # noqa: BLE001 - then nothing is cut
        return None


def closeout_scope(args, target_id, warnings, skipped):
    """4.0.0+ds.9 review P1-1: [(session id, agent id, events)] of the session closeout checks and its subagents (any
    depth, SCOPE_DEPTH at most), and nothing else: not the other root sessions of the logs (other projects, older
    rounds). The --events files are all read and kept by the same rule; the logs are read by id, level by level."""
    gargs = argparse.Namespace(**vars(args))
    gargs.project_dir, gargs.since, gargs.until = [], None, None  # a subagent may run in a worktree, later
    catalog, rows = {}, {}
    if args.events:
        gargs.session = []
        for row in event_sources(gargs, warnings, skipped):
            rows.setdefault(row[0], row)
    keep, level = {target_id}, {target_id}
    for _ in range(SCOPE_DEPTH + 1):
        if not args.events:
            wanted = sorted(item for item in level if item not in rows)
            if wanted:
                gargs.session = wanted
                for row in event_sources(gargs, warnings, skipped, catalog_out=catalog):
                    rows.setdefault(row[0], row)
        found = set()
        for session_id in level:
            if session_id in rows:
                found |= child_ids(session_id, rows[session_id][2], list(rows.values()), catalog)
        level = found - keep
        if not level:
            break
        keep |= level
    return [rows[item] for item in sorted(keep) if item in rows]


def closeout_guard(args, po, target):
    """4.0.0+ds.9: (state, findings, note, lines) of guard on the session closeout checked: ERROR (a finding), OK, SKIP
    (--message-file with no session filter: no log to read) or INVALID (config or logs unreadable). The reply's root
    session is the Director when the reply goes to the PO (the same rule as --po), so its writes are DW6. Review P1-1:
    only that session and its subagents are guarded (closeout_scope), not every log that passes the filters;
    --message-file with filters keeps the filtered logs (no session of its own in them)."""
    if args.message_file and not (args.events or args.session or args.project_dir or args.since or args.until):
        return "SKIP", [], "no session log selected (--message-file alone)", []
    gargs = argparse.Namespace(**vars(args))
    gargs.root_director = bool(args.root_director or po)
    sources, warnings, skipped = None, [], []
    try:
        if not args.message_file:
            sources = closeout_scope(args, target["session_id"], warnings, skipped)
            if not any(row[0] == target["session_id"] for row in sources):
                return "INVALID", [], f"the log of {target['session_id']} was not found again", []
        result = guard(gargs, sources)
    except ValueError as error:
        return "INVALID", [], f"config: {error}", []
    except (dsh.DshError, dsh.NodeMissing) as error:
        return "INVALID", [], str(error), []
    except Exception as error:  # noqa: BLE001 - 6.0.0+ds.13: a broken check is no pass, and the other steps still report
        return "INVALID", [], f"guard broke ({type(error).__name__}: {error})"[:300], []
    counts = result["counts"]
    scope = f" scope={target['session_id']}+{len(sources) - 1}" if sources is not None else ""
    note = f"sessions={result['sessions']}{scope} calls={result['calls']} danger={counts['DANGER']} " \
           f"director_write={counts['DIRECTOR_WRITE']}" + \
           (f" run_code_unseen={sum(row['count'] for row in result['unseen'])}" if result["unseen"] else "")
    state = "ERROR" if result["findings"] else ("INVALID" if result["failed"] or not result["sessions"] else "OK")
    return state, result["findings"], note, guard_lines_of(result)


def closeout(args, checkin=False):
    """The closeout result dict (raises DshError / NodeMissing when the logs cannot be read). checkin (6.0.0+ds.13): the same look
    while the work goes on: the reply may be missing, and stop_gate.py is told it has blocked already, so it reminds and the
    one block of the real closing is still there."""
    warnings, skipped = [], []
    target = closeout_target(args, warnings, skipped, checkin)
    po = (not target["worker"]) if args.po is None else args.po
    call = {"session_id": target["session_id"], "cwd": target["cwd"], "hook_event_name": "Stop",
            "stop_hook_active": checkin, "last_assistant_message": target["text"]}
    copy = chat_copy(target, warnings)
    call.update({"transcript_path": with_what_was_cut(copy, target)} if copy else {})
    call.update({"agent_id": str(target["agent_id"] or target["session_id"])} if target["worker"] else {})
    home, compacted = state_home(args.config, target["cwd"]), last_compaction(target.get("events") or [])
    said = Said(args.config, home, target["session_id"])
    work, work_done = ([], None) if target["worker"] else work_reminders(copy, home, target["session_id"], compacted, checkin)
    work = [line for line in work if digest_of(line) not in already_told(home, target["session_id"], compacted)]
    argv = ["--hook", "stop", "--hook-format", "json"]
    argv += ["--config", args.config] if args.config else []
    argv += ["--now", args.now] if args.now else []
    code, lines, err = run_base("stop_gate.py", argv, json.dumps(call, ensure_ascii=False),
                                role_env(args.config) if po and not target["worker"] else None)
    said_all = said.back()
    lines = opened(lines)
    stop_state, stop_why = stop_verdict(code, lines, err)
    notes = [line for line in lines if line.strip() and not verdict_line(line)]
    notes = [line for line in notes if not (stop_state in ("BLOCK", "REPEAT") and line.lstrip().startswith("{"))]
    lines_of_stop = lines
    argv = ["-"] + (["--config", args.config] if args.config else [])
    code, lines, err = run_base("lang_check.py", argv, target["text"])
    found = [LANG_STATE.match(line) for line in lines]
    lang_line = next((line for line, hit in zip(lines, found) if hit), "")
    lang_state = next((hit.group(1) for hit in found if hit), None)
    if code == 2 or lang_state is None:
        lang_state, lang_line = "INVALID", f"lang_check.py exit {code}: {(err or ' '.join(lines))[-300:]}"
    lang_notes = [line.strip() for line in lines if line.strip() and line != lang_line]
    if checkin and not target["text"].strip():
        lang_state, lang_line, lang_notes = "SKIP", "no reply yet", []
    guard_state, guard_rows, guard_note, guard_lines = closeout_guard(args, po, target)
    failed = stop_state in ("BLOCK", "REPEAT") or guard_state == "ERROR"
    verdict = "FAIL" if failed else ("INVALID" if "INVALID" in (stop_state, lang_state, guard_state) else "PASS")
    nexts = []
    if stop_state in ("BLOCK", "REPEAT"):
        nexts += [CLOSEOUT_NEXT[rule] for rule in ("N16", "N17", "N13") if f"{rule}:" in stop_why]
        nexts += [CLOSEOUT_NEXT["repeat"]] if stop_state == "REPEAT" else []
    if "N2:" in stop_why and stop_state in ("REMIND", "BLOCK", "REPEAT"):
        nexts.append(CLOSEOUT_NEXT["N2"])
    if lang_state == "WARN":
        nexts.append(CLOSEOUT_NEXT["lang"])
    if guard_state in ("ERROR", "SKIP"):
        nexts.append(CLOSEOUT_NEXT["guard" if guard_state == "ERROR" else "guard_skip"])
    if any("CONSENT_NOT_ON_RECORD" in line for line in guard_lines):
        nexts.append(CLOSEOUT_NEXT["consent"])
    reminders, given = ([], lambda sources: None) if target["worker"] else \
        box_texts(args.config, target["session_id"], stop_why + "\n" + "\n".join(lines_of_stop), call if po else None)
    if any("N17:" in text for _, text in reminders) and CLOSEOUT_NEXT["N17"] not in nexts:  # 6.1.0 (KI-555): no usage record: the base says N17 later
        nexts.append(CLOSEOUT_NEXT["N17"])
    if not copy:
        guard_lines = ["NOT_CHECKED closeout: 這次沒有對話紀錄可讀，沒有查使用者後來說的話、也沒有拿實際輸出核對；"
                       "加 --session <這個對話的編號>"] + guard_lines
    return {"tool": TOOL, "command": "closeout", "version": CLOSEOUT_VERSION, "verdict": verdict,
            "session_id": target["session_id"], "agent_id": target["agent_id"], "po": po,
            "reply_chars": len(target["text"]), "at": dsh.iso_from_ms(target["ms"]) if target["ms"] not in (None, -1)
            else None, "picked": target["picked"],
            "stop_gate": {"state": stop_state, "why": stop_why, "notes": notes},
            "lang": {"state": lang_state, "line": lang_line, "notes": lang_notes},
            "guard": {"state": guard_state, "note": guard_note, "findings": guard_rows, "lines": guard_lines},
            "reminders": [text for _, text in reminders] + work, "_rows": reminders, "_given": given, "_target": target,
            "_work": (work, work_done), "_said": said_all,
            "next": nexts, "warnings": warnings, "skipped": skipped}


def finding_line(row):
    detail = f"target={row['target']}" if row["kind"] == "DIRECTOR_WRITE" else row["what"]
    return f"✗ ERROR {row['kind']} [{row['rule']}] {detail} session={row['session_id']} call={row['call']}"


def closeout_lines(result, where):
    """The lines of closeout above its reminders; WHERE None: nothing left out, else how the rest is found."""
    out = [f"CLOSEOUT session={result['session_id']} agent={result['agent_id'] or '-'} "
           f"po={'yes' if result['po'] else 'no'} reply_chars={result['reply_chars']} at={result['at'] or '-'}"]
    out += [f"  ~ NOTE {result['picked']}"] if result["picked"] else []
    for step, line, groups in (("stop_gate", result["stop_gate"]["why"], [(result["stop_gate"]["notes"], 12)]),
                               ("lang", result["lang"]["line"], [(result["lang"]["notes"], 5)]),
                               ("guard", result["guard"]["note"], [([finding_line(row) for row in result["guard"]["findings"]], 5),
                                                                   (result["guard"]["lines"], 12)])):
        out.append(f"STEP {step}: {result[step]['state']} {line}".rstrip())
        out += [f"  {row}" for rows, most in groups for row in some(rows, most, where)]
    return out + [f"  ~ {warning}" for warning in some(result["warnings"], 8, where)]


def cmd_closeout(args):
    try:
        result = closeout(args)
    except (dsh.DshError, dsh.NodeMissing) as error:
        print(f"NOT_RUN {error}")
        print("CLOSEOUT: INVALID nothing checked")
        return 2
    given, rows, target, (_, work_done), said_all = (result.pop(name) for name in ("_given", "_rows", "_target", "_work", "_said"))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        whole = closeout_lines(result, None)
        lines = whole
        if len(closeout_lines(result, "")) < len(whole):
            path = dsh.keep_whole(state_home(args.config, target["cwd"]), f"closeout-{result['session_id'][-12:]}", whole)
            lines = closeout_lines(result, f"全文：{path}") if path else whole
        for line in lines:
            print(line)
        for text in result["reminders"]:
            print(f"REMINDER {text}")
        for line in result["next"]:
            print(f"NEXT: {line}")
        print(f"CLOSEOUT: {result['verdict']} (after the fact: DSH has no hook, nothing was stopped while it ran)")
    sys.stdout.flush()
    try:
        given([source for source, _ in rows])  # printed first, marked as given after it
        said_all()
        if work_done:
            work_done()
    except Exception as error:  # noqa: BLE001 - shown again next time, no reason to fail the closeout
        print(f"~ WARN BOX_NOT_UPDATED the reminders above will be shown again ({type(error).__name__})", file=sys.stderr)
    return {"PASS": 0, "FAIL": 1}.get(result["verdict"], 2)


# ---------------------------------------------------------------- checkin (6.0.0+ds.13, KI-405)

CHECKIN_SHOWN = 3  # reminders at one time; the rest is counted, kept in a file and comes the next time
CHECKIN_WIDTH = 400
CHECKIN_FILE = "dsh_checkin.json"  # what each conversation was told already
CLOSEOUT_SAID = re.compile(r"^(?:STEP stop_gate|CLOSEOUT): [A-Z]", re.M)  # what the tool prints itself


def ran_closeout(event):
    """Did this call run closeout: its output says so, or the base parser finds the command (its output can be in a job). Text that only
    names it, in a search or a file, does not count (6.0.0+ds.13, KI-404)."""
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    given = data.get("arguments") if isinstance(data.get("arguments"), dict) else {}
    text = str(given.get("command") or "")
    if CLOSEOUT_SAID.search(text_of(data.get("content"))) and "closeout" in text:
        return True
    try:
        shell = "bash" if str(data.get("name")).lower() in ("bash", "sh") else "powershell"
        return any("closeout" in words and any(re.split(r"[\\/]", word)[-1] == "dsh_audit.py" for word in words)
                   for words in ([str(name), *map(str, args)] for name, args in load_local("hook_guard").simple_commands(text, shell)))
    except Exception:
        return "dsh_audit.py" in text and "closeout" in text


def round_without_closeout(events):
    """The time of the last finished round of this conversation when it used tools and never ran closeout, else None. A round:
    from one message the user typed in the DSH window to the next. Facts of the log only."""
    typed = []
    for number, event in enumerate(events):
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        source = data.get("source") if isinstance(data.get("source"), dict) else {}
        if event.get("type") == "user/message" and source.get("kind") == "user" and source.get("rpcId"):
            typed.append(number)
    if len(typed) < 2:
        return None
    calls = [event for event in events[typed[-2]:typed[-1]] if event.get("type") in ("tool/ptc-dispatch", "tool/call")]
    ran = any("closeout" in text_of((event.get("data") or {}).get("arguments")) and ran_closeout(event) for event in calls)
    return dsh.iso_from_ms(events[typed[-2]].get("time")) if calls and not ran else None


def last_compaction(events):
    """The time (ms) of the last compaction that worked, or 0: what was said before it is gone from the conversation."""
    return max((dsh.event_time_ms(event) or 0 for event in events
                if event.get("type") == "compaction/end" and not (event.get("data") or {}).get("error")), default=0)


def checkin_items(result, rows):
    """[(rank, text, box source or None)], the most urgent first: broken rules and checks that did not run, then what stands in
    the way of the next closing, then the project's box, then notes. Open work left (N16) is no reminder here: it goes on."""
    items = [(0, finding_line(row), None) for row in result["guard"]["findings"]]
    items += [(0, f"NOT_CHECKED {step}: {why}", None) for step, why in (
        ("stop_gate", result["stop_gate"]["why"]), ("lang", result["lang"]["line"]), ("guard", result["guard"]["note"]))
        if result[step]["state"] == "INVALID"]
    items += [(1, line, None) for line in result["guard"]["lines"] if line.startswith("~ WARN")]
    at = round_without_closeout(result["_target"].get("events") or [])
    if at:
        items.append((1, f"上一輪沒有跑收工檢查（{at} 開始的那一輪）：那一輪的提醒現在才看得到；這一輪收工前一定要跑 "
                         f"adapters/deepseek/dsh_audit.py closeout --session {result['session_id']}", None))
    state, (first, *more) = result["stop_gate"]["state"], result["stop_gate"]["why"].split("\n")
    if state in ("BLOCK", "REPEAT", "REMIND"):
        parts = first.replace("(already blocked once)", "").strip().split(" | ")
        parts = parts if state != "REMIND" else parts[1:]  # a REMIND begins with why stopping is fine
        items += [(1, part.strip(), None) for part in parts if part.strip() and not part.strip().startswith("N16:")]
    if result["lang"]["state"] == "ERROR":
        items.append((1, " ".join([result["lang"]["line"], *result["lang"]["notes"]]), None))
    items += [(2, text, source) for source, text in rows]
    items += [(2, line, None) for line in result["_work"][0]]
    items += [(3, line, None) for line in [*more, *result["stop_gate"]["notes"], *result["warnings"]]
              if line.strip() and not line.strip().startswith("HINT H-180P")]  # checkin runs right before a dispatch: "no dispatch yet" is no news
    return sorted(items, key=lambda item: item[0])


def told(home):
    try:
        data = json.loads((home / ".dw_state" / CHECKIN_FILE).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def already_told(home, session, since):
    """{the mark of a line: when} of what checkin printed to SESSION after SINCE, its last compaction (ms)."""
    rows = (told(home) if home else {}).get(session)
    return {key: at for key, at in (rows if isinstance(rows, dict) else {}).items() if isinstance(at, (int, float)) and at >= since}


def digest_of(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


def cmd_checkin(args):
    """The reminders that wait for the Director, at the start of a round and before every dispatch (dsh_dispatch.py runs it): the
    checks of closeout on the last reply, without its verdict. Exit 0 nothing new, 1 reminders, 2 not checked."""
    cwd = args.cwd or os.getcwd()
    try:
        home = state_home(args.config, cwd)
        if not args.config and home and (home / "director_work.json").is_file():
            args.config = str(home / "director_work.json")
        session, why = os.environ.get("DW_SESSION_ID", "").strip(), ""
        if args.session:
            session = args.session[0]
        elif not session:
            session, why = load_local("dsh_consent").this_session(cwd)
        if not session:
            raise dsh.DshError(why)
        args.session = [session]
        result = closeout(args, checkin=True)
    except Exception as error:  # noqa: BLE001 - said, with the reason; the caller goes on
        what = str(error) if isinstance(error, dsh.DshError) else f"{type(error).__name__}: {error}"
        print(f"CHECKIN: NOT_CHECKED 沒有查，不代表沒有提醒：{' '.join(what.split())[:300]}")
        return 2
    given, rows = result.pop("_given"), result.pop("_rows")
    session, book = result["session_id"], told(home)
    said = already_told(home, session, last_compaction(result["_target"].get("events") or []))
    found = checkin_items(result, rows)
    handed = load_local("resume_inject").taken_over(home, session) if home and (home / "INDEX.md").is_file() else []
    if handed:  # B14 (KI-394): a new conversation hears what the handover leaves open
        found = sorted([*found, (1, "\n".join(handed), None)], key=lambda item: item[0])
    if pathlib.Path(__file__).resolve().parents[2].name == "DIRECTOR" and load_local("dsh_push_check").state(home or cwd)[0] == "MISSING":  # a new clone has none
        found.append((2, "這個專案的 git 還沒裝推送前檢查，AI 發起的推送不會先被擋下來對使用者的話：跑一次 "
                         "adapters/deepseek/dsh_push_check.py install", None))
        found.sort(key=lambda item: item[0])
    items = [item for item in found if item[2] is not None or digest_of(item[1]) not in said]
    shown = items[:CHECKIN_SHOWN]
    lined = {text for _, text, source in shown if source and source.startswith("heard:yes:")  # KI-496: it holds a line to run as it stands
             or text.startswith("現成的：")}  # KI-559: the list has a limit of its own and is of no use in pieces (rule_hints.three_lines)
    texts = {text: " ".join(text.split()) for _, text, _ in shown if text not in lined}
    path = None
    if len(items) > len(shown) or any(len(text) > CHECKIN_WIDTH for text in texts.values()):
        path = dsh.keep_whole(home, f"checkin-{session[-12:]}", [text for _, text, _ in items])
        if path is None:
            shown = items
    unchecked = [step for step in ("stop_gate", "lang", "guard") if result[step]["state"] == "INVALID"]
    state = "NOT_CHECKED " + "、".join(unchecked) + " 沒有查成；" if unchecked else "REMIND " if items else "OK "
    print(f"CHECKIN: {state}" + (f"{len(items)} 則提醒，先列 {len(shown)} 則，急的在前" if items else "沒有新的提醒") + f"（對話 {session}）")
    for _, text, _ in shown:
        if text in lined:
            print("REMINDER " + text)
            continue
        line = " ".join(text.split())
        print("REMINDER " + (line if path is None or len(line) <= CHECKIN_WIDTH else line[:CHECKIN_WIDTH] + "…"))
    if path:
        print((f"還有 {len(items) - len(shown)} 則，下一次會列；" if len(items) > len(shown) else "") + f"全文：{path}")
    sys.stdout.flush()
    try:  # printed first, kept as told after it
        given([source for _, _, source in shown if source])
        rest = any(item[2] is None for item in items[len(shown):])  # of what was looked up now; what was printed is kept in SAID
        if not rest:
            result["_said"]()
        if result["_work"][1]:
            result["_work"][1](not rest)
        now = int(time.time() * 1000)
        said.update({digest_of(text): now for rank, text, source in shown if source is None and not text.startswith("NOT_CHECKED")})
        if home:
            book.pop(session, None)
            book = dict([*book.items(), (session, dict(list(said.items())[-200:]))][-20:])
            load_local("_common").write_json_atomic(dsh.base_runtime().ready_state_dir(home / ".dw_state") / CHECKIN_FILE, book)
    except Exception as error:  # noqa: BLE001 - shown again next time
        print(f"~ WARN BOX_NOT_UPDATED the reminders above will be shown again ({type(error).__name__})", file=sys.stderr)
    return 2 if unchecked else 1 if items else 0


# ---------------------------------------------------------------- guard (4.0.0+ds.9: N7 danger, DW6 director writes)

GUARD_VERSION = 1
GUARD_TOOLS = {"pwsh": "PowerShell", "powershell": "PowerShell", "bash": "Bash", "sh": "Bash", "zsh": "Bash",
               "write": "Write", "edit": "Edit"}  # DSH's shell and file-write tools as the base hook names them
# 5.0.0 KI-125 (review 400, not checked before): a run_code program can write with node fs or run a command with
# child_process itself; that is no tools.* call, so DSH logs no ptc-dispatch for it. Its literal targets and commands
# are checked like a write / shell call; a computed one cannot be read from the log and is counted as unseen.
CHILD_CALL = re.compile(r"(?<![\w$])(?:execSync|execFileSync|execFile|exec|spawnSync|spawn)\s*\(\s*"
                        r"(`[^`]*`|'[^']*'|\"[^\"]*\"|[A-Za-z_$][\w$]*)(?:\s*,\s*\[([^\]]*)\])?")
JS_STRING = re.compile(r"`([^`]*)`|'([^']*)'|\"([^\"]*)\"")


def run_code_calls(code, cwd):
    """([(tool name, tool_input)], unseen) of what a run_code program does by itself (KI-125): one Write per node fs
    write whose path is in the code, one Bash per child_process call whose command is in the code (an argument array
    of plain strings is joined to it). unseen: those whose path or command is computed (not in the log)."""
    vrun = load_local("verify_dsh_run")
    text = vrun.strip_tool_calls(code)
    targets, unseen = vrun.write_targets(text, cwd, js=True)
    built = [target for target in targets if re.search(r"[\"'`+]", target)]  # dir+"/"+f: built at run time (seen
    unseen += len(built)  # in the real logs), not a path; counted as unseen, not checked under a wrong name
    out = [("Write", {"file_path": target}) for target in targets if target not in built]
    if "child_process" in text:
        names = vrun._variables(text)
        for match in CHILD_CALL.finditer(text):
            first = match.group(1)
            if first[:1] not in "`'\"":
                first = names.get(first)
                if first is None:
                    unseen += 1
                    continue
            else:
                first = vrun._fill(first[1:-1], names)
            rest = ["".join(found) for found in JS_STRING.findall(match.group(2) or "")]
            out.append(("Bash", {"command": " ".join([first] + rest)}))
    return out, unseen


CONSENT_WINDOW_S = 1800  # what ran counts as asked for when dsh_guard or git's push check found his yes at most this long before


def let_through(hook, cwds):
    """6.0.0+ds.13 (KI-372): [(grant, [when a check found that it covers a command])] of the projects of CWDS. A look (dsh_guard.py) leaves
    its time in the grant ("held", then "first"), the push check of git a line in the log of the book."""
    consent, out = hook.load_consent(), []
    for book in consent.books(consent.places(*cwds)):
        for grant in book["grants"]:
            at = [row.get("at") for row in book["log"] if row.get("grant") == grant["id"]] + [grant.get("first"), (grant.get("held") or {}).get("at")]
            out.append((grant, [when for when in (dsh.parse_iso_local(x) for x in at if isinstance(x, str)) if when]))
    return out


def on_record(hook, action, text, records, at):
    """Did a yes that is on record cover ACTION (release_pieces, run_action) when it ran? The facts are compared as consent.py does; what a
    delete took is gone by now, so that git does not know it any more says nothing here."""
    hook.action_facts(action)
    action.setdefault("unique", False)
    mine, fits = hook.consent_action(action, text), hook.load_consent().fits
    return any(fits(grant, mine) and (grant.get("always") and (dsh.parse_iso_local(grant.get("at") or "") or at) <= at
                                      or any(-5 <= (at - when).total_seconds() <= CONSENT_WINDOW_S for when in times)) for grant, times in records)


def rules_of(hook):
    return hook.load_rules(str(pathlib.Path(hook.__file__).with_name("guard_rules.json")))


def unasked_deletes(hook, text, shell, cwd, made):
    """Whether this piece of a line deletes something that needs the user's word: not a scratch, temp or cache folder (the base rule
    delete_check), and not only files this conversation wrote first (MADE)."""
    data = rules_of(hook)
    rule = next(r for r in data["rules"] if r.get("category") == "delete" and any(m["kind"] == "shell" for m in hook.as_list(r["match"])))
    commands, home = list(hook.simple_commands(hook.FD_DUP.sub(" ", text), shell)), hook.rule_path(str(pathlib.Path.home()), None)
    if not any(m["kind"] == "shell" and hook.shell_match(m, name, rest, cwd, home) for name, rest in commands for m in hook.as_list(rule["match"])):
        return False
    if not hook.delete_check(data, [("ask", rule["id"], "")], commands, cwd, home):
        return False
    named = [full for _, full in hook.delete_targets(data, commands, cwd, home)]
    return not named or any(full is None or full not in made for full in named)


def agreed(hook, call, ts, records, missing, made=()):
    """The call with every push / delete the user agreed to taken out, as the live check does; the others go to missing.
    records: {folder: let_through}, filled here. A DSH shell call may name its own workdir. A file delete stays on the
    line (the danger rules look at it too); without a record it goes to missing."""
    command = call["tool_input"].get("command")
    if not isinstance(command, str) or call["tool_name"] not in ("Bash", "PowerShell"):
        return call
    shell, out = "powershell" if call["tool_name"] == "PowerShell" else "bash", ""
    given = call["tool_input"].get("workdir")
    cwd = given if isinstance(given, str) and os.path.isabs(given) else call.get("cwd")
    pieces, at = hook.release_pieces(command, shell, cwd), dsh.parse_iso_local(ts) if ts else None
    gone = [unasked_deletes(hook, piece[1], shell, piece[5] or cwd, made) for piece in pieces]
    if not any(gone) and not any(piece[2] for piece in pieces):
        return call
    if cwd not in records:
        records[cwd] = let_through(hook, [cwd, call.get("cwd")])
    for (sep, text, action, _, length, folder), deletes in zip(pieces, gone):
        out += sep
        said = " ".join(text[:length].split())
        asked = action or deletes and hook.run_action(text[:length], shell, folder or cwd, rules_of(hook))[0]
        near = bool(asked and at) and on_record(hook, asked, text[:length], records[cwd], at)  # GitSilent (KI-383): the caller says it is unchecked
        if action:
            if near:
                out += " git version " + text[length:]
                continue
            missing.append(said)
        elif deletes and not near:
            missing.append(said[:160])
        out += text
    return dict(call, tool_input=dict(call["tool_input"], command=out))


PAUSE_LOG = re.compile(r"^PAUSE (on|off) by=.*? at=(\S+)")


def pause_spans(cwd):
    """[(on, off or None)] of the pauses pause_ctl.py wrote into the DIRECTOR_LOG.md of the project CWD is in."""
    out, begun = [], None
    guard_tool = load_local("dsh_guard")
    for folder in guard_tool.directors_of(cwd) if cwd and os.path.isdir(cwd) else []:
        try:
            rows = (folder / "DIRECTOR_LOG.md").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for found in filter(None, map(PAUSE_LOG.match, rows)):
            when = dsh.parse_iso_local(found.group(2))
            if when and found.group(1) == "on":
                begun = begun or when
            elif when and begun:
                out, begun = out + [(begun, when)], None
        out, begun = out + ([(begun, None)] if begun else []), None
    return out


def ran_in_pause(spans, call, ts, profile):
    """What a call wrote or ran while the project was paused and the pause does not allow, or None."""
    when = dsh.parse_iso_local(ts) if ts and spans else None
    if when is None:
        return None
    if any(on <= when and (off is None or when < off) for on, off in spans):
        given = call["tool_input"]
        if call["tool_name"] in ("Write", "Edit") and not given.get("file_path"):
            call = dict(call, tool_input=dict(given, file_path=given.get("path")))
        guard_tool = load_local("dsh_guard")
        data = json.loads(guard_tool.tool_file("guard_rules.json").read_text(encoding="utf-8-sig"))
        if not guard_tool.pause_allowed(call, data, profile):
            return str(given.get("command") or given.get("file_path") or given.get("path") or call["tool_name"])
    return None


def guard_calls(events, session_id, cwd, unseen=None, other=None):
    """[(call number, tool_use_id, time, hook input)] of the shell and file-write calls of one session: the nested
    run_code calls (ptc-dispatch) and the top-level calls, as base hook_guard.py --hook pre-tool reads them, plus
    what a run_code program does by itself (run_code_calls). unseen: a list that gets (call number, count) for each
    run_code with writes or commands that cannot be read from the log. other: a dict that counts the calls of the tools
    no rule reads (6.0.0+ds.13, KI-348)."""
    calls, number = [], 0
    for event in events:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        kind = event.get("type")
        if kind not in ("tool/ptc-dispatch", "tool/call"):
            continue
        number += 1
        name = data.get("name") if isinstance(data.get("name"), str) else ""
        call_id = data.get("subCallId") if kind == "tool/ptc-dispatch" else data.get("callId")
        if name.lower() == "run_code":
            arguments = encodable(parse_arguments(data.get("arguments")))
            code = arguments.get("code") if isinstance(arguments, dict) else None
            if isinstance(code, str):
                own, hidden = run_code_calls(code, cwd)
                for tool, tool_input in own:
                    calls.append((number, call_id, dsh.iso_from_ms(event.get("time")),
                                  {"session_id": session_id, "cwd": cwd, "tool_name": tool, "tool_input": tool_input}))
                if hidden and unseen is not None:
                    unseen.append((number, call_id, hidden))
            continue
        tool = GUARD_TOOLS.get(name.lower())
        if not tool:
            if other is not None:
                other[name or "?"] = other.get(name or "?", 0) + 1
            continue
        arguments = encodable(parse_arguments(data.get("arguments")))
        call = {"session_id": session_id, "cwd": cwd, "tool_name": tool,
                "tool_input": arguments if isinstance(arguments, dict) else {"command": text_of(arguments)}}
        calls.append((number, call_id, dsh.iso_from_ms(event.get("time")), call))
    return calls


def guard(args, sources=None):
    """The guard result dict: base runtime.danger rules (N7) on every shell / write call, and every write of a session
    marked director (DW6, runtime.roles), checked after the fact with the base hook_guard functions and the same
    config. sources: [(session id, agent id, events)] already chosen (closeout_scope), else the filters pick them.
    Raises ValueError for an unreadable config, DshError / NodeMissing for unreadable logs."""
    hook = load_local("hook_guard")
    rt = hook.load_runtime()
    settings, _ = rt.load_runtime(args.config)
    rules, problems = hook.danger_rules(settings.get("danger") or {})
    roles = dict(settings.get("roles") or {})
    named = set(roles.get("director_sessions") or []) | set(args.director or [])
    write_tools = list(roles.get("write_tools") or []) + ["Write", "Edit"]
    home = hook.rule_path(str(pathlib.Path.home()), None)
    warnings, skipped, findings, total, sessions, unseen = [], [], [], 0, 0, []
    other, failed, unrecorded, paused, pauses = {}, [], [], [], {}
    for header_id, agent_id, events in (sources if sources is not None else event_sources(args, warnings, skipped)):
        _, cwd, _, worker, _ = header_info(events, header_id)
        director = header_id in named or agent_id in named or (args.root_director and not worker)
        sessions += 1
        hidden = []
        calls = guard_calls(events, header_id, cwd, hidden, other)
        records, spans, spans_error, made, seen = {}, [], None, set(), set()
        try:
            pauses[cwd] = spans = pauses[cwd] if cwd in pauses else pause_spans(cwd)
        except Exception as error:  # noqa: BLE001 - said below, the other rules still look
            spans_error = f"pause log: {type(error).__name__}: {error}"[:200]
        if spans_error and calls:
            failed.append({"session_id": header_id, "agent_id": agent_id, "call": "-", "tool_use_id": None, "tool": "-", "at": None,
                           "error": spans_error})
        unseen += [{"session_id": header_id, "agent_id": agent_id, "call": number, "tool_use_id": call_id,
                    "count": count} for number, call_id, count in hidden]
        for number, call_id, ts, call in calls:
            total += 1
            where = {"session_id": header_id, "agent_id": agent_id, "call": number, "tool_use_id": call_id,
                     "tool": call["tool_name"], "at": ts}
            try:
                line = call["tool_input"].get("command")
                if worker and isinstance(line, str) and hook.consent_writer({"agent_id": agent_id or header_id}, line, None, "worker"):
                    findings.append({**where, "kind": "CONSENT_BY_WORKER", "rule": "KI-372",
                                     "what": "a subagent recorded the user's words; only the Director does"})
                what = ran_in_pause(spans, call, ts, "director" if director else "worker")
                paused += [{**where, "what": " ".join(what.split())[:120]}] if what else []
                missing, given = [], call["tool_input"].get("file_path") or call["tool_input"].get("path")
                if isinstance(given, str):
                    place = hook.rule_path(given, cwd)
                    made |= {place} if call["tool_name"] == "Write" and place not in seen else set()
                    seen.add(place)
                call = agreed(hook, call, ts, records, missing, made)
                unrecorded += [{**where, "what": what} for what in missing]
                lines, written, call_cwd, gits = hook.call_facts(call, write_tools)
                if director:
                    what = hook.director_write(roles, written, gits, call_cwd, home)
                    if what:
                        findings.append({**where, "kind": "DIRECTOR_WRITE", "rule": "DW6",
                                         "target": pathlib.PurePath(str(what)).name or str(what)})
                hit = hook.danger_hit(rules, lines, written, call_cwd, home, call)
                if hit:
                    findings.append({**where, "kind": "DANGER", "rule": hit["id"], "what": hit["what"]})
            except Exception as error:  # noqa: BLE001 - this call is said to be unchecked, the others go on
                failed.append({**where, "error": f"{type(error).__name__}: {error}"[:200]})
    counts = {kind: sum(1 for row in findings if row["kind"] == kind)
              for kind in ("DANGER", "DIRECTOR_WRITE", "CONSENT_BY_WORKER")}
    return {"tool": TOOL, "command": "guard", "version": GUARD_VERSION, "sessions": sessions, "calls": total,
            "counts": counts, "findings": findings, "rule_problems": problems, "unseen": unseen,
            "not_read": dict(sorted(other.items(), key=lambda x: (-x[1], x[0]))), "failed": failed, "unrecorded": unrecorded, "paused": paused,
            "directors": sorted(named) + (["<every root session>"] if args.root_director else []),
            "warnings": warnings, "skipped": skipped}


def unseen_lines(unseen):
    """KI-125: a NOTE per run_code whose own writes / commands cannot be read from the log (not an ERROR: nothing in
    the log says what they did; AR-041: only the session's sandbox stops them)."""
    out = [f"~ NOTE RUN_CODE_UNSEEN {row['count']} write(s) or command(s) with a computed path or command, not checked "
           f"session={row['session_id']} call={row['call']} id={row['tool_use_id']}" for row in unseen]
    if unseen:
        out.append("  ~ a run_code program that writes with node fs or runs child_process itself is checked only where "
                   "the path or command is written out in its code; only the session's sandbox (read-only / "
                   "workspace-write) stops the rest")
    return out


def guard_lines_of(result):
    """6.0.0+ds.13 (KI-348): what guard looked at and what it did not, and the calls that need a word."""
    out = [f"~ WARN CONSENT_NOT_ON_RECORD `{row['what']}` ran and no record says the user agreed; session={row['session_id']} "
           f"call={row['call']} at={row['at']}" for row in result["unrecorded"]]
    out += [f"~ WARN RAN_WHILE_PAUSED `{row['what']}` ran while the project was paused (tell the user what it changed); "
            f"session={row['session_id']} call={row['call']} at={row['at']}" for row in result["paused"]]
    out += [f"~ WARN GUARD_CALL_FAILED the check broke on this call, so it was not checked: {row['error']} "
            f"session={row['session_id']} call={row['call']}" for row in result["failed"]]
    outside, hidden = [], sum(row["count"] for row in result["unseen"])
    if result["not_read"]:
        names = list(result["not_read"].items())
        outside.append("規則不看的工具 " + "、".join(f"{name} {count} 次" for name, count in names[:6])
                       + (f" 等 {len(names)} 種" if len(names) > 6 else ""))
    outside += [f"run_code 裡路徑或指令是算出來的 {hidden} 處"] if hidden else []
    outside += [f"檢查出錯的 {len(result['failed'])} 個呼叫"] if result["failed"] else []
    outside += ["總監的寫入（沒有標出哪個對話是總監）"] if not result["directors"] else []
    scope = load_local("check_scope").lines("guard", [(result["calls"], f"個指令和寫檔（{result['sessions']} 個對話）")], outside,
                                            empty_ok=bool(result["sessions"]))
    return scope + out  # what was looked at first: a long list below is cut at its end


def cmd_guard(args):
    try:
        result = guard(args)
    except ValueError as error:
        print(f"NOT_RUN config: {error}")
        return 2
    except (dsh.DshError, dsh.NodeMissing) as error:
        print(f"NOT_RUN {error}")
        return 2
    code = 1 if result["findings"] else (2 if result["failed"] or not result["sessions"] else 0)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return code
    for row in result["findings"]:
        detail = f"target={row['target']}" if row["kind"] == "DIRECTOR_WRITE" else row["what"]
        print(f"✗ ERROR {row['kind']} [{row['rule']}] {detail} session={row['session_id']} agent={row['agent_id']} "
              f"call={row['call']} tool={row['tool']} id={row['tool_use_id']} at={row['at']}")
    for problem in result["rule_problems"]:
        print(f"~ WARN DANGER_RULES_INVALID {problem}; this rule is not checked")
    *each, last = unseen_lines(result["unseen"]) or [""]
    for line in some(each, 8, SEE_JSON) + ([last] if last else []):
        print(line)
    if not result["directors"]:
        print("~ NOTE no session is marked director (runtime.roles.director_sessions, --director, --root-director): "
              "DW6 writes are not checked")
    for warning in some(result["warnings"], 8, SEE_JSON):
        print(f"  ~ {warning}")
    for line in some(guard_lines_of(result), 12, SEE_JSON):
        print(line)
    if not result["sessions"]:
        print("NOT_RUN no session matches the filters, so nothing was checked (this is not a pass)")
    print(f"DSH_GUARD sessions={result['sessions']} calls={result['calls']} danger={result['counts']['DANGER']} "
          f"director_write={result['counts']['DIRECTOR_WRITE']} (after the fact: DSH has no hook, nothing was blocked)")
    return code


def cmd_verify(args):
    """Delegate to audit_log.py verify (same format, same checks, same exit codes)."""
    argv = ["audit_log.py", "verify"]
    if args.log:
        argv += ["--log", args.log]
    if args.from_seq is not None:
        argv += ["--from", str(args.from_seq)]
    if args.to_seq is not None:
        argv += ["--to", str(args.to_seq)]
    if args.anchor_log:
        argv += ["--anchor-log", args.anchor_log]
    if args.anchor_rev:
        argv += ["--anchor-rev", args.anchor_rev]
    if args.anchor_path:
        argv += ["--anchor-path", args.anchor_path]
    if args.repo:
        argv += ["--repo", args.repo]
    if args.cite:
        argv += ["--cite", args.cite]
    # A line that holds a lone surrogate cannot be hashed (neither build nor the base hook writes one, so it was changed
    # after it was written). 5.0.0 C4V sync: the base audit_log (KI-257) reports it itself as `BROKEN seq=N: holds text
    # that is not valid UTF-8`, so the 3.0.0-ds.8 / KI-123 digest wrapper is gone and the check is the base's alone.
    saved = sys.argv
    sys.argv = argv
    try:
        return audit.main()
    finally:
        sys.argv = saved


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")  # before parse_args: --help prints during parsing
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build", help="reconstruct the action log from DSH session logs")
    build_parser.add_argument("--out", required=True, help="audit JSONL file to write")
    build_parser.add_argument("--force", action="store_true", help="replace an existing --out file")
    build_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                              help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    build_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    build_parser.add_argument("--project-dir", action="append", default=[],
                              help="only sessions whose cwd is this folder or below (repeatable)")
    build_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (session start)")
    build_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (session start)")
    build_parser.add_argument("--session", action="append", default=[],
                              help="only this session id / id prefix / agent name (repeatable)")
    build_parser.add_argument("--json", action="store_true", help="print the build summary as JSON")
    build_parser.add_argument("--input-limit", type=int, default=0,
                              help="2.2.5-ds.5: cut each input at this many characters (default 0: keep it whole); a cut "
                                   "line is marked input_cut")
    loops_parser = sub.add_parser("loops", help="2.3.0-ds.6 / 2.4.0-ds.6: find calls that go in circles (names and hashes only)")
    loops_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                              help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    loops_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    loops_parser.add_argument("--project-dir", action="append", default=[],
                              help="only sessions whose cwd is this folder or below (repeatable)")
    loops_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (2.5.0-ds.6: each call's own time)")
    loops_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (2.5.0-ds.6: each call's own time)")
    loops_parser.add_argument("--session", action="append", default=[],
                              help="only this session id / id prefix / agent name (repeatable)")
    loops_parser.add_argument("--events", nargs="+", metavar="FILE",
                              help="plain JSONL event files, one session each (synthetic fixtures), instead of the logs")
    loops_parser.add_argument("--config", help="2.4.0-ds.6: loops config JSON (DW 2.4.0 loop_guard schema: thresholds, "
                                               "child_tools, allow list)")
    loops_parser.add_argument("--repeat", type=int, help="repeat: this many of the same call (default 3)")
    loops_parser.add_argument("--window", type=int, help="all categories: within this many calls (default 20)")
    loops_parser.add_argument("--retry-errors", dest="retry_errors", type=int,
                              help="retry_same_error: this many failures in a row (default 2)")
    loops_parser.add_argument("--ping-pong", dest="ping_pong", type=int,
                              help="ping_pong: this many calls in turn, A B A B ... (default 6)")
    loops_parser.add_argument("--rounds", type=int, help="2.3.0-ds.6 flag: ping_pong rounds R = --ping-pong 2R")
    loops_parser.add_argument("--poll", type=int, help="poll_no_progress: same result this many times (default 3)")
    loops_parser.add_argument("--bad-args", dest="bad_args", type=int,
                              help="bad_args: this many refused calls of one tool (default 2)")
    loops_parser.add_argument("--show", type=int, default=20, help="lines printed per category (default 20; --json has all)")
    loops_parser.add_argument("--json", action="store_true", help="print the result as JSON")
    loops_parser.add_argument("--out", help="also write the JSON result to this file (status_gen.py \"loops\" reads it)")
    inject_parser = sub.add_parser("inject", help="2.4.0-ds.6: prompt-injection warnings in the tool outputs "
                                   "(after the fact; categories and line numbers only)")
    inject_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                               help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    inject_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    inject_parser.add_argument("--project-dir", action="append", default=[],
                               help="only sessions whose cwd is this folder or below (repeatable)")
    inject_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (session start)")
    inject_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (session start)")
    inject_parser.add_argument("--session", action="append", default=[],
                               help="only this session id / id prefix / agent name (repeatable)")
    inject_parser.add_argument("--events", nargs="+", metavar="FILE",
                               help="plain JSONL event files, one session each (synthetic fixtures), instead of the logs")
    inject_parser.add_argument("--tool", action="append", default=[],
                               help="only the outputs of this tool (e.g. web_fetch; repeatable; default all)")
    inject_parser.add_argument("--show", type=int, default=40, help="lines printed (default 40; --json has all)")
    inject_parser.add_argument("--json", action="store_true", help="print the result as JSON")
    reads_parser = sub.add_parser("reads", help="2.5.0-ds.6: the most re-read paths (read count, result bytes; "
                                  "prints paths, keep the output local)")
    reads_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                              help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    reads_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    reads_parser.add_argument("--project-dir", action="append", default=[],
                              help="only sessions whose cwd is this folder or below (repeatable)")
    reads_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (each call's own time)")
    reads_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (each call's own time)")
    reads_parser.add_argument("--session", action="append", default=[],
                              help="only this session id / id prefix / agent name (repeatable)")
    reads_parser.add_argument("--events", nargs="+", metavar="FILE",
                              help="plain JSONL event files, one session each (synthetic fixtures), instead of the logs")
    reads_parser.add_argument("--top", type=int, default=20, help="paths listed (default 20)")
    reads_parser.add_argument("--json", action="store_true", help="print the result as JSON")
    closeout_parser = sub.add_parser("closeout", help="4.0.0+ds.9: the closing check after the fact (base stop_gate "
                                     "--hook stop on the last reply: N2 / N13 / N16 / N17; lang_check --po)")
    closeout_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                                     help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    closeout_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    closeout_parser.add_argument("--project-dir", action="append", default=[],
                                     help="only sessions whose cwd is this folder or below (repeatable)")
    closeout_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (session start)")
    closeout_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (session start)")
    closeout_parser.add_argument("--session", action="append", default=[],
                                     help="only this session id / id prefix / agent name (repeatable)")
    closeout_parser.add_argument("--events", nargs="+", metavar="FILE",
                                     help="plain JSONL event files (fixtures), one session each, not the logs")
    closeout_parser.add_argument("--message-file",
                                 help="check this text (a file, or - for stdin) instead of a session's last reply")
    closeout_parser.add_argument("--session-id", help="with --message-file: the session id stop_gate keys its state on")
    closeout_parser.add_argument("--config", help="director_work.json (runtime.stop_gate, runtime.usage, language)")
    closeout_parser.add_argument("--now", help="ISO time instead of the clock (tests)")
    who = closeout_parser.add_mutually_exclusive_group()
    who.add_argument("--po", dest="po", action="store_true", default=None,
                     help="the reply goes to the PO: lang_check --po (default for a root session and --message-file)")
    who.add_argument("--not-po", dest="po", action="store_false", help="a worker reply")
    closeout_parser.add_argument("--director", action="append", default=[],
                                 help="4.0.0+ds.9, the guard step: this session id / agent name is the Director too")
    closeout_parser.add_argument("--root-director", action="store_true",
                                 help="4.0.0+ds.9, the guard step: every root session is the Director (on by default "
                                      "when the reply goes to the PO)")
    closeout_parser.add_argument("--json", action="store_true", help="print the result as JSON")
    checkin_parser = sub.add_parser("checkin", help="6.0.0+ds.13: the reminders that wait for the Director, at the start of a "
                                    "round and before every dispatch (the checks of closeout, no verdict; exit 0 / 1 / 2)")
    checkin_parser.add_argument("--session", action="append", default=[],
                                help="the conversation (default DW_SESSION_ID, else the newest root session of the project)")
    checkin_parser.add_argument("--cwd", help="a folder of the project (default: the current folder)")
    checkin_parser.add_argument("--config", help="director_work.json (default: the one of the project's DIRECTOR folder)")
    checkin_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                                help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    checkin_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    checkin_parser.add_argument("--now", help="ISO time instead of the clock (tests)")
    checkin_parser.set_defaults(project_dir=[], since=None, until=None, events=None, message_file=None, session_id=None, po=None,
                                director=[], root_director=False, json=False)
    guard_parser = sub.add_parser("guard", help="4.0.0+ds.9: base runtime.danger rules (N7) and director writes "
                                  "(DW6, runtime.roles) on the logged calls, after the fact")
    guard_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                                  help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    guard_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    guard_parser.add_argument("--project-dir", action="append", default=[],
                                  help="only sessions whose cwd is this folder or below (repeatable)")
    guard_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (session start)")
    guard_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (session start)")
    guard_parser.add_argument("--session", action="append", default=[],
                                  help="only this session id / id prefix / agent name (repeatable)")
    guard_parser.add_argument("--events", nargs="+", metavar="FILE",
                                  help="plain JSONL event files (fixtures), one session each, not the logs")
    guard_parser.add_argument("--config", help="director_work.json (runtime.danger, runtime.roles; the same file "
                              "hook_guard.py --hook pre-tool reads)")
    guard_parser.add_argument("--director", action="append", default=[],
                              help="this session id / agent name is the Director (repeatable; adds to "
                                   "runtime.roles.director_sessions)")
    guard_parser.add_argument("--root-director", action="store_true",
                              help="every root (non-subagent) session is the Director")
    guard_parser.add_argument("--json", action="store_true", help="print the result as JSON")
    wakes_parser = sub.add_parser("wakes", help="5.0.0 (KI-126): the schedule tool calls in the logs (did the Director "
                                  "schedule its wake with schedule_create; delivery at WAKE_AT is not in the log)")
    wakes_parser.add_argument("--log-root", "--sessions-root", dest="log_root",
                              help="DSH sessions root (default %%USERPROFILE%%\\.dsh\\sessions)")
    wakes_parser.add_argument("--cache-root", help="DSH projection cache root, for agent names")
    wakes_parser.add_argument("--project-dir", action="append", default=[],
                              help="only sessions whose cwd is this folder or below (repeatable)")
    wakes_parser.add_argument("--since", help="local date YYYY-MM-DD, inclusive (each call's own time)")
    wakes_parser.add_argument("--until", help="local date YYYY-MM-DD, inclusive (each call's own time)")
    wakes_parser.add_argument("--session", action="append", default=[],
                              help="only this session id / id prefix / agent name (repeatable)")
    wakes_parser.add_argument("--events", nargs="+", metavar="FILE",
                              help="plain JSONL event files (fixtures), one session each, not the logs")
    wakes_parser.add_argument("--json", action="store_true", help="print the result as JSON")
    verify_parser = sub.add_parser("verify", help="delegate to audit_log.py verify (hash chain, anchors)")
    verify_parser.add_argument("--log", required=True, help="audit JSONL file to verify")
    verify_parser.add_argument("--from", dest="from_seq", type=int)
    verify_parser.add_argument("--to", dest="to_seq", type=int)
    verify_parser.add_argument("--anchor-log", help="file with AUDIT_HEAD lines")
    verify_parser.add_argument("--anchor-rev", help="commit whose --anchor-path holds the AUDIT_HEAD lines")
    verify_parser.add_argument("--anchor-path", help="path of DIRECTOR_LOG inside the repo, for --anchor-rev")
    verify_parser.add_argument("--repo", help="repo for --anchor-rev")
    verify_parser.add_argument("--cite", help="an AUDIT_RANGE line to check")
    a = ap.parse_args(argv)
    for field in ("since", "until"):
        value = getattr(a, field, None)
        if value:
            try:
                dsh.parse_day(value)
            except ValueError:
                print(f"dsh_audit: --{field} {value} is not YYYY-MM-DD", file=sys.stderr)
                return 2
    if a.command == "build":
        if a.input_limit < 0:
            print("NOT_RUN --input-limit must be 0 (no cut) or more")
            return 2
        return cmd_build(a)
    if a.command == "loops":
        return cmd_loops(a)
    if a.command == "inject":
        return cmd_inject(a)
    if a.command == "reads":
        if a.top < 1:
            print("NOT_RUN --top must be 1 or more")
            return 2
        return cmd_reads(a)
    if a.command == "wakes":
        return cmd_wakes(a)
    if a.command == "closeout":
        if a.session_id and not a.message_file:
            print("NOT_RUN --session-id goes with --message-file (a session's reply is keyed on its own id)")
            return 2
        return cmd_closeout(a)
    if a.command == "checkin":
        return cmd_checkin(a)
    if a.command == "guard":
        return cmd_guard(a)
    return cmd_verify(a)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
