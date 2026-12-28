r"""The user's words in a DeepSeek Harness (DSH) conversation, for the base tools (6.0.0+ds.13, KI-372, KI-375).

DSH keeps a conversation as compressed session logs in its own event format, so the base tools cannot read it. This file
is the "consent_reader" of VARIANT.json: it writes a plain copy of the conversation, one JSON object a line in the shape
the base already reads, and the base does the rest. What the words mean is read by the Director; nothing here judges it.

  transcript_of(session)      the copy of that conversation, made again from the DSH log each time; None when DSH has none
  why_not(session)            why the last transcript_of(session) gave None, "" after one that worked (6.0.0+ds.13)
  spoken(entry)               the base rule (tools/consent.py), unchanged: the copy has its shape
  calls_of(entry)             the base rule for the tool calls and answers of a line, unchanged
  export(session, events)     the same copy from events that are read already (dsh_audit.py closeout, --events files)

Who said it is a fact of the log, never of the text (the rule of dsh_approve.py): a user/message of a root session whose
source kind is user and that carries the rpcId of the DSH window, or an ask_user_question answer DSH handed back without
an error. A subagent's task text, plug-ins, reminders and sessions a program drives (no rpcId) are not the user.

The copy: <temp>/dw-dsh-chat/<session id>.jsonl (DW_DSH_CHAT_DIR to change it), readable by this user only, secrets masked
(tools/secret_mask.py), nothing written below ~/.dsh. The same log always gives the same lines, and a longer log only adds
lines at the end, so the places consent.py keeps stay right and a copy that was changed or deleted is simply made again.
Every line is compared with the DSH log each time; only the slow part, masking, is skipped for a line of the last copy that
needed none (<session id>.mask says which copy and which secret_mask.py that was; without it every line is masked).

The Director's command (the same as tools/consent.py, with the conversation found by itself):
  python -I -X utf8 adapters/deepseek/dsh_consent.py messages [--last N]
  python -I -X utf8 adapters/deepseek/dsh_consent.py grant --message ID [--context ID ...] [--list FILE] -- git push origin main
  python -I -X utf8 adapters/deepseek/dsh_consent.py read --upto ID --verdict 沒收回|不同意|不確定
  python -I -X utf8 adapters/deepseek/dsh_consent.py done GRANT-ID | status
The conversation is --session ID, else the one this shell belongs to (DSH_SESSION_ID, which DSH sets, else DW_SESSION_ID), else the root
session of this project whose log was written last. A wrong guess gives nothing away: a message id that is not in that conversation is refused.
The user does nothing in any of this.

Who may record (6.0.0+ds.13, KI-418): the conversation the user speaks in. A shell of a conversation he wrote nothing in is a worker's; there
grant, read, ready, judged, small, tool and done are refused, also when --session names the Director's conversation and when tools/consent.py
is run by itself. messages, show and status only look and stay.

What a yes covers is the base's rule for every platform (tools/consent.py: a push, a branch, a worktree, a publish command, a delete with every
name written out); there is no rule of its own here.
"""
import hashlib
import importlib.util
import itertools
import json
import os
import pathlib
import re
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
ENV_DIR = "DW_DSH_CHAT_DIR"
ENV_SHELL, ENV_SESSION = "DSH_SESSION_ID", "DW_SESSION_ID"  # the first is set by DSH and wins
RECORDS = {"grant", "read", "ready", "judged", "small", "tool", "done"}
QUESTION_TOOL = "ask_user_question"
TOOL_NAMES = {"pwsh": "PowerShell", "powershell": "PowerShell", "bash": "Bash", "sh": "Bash", "zsh": "Bash", "write": "Write",
              "edit": "Edit", "multi_edit": "MultiEdit", "read": "Read", "grep": "Grep", "glob": "Glob", QUESTION_TOOL: "AskUserQuestion"}
OUTPUT_KEPT = 16_000  # characters of one tool result in the copy: its start and its end
HEADER_WITHIN = 1000  # events in which the header of a log must stand
LOOK_AT = 40  # the newest logs whose header is read to find this project's conversation
_KEPT = {}
_WHY = {}  # session -> why its conversation could not be read the last time


