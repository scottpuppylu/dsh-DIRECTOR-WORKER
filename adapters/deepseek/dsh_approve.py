r"""Approve the project brief from the user's own words in a DeepSeek Harness (DSH) chat (5.0.0, WO-410-14, KI-028).

The user says yes in the DSH chat; the Director runs this tool; nobody pastes a command and nobody clicks anything.

  python -I -X utf8 <REPO>/DIRECTOR/adapters/deepseek/dsh_approve.py [--brief DIRECTOR/BRIEF.md] [--evidence dsh]
         [--snapshot-dir DIR] [--session ID ...] [--project-dir DIR ...] [--log-root DIR] [--cache-root DIR]
         [--events FILE ...] [--read N] [--json]

6.0.0+ds.13 (KI-372): when his message says more than the card's words, or he said something after it, the base stops once
with READ_FIRST and shows those messages whole: the Director reads them and runs this again with the --read number it
names (still an approval), or changes the card (it was not). The user does nothing more.

DSH has no hook that hands a tool the chat record, so this tool reads it itself (`--evidence dsh`, the default and
only kind): the root (Director) session logs session.v4.jsonl.zstd under ~/.dsh/sessions (decoded with the Node DSH
ships, as dsh_audit.py does). It writes the chat as plain JSONL lines {role, content, timestamp} and runs the base
`tools/spec_gate.py approve --from-chat --transcript <that file>`, so the base decides (KI-031): the card's
`使用者確認原話` must be in a user message; words only in the agent's messages are SELF_APPROVAL, nowhere NO_USER_WORDS,
and nothing is written then.

What counts as the user (measured on the local DSH 0.2.2-rc.5 logs, 132 sessions):
  user     a user/message of a ROOT session whose data.source.kind is "user" and that carries the client's rpcId (the
           desktop app sent it from the chat box). 227 of 233 root "user" messages had one; the 6 without were the
           app's own prompts (a note-taker plugin, "Reply with exactly: OK" checks).
  agent    everything else the model sees as a user message: "user" without rpcId, agent-message (a relay from
           another agent), subagent-settled, runtime-context, time-context, skill-catalog, agent-instructions (the
           AGENTS.md baseline), plugin:*, goal, compact-checkpoint, user-approval (a policy change notice), and any
           kind this tool does not know. They are written as role "assistant" so that words found only there are
           SELF_APPROVAL, not a user's approval. A message DSH's schedule_create delivers is one of these too unless
           it carries an rpcId (not seen in the local logs: see README, 未實測).
  skipped  subagent (worker) sessions: their first "user" message is the Director's prompt (side chain).
Only text parts count; reasoning and images do not.

Which sessions: --session (an id or its start), else the root sessions whose cwd is under --project-dir, by default
the folder that holds the brief's DIRECTOR/ folder. --events FILE reads plain JSONL event files instead of the logs
(tests and offline checks); the record then says so (dsh_input "events-file"), so it never passes for the real log.

After the base wrote <DIR>/<版次>-<sha256>.approval.json, this tool adds the DSH facts to it: host "dsh",
dsh_input ("session-log" or "events-file"), dsh_sessions (ids), dsh_messages (user / agent counts). The transcript
file stays beside the record (<DIR>/<版次>-dsh-chat.jsonl) so gate_check / a reviewer can read it again.

Rule (purpose, why a reminder is not enough, what it must not block, the legal way out):
  DSH_APPROVE_USER_ONLY  purpose: the approval is the user's, not the agent's (AR-032); why not a reminder: an agent
      that writes the words itself would pass a reminder. It must not block: an approval typed in the chat box (rpcId
      present), one sent with an image attached, one said in an earlier root session of the same project, one whose
      words differ only in spaces, line breaks or 「」 (the base ignores those). Legal way out: when the chat cannot be
      read (no Node, no log), the base honest path `spec_gate.py approve --from-chat` with no transcript still works
      and is recorded as source=brief verified=false.

Last line `DSH_APPROVE: PASS|FAIL|NOT_RUN ...`. Exit 0 approved (the base printed SPEC_GATE: PASS), 1 the base refused
(SELF_APPROVAL, NO_USER_WORDS, a content problem), 2 cannot run (no brief, no session, the logs cannot be read).
Standard library only, Python 3.9 or later.
"""
import argparse
import datetime
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
TIMEOUT = 120
AUDIT = None  # a loaded dsh_audit module to use instead of loading one (the self-test's plain-log stand-in)