def load_local(name):
    """A DSH module beside this one, else a base tool two folders up (the tools run with -I)."""
    path = HERE / f"{name}.py"
    path = path if path.is_file() else HERE.parent.parent / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"dsh_consent_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def kept(name):
    if name not in _KEPT:
        _KEPT[name] = load_local(name)
    return _KEPT[name]


def base():
    """tools/consent.py with its own reading rule (its platform reader switched off, or it would ask this file again)."""
    if "base" not in _KEPT:
        module = load_local("consent")
        module._READER.append(None)
        _KEPT["base"] = module
    return _KEPT["base"]


def spoken(entry):
    return base().spoken(entry)


def calls_of(entry):
    """The tool calls and answers of a line of the copy, by the base's own reading: without it the base takes a conversation that has none yet for one
    it cannot read (NOT_CHECKED, and a yes is refused when the git settings changed)."""
    return base().parts(entry)


def chat_dir():
    given = os.environ.get(ENV_DIR, "").strip()
    return pathlib.Path(given).expanduser() if given else pathlib.Path(tempfile.gettempdir()) / "dw-dsh-chat"


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(part["text"] for part in content if isinstance(part, dict) and part.get("type") == "text"
                     and isinstance(part.get("text"), str)) if isinstance(content, list) else ""


def ident(value):
    """An id the base can look up ([0-9A-Za-z_-], 8 or more): the log's own when it fits, else made from it."""
    value = str(value or "")
    return value if re.fullmatch(r"[0-9A-Za-z_-]{8,}", value) else "dsh-" + hashlib.sha256(value.encode("utf-8", "replace")).hexdigest()[:16]


def arguments_of(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {"text": value}
    return value if isinstance(value, dict) else {"value": value}


def answers_of(asked, text):
    """{question: what the user picked or typed} of an ask_user_question result, or {} when it holds none."""
    try:
        rows = json.loads(text).get("answers")
    except (ValueError, AttributeError):
        return {}
    titles = {str(q.get("id")): str(q.get("question") or q.get("header") or q.get("id"))
              for q in asked.get("questions") or [] if isinstance(q, dict)} if isinstance(asked.get("questions"), list) else {}
    out = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        said = [str(x) for x in row.get("selected") or [] if isinstance(x, (str, int, float))]
        said += [str(row["custom"])] if row.get("custom") else []
        if said:
            out[titles.get(str(row.get("id")), str(row.get("id")))] = ", ".join(said)
    return out


def card_of(asked):
    """The question card in the shape of Claude Code's AskUserQuestion, options included."""
    return {"questions": [{"question": str(q.get("question") or ""), "header": str(q.get("header") or ""),
                           "options": q.get("options") or [], "multiSelect": bool(q.get("multi_select"))}
                          for q in asked.get("questions") or [] if isinstance(q, dict)]} \
        if isinstance(asked.get("questions"), list) else asked


def entries_of(events, dsh):
    """The lines of the copy, one or more for each event that carries a message, a tool call or a result. The events may come one at
    a time (KI-427); the header that says whose conversation it is stands at the start. Not there: nobody is taken for the user."""
    events, ahead = iter(events), []
    for event in events:
        ahead.append(event)
        if event.get("type") == "session" or len(ahead) >= HEADER_WITHIN:
            break
    header = dsh.session_header(ahead)
    depth = header.get("delegationDepth")
    home = header.get("cwd") if isinstance(header.get("cwd"), str) else None  # a relative name in a call stands in it (N13 needs it)
    root = not (header.get("origin") == "subagent" or isinstance(depth, int) and depth > 0) and (bool(header) or len(ahead) < HEADER_WITHIN)
    calls = {}
    for event in itertools.chain(ahead, events):
        kind, data = event.get("type"), event.get("data") if isinstance(event.get("data"), dict) else {}
        when = {"timestamp": dsh.iso_from_ms(event.get("time"))}
        if kind == "user/message":
            source = data.get("source") if isinstance(data.get("source"), dict) else {}
            text = text_of(data["content"] if "content" in data else (data.get("message") or {}).get("content"))
            parts = data["content"] if "content" in data else (data.get("message") or {}).get("content")
            shown = [{"type": "image"} for part in parts if isinstance(part, dict) and "image" in str(part.get("type"))] if isinstance(parts, list) else []
            if not text.strip() and not shown:
                continue
            if source.get("kind") != "user":  # a plug-in, a reminder, a settled subagent
                yield {"type": "system", "uuid": ident(data.get("id")), **when, "message": {"role": "system", "content": text}}
            elif root and isinstance(source.get("rpcId"), str) and source["rpcId"]:
                # 6.1.0+ds.15 (base KI-538): that he sent pictures, not the pictures; the base then says that somebody has to look at them
                yield {"type": "user", "uuid": ident(data.get("id")), **when, "origin": {"kind": "human"},
                       "message": {"role": "user", "content": [*([{"type": "text", "text": text}] if text.strip() else []), *shown] if shown else text}}
            else:  # a task for a subagent, or a session a program drives
                yield {"type": "user", "uuid": ident(data.get("id")), **when, "isMeta": True, "origin": {"kind": "program"},
                       "message": {"role": "user", "content": text}}
        elif kind == "assistant/message":
            message = data.get("message") if isinstance(data.get("message"), dict) else data
            text = text_of(message.get("content"))
            if text.strip():
                yield {"type": "assistant", "uuid": ident(message.get("id")), **when,
                       "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}
        elif kind in ("tool/call", "tool/ptc-dispatch"):
            call = data.get("callId") if kind == "tool/call" else data.get("subCallId")
            name, given = str(data.get("name") or ""), arguments_of(data.get("arguments"))
            asked = name.lower() == QUESTION_TOOL
            if asked:
                calls[call] = (asked, given)
            here = next((given[key] for key in ("cwd", "workdir") if isinstance(given.get(key), str) and given[key]), home)
            yield {"type": "assistant", "uuid": ident(f"{call}:call"), **when, **({"cwd": here} if here else {}), "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": str(call), "name": TOOL_NAMES.get(name.lower(), name),
                 # KI-638: when a job of DSH ends is told by no line of this copy: the closing check does not wait for one
                 "input": card_of(given) if asked else dict(given, end_unknown=True) if given.get("run_in_background") is True else given}]}}
            if kind == "tool/ptc-dispatch":
                yield result_line(call, data, asked, given, root, when)
        elif kind == "tool/result":
            message = data.get("message") if isinstance(data.get("message"), dict) else {}
            call = message.get("toolCallId") or data.get("callId")
            asked, given = calls.get(call, (False, {}))
            yield result_line(call, message, asked, given, root, when)


def result_line(call, data, asked, given, root, when):
    text, failed = text_of(data.get("content")), bool(data.get("isError") or data.get("error"))
    if not asked and len(text) > OUTPUT_KEPT:  # masking megabytes of output costs seconds; nobody is quoted from it
        text = f"{text[:OUTPUT_KEPT // 2]}\n[... {len(text) - OUTPUT_KEPT} characters left out ...]\n{text[-(OUTPUT_KEPT // 2):]}"
    parts = data.get("content") if isinstance(data.get("content"), list) else []
    if any(isinstance(part, dict) and "image" in str(part.get("type")) for part in parts):  # that a picture was looked at, not the picture
        text = [{"type": "text", "text": text}, {"type": "image"}]
    line = {"type": "user", "uuid": ident(f"{call}:result"), **when, "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": str(call), "content": text, "is_error": failed}]}}
    said = answers_of(given, text) if asked and root and not failed and isinstance(text, str) else {}
    line["toolUseResult"] = {"answers": said, "questions": card_of(given).get("questions")} if said else {"isError": failed}
    if said:
        line.update(origin={"kind": "human"}, sourceToolAssistantUUID=ident(f"{call}:call"))
    return line