def load_local(name):
    """A sibling DSH module (the tools run with -I, so this folder is not on sys.path)."""
    spec = importlib.util.spec_from_file_location(f"dsh_approve_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def base_tool(name):
    """A base tool: <REPO>/tools in the repo, DIRECTOR/tools in an install (two folders up either way)."""
    return HERE.parent.parent / "tools" / f"{name}.py"


def text_of(content):
    """The text parts of a DSH message content (a string or a list of parts); images and reasoning are left out."""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(part.get("text", "") for part in content
                     if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str))


def speaker(event):
    """("user" | "assistant" | None, text) of one DSH event: who said it, for the approval."""
    kind = event.get("type")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    if kind == "assistant/message":
        message = data.get("message") if isinstance(data.get("message"), dict) else data
        return "assistant", text_of(message.get("content"))
    if kind != "user/message":
        return None, ""
    source = data.get("source") if isinstance(data.get("source"), dict) else {}
    text = text_of(data.get("content") if "content" in data else (data.get("message") or {}).get("content"))
    if source.get("kind") == "user" and isinstance(source.get("rpcId"), str) and source.get("rpcId"):
        return "user", text
    return "assistant", text


def export(sessions, iso_from_ms):
    """(JSONL text, user count, agent count) of the root sessions' messages, oldest session first."""
    lines, users, agents = [], 0, 0
    for _, events in sessions:
        for event in events:
            role, text = speaker(event)
            if role is None or not text.strip():
                continue
            when = event.get("time")
            stamp = iso_from_ms(when) if isinstance(when, (int, float)) and not isinstance(when, bool) else None
            sender = {"origin": {"kind": "human"}} if role == "user" else {}  # speaker(): the log says he typed it (base KI-018 asks who sent it)
            lines.append(json.dumps({"role": role, "content": text, "timestamp": stamp, **sender}, ensure_ascii=False))
            users += role == "user"
            agents += role == "assistant"
    return "".join(line + "\n" for line in lines), users, agents


def root_sessions(audit, args, brief):
    """[(session id, events)] of the root sessions to read, oldest first; raises DshError when there are none."""
    dsh = audit.dsh
    warnings, skipped = [], []
    project = [] if (args.session or args.events) else (args.project_dir or [str(brief.resolve().parent.parent)])
    query = argparse.Namespace(events=args.events, session=args.session, project_dir=project, since=None, until=None,
                               log_root=args.log_root, cache_root=args.cache_root)
    found = []
    for header_id, _, events in audit.event_sources(query, warnings, skipped, keep=lambda event: speaker(event)[0] is not None):
        _, _, created, worker, _ = audit.header_info(events, header_id)
        if not worker:
            found.append((created if isinstance(created, (int, float)) else 0, header_id, events))
    if not found:
        where = f"--session {' '.join(args.session)}" if args.session else (
            "--events" if args.events else f"project {project[0]}")
        raise dsh.DshError(f"no root (Director) session found for {where}; name it with --session ID")
    found.sort(key=lambda item: item[0])
    return [(item[1], item[2]) for item in found]