def stamp_of(body):
    """Which copy was masked by which secret_mask.py. body: its bytes, or the open file they are read from piece by piece."""
    found = hashlib.sha256(pathlib.Path(kept("secret_mask").__file__).read_bytes())
    for piece in iter(lambda: body.read(1 << 20), b"") if hasattr(body, "read") else [body]:
        found.update(piece)
    return found.hexdigest()


def stamp_at(path):
    """stamp_of the copy at PATH, or None when there is none."""
    try:
        with open(path, "rb") as body:
            return stamp_of(body)
    except OSError:
        return None


def masked_before(path, stamp):
    """Whether the copy at PATH (its stamp_at is STAMP) is the one this secret_mask.py masked."""
    try:
        return stamp is not None and path.with_suffix(".mask").read_text(encoding="ascii").strip() == stamp
    except (OSError, ValueError):
        return False


def lines_of(entries, old):
    """The lines of the copy, one at a time. A line of the last copy (OLD: its lines) is never believed: it only spares the masking when it
    is, letter for letter, what the log says now (then masking changed nothing in it)."""
    masks, audit, old = kept("secret_mask"), kept("audit_log"), iter(old)
    for entry in entries:
        entry = audit.encodable(entry)
        line = json.dumps(entry, ensure_ascii=False).encode("utf-8") + b"\n"
        if next(old, None) != line:
            line = json.dumps(masks.mask_tree(entry), ensure_ascii=False).encode("utf-8") + b"\n"
        yield line


def put(path, lines, was=None):
    """Write a file of the copy line by line, in one step for who reads it; -> its stamp. WAS: the stamp_at of the file there now: nothing
    is replaced when it holds the same already."""
    temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        with open(temp, "wb") as out:
            for line in lines:
                out.write(line)
        stamp = stamp_at(temp)
        for attempt in range(5):  # Windows refuses to replace a file another process is reading
            if stamp == was:
                return stamp
            try:
                os.replace(temp, path)
                return stamp
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.2)
                was = stamp_at(path)
        return stamp
    finally:
        temp.unlink(missing_ok=True)


def export(session, events):
    """Write the copy of one conversation; its path. OSError when it cannot be written. 6.0.0+ds.13 (KI-427): events may come one at a time,
    and neither the log nor the copy is held whole."""
    if not re.fullmatch(r"[\w-]+", str(session)):
        raise ValueError(f"not a session id: {session!r}")
    folder = chat_dir()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder.resolve() / f"{session}.jsonl"
    was = stamp_at(path)
    with open(path if masked_before(path, was) else os.devnull, "rb") as old:
        # the generator is closed with the file: a copy that is open could not be replaced on Windows
        def lines():
            yield from lines_of(entries_of(events, kept("dsh_session")), old)
            old.close()
        stamp = put(path, lines(), was)
    try:
        put(path.with_suffix(".mask"), [stamp.encode("ascii")])
    except OSError:
        pass  # the next copy masks every line again
    return path


def caller():
    """The conversation this shell belongs to, or ""."""
    return next((v for v in (os.environ.get(name, "").strip() for name in (ENV_SHELL, ENV_SESSION)) if v), "")


def not_his(session=None):
    """Why the conversation this shell belongs to may not record what the user meant, or "" (6.0.0+ds.13, KI-418). A fact of the DSH log:
    did he write there? DSH named none: nothing is known here, and the base still asks whether he said the words that are cited."""
    here = session or os.environ.get(ENV_SHELL, "").strip()
    if not here:
        return ""
    path = copy_of(here)
    if path is None:
        return f"讀不到這個指令視窗自己的對話（{here}：{why_not(here)}），不知道是不是總監：再試一次，還是不行就回報總監"
    if base().user_wrote(str(path)):
        return ""
    return ("使用者沒有在這個對話說過話，這是工作線：他的話由他說話的那個對話（總監）讀和記錄。"
            "把那則訊息和要做的指令回報總監，由總監記錄並執行")


def transcript_of(session):
    """copy_of(session) for the base tools; None for a worker that runs tools/consent.py to record something (not_his)."""
    if pathlib.Path(sys.argv[0] or ".").name == "consent.py" and RECORDS & set(sys.argv[1:2]) and not_his():
        print(f"CONSENT: {not_his()}", file=sys.stderr)
        return None
    return copy_of(session)


def all_of(dsh, log):
    """Every event of the log. A part in the middle that cannot be read may be where he said stop: then nothing of the log counts.
    A last frame that is cut off is a log DSH is still writing."""
    notes = []
    yield from dsh.iter_events(log, notes)
    lost = next((note for note in notes if note.endswith("skipped")), None)
    if lost:
        raise dsh.DecodeError(f"a part of the log cannot be read: {lost}")


def copy_of(session):
    """The copy of the conversation DSH keeps under this id, made now from its log; None when there is no such log or it
    cannot be read (why_not() has the reason): the base then says the conversation cannot be read, never yes."""
    if not isinstance(session, str) or not re.fullmatch(r"[\w-]+", session):
        return None
    dsh, root = kept("dsh_session"), None
    try:
        root = dsh.default_sessions_root()
        logs = sorted(root.glob(f"*/{session}/session.v*.jsonl.zstd")) if root.is_dir() else []
        if not logs:
            _WHY[session] = "DSH 的紀錄裡沒有這個對話"
            return None
        copy = export(session, all_of(dsh, logs[-1]))
        _WHY.pop(session, None)
        return copy
    except Exception as error:  # noqa: BLE001 - whatever it was, the words cannot be read
        why = f"{type(error).__name__}: {' '.join(str(error).split())[:200]}"
        _WHY[session] = why
        print(f"~ WARN DSH_CHAT_UNREADABLE {session}: {why}", file=sys.stderr)
        return None


def why_not(session):
    """6.0.0+ds.13 (KI-405): the reason of the last transcript_of(session) that gave None, for the tool that asked."""
    if not isinstance(session, str) or not re.fullmatch(r"[\w-]+", session):
        return "這不是 DSH 的對話編號"
    return _WHY.get(session, "")


def this_session(cwd):
    """(id, why): the root session of the project CWD is in whose log was written last. why: what stood in the way."""
    dsh = kept("dsh_session")
    try:
        refs = sorted(dsh.list_session_files(), key=lambda ref: -ref.mtime)[:LOOK_AT]
        heads = dsh.decode_headers([ref.path for ref in refs]) if refs else {}
    except dsh.DshError as error:
        return None, str(error)
    common = base().git_folder(cwd)
    homes = [cwd] + ([str(common.parent)] if common else [])
    roots = []
    for ref in refs:
        head, _ = heads.get(str(ref.path), (None, []))
        depth = head.get("delegationDepth") if isinstance(head, dict) else None
        if isinstance(head, dict) and head.get("origin") != "subagent" and not (isinstance(depth, int) and depth > 0):
            roots.append((ref.session_id, head.get("cwd")))
    for fits in (lambda at: any(dsh.path_is_under(at, home) for home in homes),  # opened in this project
                 lambda at: any(dsh.path_is_under(home, at) for home in homes)):  # or in a folder above it
        found = next((session for session, at in roots if fits(at)), None)
        if found:
            return found, ""
    return None, f"the newest {len(refs)} DSH logs hold no root session of this project; name it with --session ID"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = list(sys.argv[1:] if argv is None else argv)
    own = argv[:argv.index("--")] if "--" in argv else argv
    if not own or any(word in ("-h", "--help") for word in own):
        print(__doc__)
        return 0
    why = not_his() if own[0] in RECORDS else ""
    if why:
        print(f"CONSENT: REFUSED {why}")
        return 1
    if not any(word.split("=")[0] in ("--session", "--transcript") for word in own):
        cwd = own[own.index("--cwd") + 1] if "--cwd" in own[:-1] else os.getcwd()
        session, why = (caller(), "") if caller() else this_session(cwd)
        if not session:
            print(f"CONSENT: REFUSED {why}")
            return 1
        print(f"  對話 {session}")
        argv = [argv[0], "--session", session, *argv[1:]]
    return kept("consent").main(argv)


if __name__ == "__main__":
    sys.exit(main())