def write_atomic(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with open(temp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(temp, path)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--brief", default="DIRECTOR/BRIEF.md", help="the project brief (default DIRECTOR/BRIEF.md)")
    ap.add_argument("--evidence", choices=["dsh"], default="dsh", help="where the chat is read from (DSH logs)")
    ap.add_argument("--snapshot-dir", help="the snapshot folder (default: brief-history beside the brief)")
    ap.add_argument("--session", action="append", default=[], help="a root session id or its start")
    ap.add_argument("--project-dir", action="append", default=[],
                    help="root sessions whose cwd is under this folder (default: the brief's project)")
    ap.add_argument("--log-root", "--sessions-root", dest="log_root", help="DSH session log root (~/.dsh/sessions)")
    ap.add_argument("--cache-root", help="DSH projection cache root")
    ap.add_argument("--events", nargs="+", metavar="FILE", help="plain JSONL event files instead of the logs (tests)")
    ap.add_argument("--read", metavar="N", type=int, help="the messages up to number N are read and are an approval of this "
                    "card (READ_FIRST gives the number)")
    ap.add_argument("--json", action="store_true", help="print the result as one JSON line before the last line")
    args = ap.parse_args(argv)
    brief = pathlib.Path(args.brief)
    if not brief.is_file():
        print(f"DSH_APPROVE: NOT_RUN no brief at {brief} (write it from templates/BRIEF.md with the user first)")
        return 2
    folder = pathlib.Path(args.snapshot_dir) if args.snapshot_dir else brief.parent / "brief-history"
    audit = AUDIT or load_local("dsh_audit")
    try:
        sessions = root_sessions(audit, args, brief)
    except audit.dsh.DshError as error:  # NodeMissing is one too
        print(f"DSH_APPROVE: NOT_RUN {error}")
        print("NEXT: name the Director session with --session ID; if the chat cannot be read at all, the base honest "
              "path still works: tools/spec_gate.py approve --from-chat (recorded as source=brief verified=false)")
        return 2
    body, users, agents = export(sessions, audit.dsh.iso_from_ms)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    transcript = folder / f"dsh-chat-{stamp}.jsonl"
    write_atomic(transcript, body)
    print(f"  CHAT {transcript} sessions={len(sessions)} user={users} agent={agents}")
    done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(base_tool("spec_gate")), "approve", "--brief",
                           str(brief), "--snapshot-dir", str(folder), "--from-chat", "--transcript", str(transcript)]
                          + (["--read", str(args.read)] if args.read is not None else []),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                          timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    out = done.stdout or ""
    print(out.rstrip())
    record = next((line.split()[1] for line in out.splitlines() if line.strip().startswith("APPROVAL ")), None)
    passed = done.returncode == 0 and any(line.startswith("SPEC_GATE: PASS") for line in out.splitlines())
    result = {"result": "PASS" if passed else "FAIL", "sessions": [s for s, _ in sessions], "user": users,
              "agent": agents, "transcript": transcript.as_posix(), "record": record,
              "input": "events-file" if args.events else "session-log"}
    if passed and record and pathlib.Path(record).is_file():
        data = json.loads(pathlib.Path(record).read_text(encoding="utf-8"))
        data.update({"host": "dsh", "dsh_input": result["input"], "dsh_sessions": result["sessions"],
                     "dsh_messages": {"user": users, "agent": agents},
                     "dsh_transcript_sha256": audit.dsh.file_sha256(transcript)[0]})
        write_atomic(record, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        # 5.0.0 C2W (base KI-219): the base keeps brief-history/HASHES.json of what its own tools wrote; this tool
        # rewrote the record, so its new hash goes on the list (else spec_gate check says APPROVAL_BROKEN)
        spec = importlib.util.spec_from_file_location("dsh_approve_spec_gate", base_tool("spec_gate"))
        spec_gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(spec_gate)
        if hasattr(spec_gate, "record_hashes") and not spec_gate.record_hashes(pathlib.Path(record).parent,
                                                                               [pathlib.Path(record).name]):
            print(f"  WARN brief-history/HASHES.json cannot be read; {pathlib.Path(record).name} is not listed and "
                  "spec_gate check will say APPROVAL_BROKEN")
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    if passed:
        print(f"DSH_APPROVE: PASS sessions={len(sessions)} user={users} input={result['input']}")
        return 0
    if done.returncode == 2:
        print(f"DSH_APPROVE: NOT_RUN spec_gate exit 2")
        return 2
    if "READ_FIRST" in out:
        print("NEXT: read the messages above; when they do approve this card, run this command again with the --read number "
              "above; when they do not, change the card")
        print(f"DSH_APPROVE: FAIL spec_gate exit {done.returncode} (READ_FIRST: the user said more than the card's words)")
        return 1
    print(f"DSH_APPROVE: FAIL spec_gate exit {done.returncode} (the user's own words were not found as the user's)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
