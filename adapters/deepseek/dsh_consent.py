r"""The user's words in a DeepSeek Harness (DSH) conversation, for the base tools (6.0.0+ds.13, KI-372, KI-375).

DSH keeps a conversation as compressed session logs in its own event format, so the base tools cannot read it. This file
is the "consent_reader" of VARIANT.json: it writes a plain copy of the conversation, one JSON object a line in the shape
the base already reads, and the base does the rest. What the words mean is read by the Director; nothing here judges it.

  transcript_of(session)      the copy of that conversation, made again from the DSH log each time; None when DSH has none
  why_not(session)            why the last transcript_of(session) gave None, "" after one that worked (6.0.0+ds.13)
  spoken(entry)               the base rule (tools/consent.py), unchanged: the copy has its shape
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
  python -I -X utf8 adapters/deepseek/dsh_consent.py read --upto ID --verdict 仍有效|改了|取消
  python -I -X utf8 adapters/deepseek/dsh_consent.py done GRANT-ID | status
The conversation is --session ID, else DW_SESSION_ID, else the root session of this project whose log was written last. A
wrong guess gives nothing away: a message id that is not in that conversation is refused.
The user does nothing in any of this.

A delete (`grant ... -- rm a.txt b.txt`) counts when three facts hold; whether his answer was a yes is the Director's to read:
every file or folder stands by name in the message he answered (--context: the Director's own list) or in his own words, and
nothing more goes than that; his answer came after the list; what he said later has been read. A pattern is what it matches,
a folder what is in it: something new in there was not on the list.
"""
import fnmatch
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

HERE = pathlib.Path(__file__).resolve().parent
ENV_DIR = "DW_DSH_CHAT_DIR"
ENV_SESSION = "DW_SESSION_ID"
QUESTION_TOOL = "ask_user_question"
TOOL_NAMES = {"pwsh": "PowerShell", "powershell": "PowerShell", "bash": "Bash", "sh": "Bash", "zsh": "Bash", "write": "Write",
              "edit": "Edit", "read": "Read", "grep": "Grep", "glob": "Glob", QUESTION_TOOL: "AskUserQuestion"}
OUTPUT_KEPT = 16_000  # characters of one tool result in the copy: its start and its end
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
        if name == "consent":  # the base knows the git actions; a delete is described here
            _KEPT[name]._own_resolve, _KEPT[name].resolve = _KEPT[name].resolve, action_of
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


# ---- what a delete takes ----

def delete_rule():
    """The base's rule for a delete in a shell."""
    return next(r for r in guard_data()["rules"] if r.get("category") == "delete"
                and any(m["kind"] == "shell" for m in kept("hook_guard").as_list(r["match"])))


def deletes(commands, cwd):
    """The delete commands among these (name, words)."""
    hook = kept("hook_guard")
    return [(name, rest) for name, rest in commands
            if any(hook.shell_match(m, name, rest, cwd, "") for m in hook.as_list(delete_rule()["match"]) if m["kind"] == "shell")]


def guard_data():
    if "guard_data" not in _KEPT:
        path = HERE.parent.parent / "tools" / "guard_rules.json"
        _KEPT["guard_data"] = json.loads(path.read_text(encoding="utf-8-sig"))
    return _KEPT["guard_data"]


def inside(path):
    """A mark of what a path is now: for a folder the names in it, so something new in there is seen."""
    if not os.path.isdir(path) or os.path.islink(path):
        return "file"
    names = sorted(os.path.relpath(os.path.join(top, name), path) for top, _, files in os.walk(path) for name in files)
    return "folder " + hashlib.sha256("\n".join(names).encode("utf-8", "replace")).hexdigest()[:16]


def matches(pattern):
    """The paths a shell pattern names, hidden ones too: glob.glob(include_hidden=) needs 3.11."""
    folder, last = os.path.split(pattern)
    folders = matches(folder) if re.search(r"[*?\[]", folder) else [folder]
    if not last:  # "old*/": the folders only
        return [os.path.join(one, last) for one in folders if os.path.isdir(one)]
    if not re.search(r"[*?\[]", last):
        return [os.path.join(one, last) for one in folders if os.path.lexists(os.path.join(one, last))]
    found = []
    for one in folders:
        try:
            found += [os.path.join(one, name) for name in sorted(fnmatch.filter(os.listdir(one or "."), last))]
        except OSError:
            continue
    return found


def delete_action(commands, cwd, text):
    """The delete of a line as consent.py records and compares it, None when it deletes nothing; NoConsent when the line does
    not say what goes."""
    hook, no = kept("hook_guard"), kept("consent").NoConsent
    taken = deletes(commands, cwd)
    if not taken:
        return None
    unseen = no("這一行看不出要刪哪些：把每個檔案或資料夾的名字直接寫出來（不要用變數、管線、find），再記錄或再查一次")
    folder = hook.delete_folder(commands, cwd)
    if folder is None:
        raise unseen
    names, called = {}, {}
    top = hook.git_text(folder, "rev-parse", "--show-toplevel")
    for name, rest in taken:
        plain = [w for w in rest if w.lower() not in ("-path", "-literalpath")]  # the value after them is a name
        found = hook.delete_targets(guard_data(), [(name, plain)], folder, "")
        if name == "find" or not found:
            raise unseen
        for word, _ in found:
            for one in [word] if "," not in word or os.path.lexists(os.path.join(folder, word)) else word.split(","):
                if re.search(r"[$%`(){}@;&|<>]", one) or not one.strip():
                    raise unseen
                full = os.path.join(folder, one)
                for item in (matches(full) if re.search(r"[*?\[]", one) else []) or [full]:
                    names[hook.rule_path(item, None)] = item
    for key, path in names.items():
        path = os.path.normpath(path)
        forms = [path.replace("\\", "/")]
        for start in filter(None, (folder, str(cwd), top)):
            near = os.path.relpath(path, start).replace("\\", "/") if os.path.splitdrive(path)[0].lower() == os.path.splitdrive(start)[0].lower() else ""
            forms += [near] if near and not near.startswith("..") and near != "." else []
        called[key] = list(dict.fromkeys(form + end for form in forms for end in ("", "/")))
    return {"kind": "delete", "gone": True, "hard": False, "folder": str(folder), "repo": hook.common_dir(folder), "remote": None,
            "url": None, "names": sorted(names), "called": called, "at": {key: inside(path) for key, path in names.items()},
            "text": " ".join(text.split())}


def action_of(words, cwd):
    """The action of the words after `--`: a delete, else what the base makes of it (a push, a branch, a worktree)."""
    hook = kept("hook_guard")
    line = " ".join(shlex.quote(str(w)) for w in words)
    try:
        found = delete_action(list(hook.simple_commands(line, "bash")), cwd, " ".join(map(str, words)))
    except hook.GitSilent as error:
        raise kept("consent").NoConsent(f"git 沒有回答，所以還沒記錄：再跑一次同一行。{error}") from None
    return found or kept("consent")._own_resolve(words, cwd)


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
    """The lines of the copy, one or more for each event that carries a message, a tool call or a result."""
    header = dsh.session_header(events)
    depth = header.get("delegationDepth")
    root = not (header.get("origin") == "subagent" or isinstance(depth, int) and depth > 0)
    calls = {}
    for event in events:
        kind, data = event.get("type"), event.get("data") if isinstance(event.get("data"), dict) else {}
        when = {"timestamp": dsh.iso_from_ms(event.get("time"))}
        if kind == "user/message":
            source = data.get("source") if isinstance(data.get("source"), dict) else {}
            text = text_of(data["content"] if "content" in data else (data.get("message") or {}).get("content"))
            if not text.strip():
                continue
            if source.get("kind") != "user":  # a plug-in, a reminder, a settled subagent
                yield {"type": "system", "uuid": ident(data.get("id")), **when, "message": {"role": "system", "content": text}}
            elif root and isinstance(source.get("rpcId"), str) and source["rpcId"]:
                yield {"type": "user", "uuid": ident(data.get("id")), **when, "origin": {"kind": "human"},
                       "message": {"role": "user", "content": text}}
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
            calls[call] = (asked, given)
            yield {"type": "assistant", "uuid": ident(f"{call}:call"), **when, "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": str(call), "name": TOOL_NAMES.get(name.lower(), name),
                 "input": card_of(given) if asked else given}]}}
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
    line = {"type": "user", "uuid": ident(f"{call}:result"), **when, "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": str(call), "content": text, "is_error": failed}]}}
    said = answers_of(given, text) if asked and root and not failed else {}
    line["toolUseResult"] = {"answers": said, "questions": card_of(given).get("questions")} if said else {"isError": failed}
    if said:
        line.update(origin={"kind": "human"}, sourceToolAssistantUUID=ident(f"{call}:call"))
    return line


def stamp_of(body):
    """Which copy was masked by which secret_mask.py."""
    return hashlib.sha256(pathlib.Path(kept("secret_mask").__file__).read_bytes() + body).hexdigest()


def masked_before(path):
    """The lines of the last copy, or [] when it is not the one this secret_mask.py masked."""
    try:
        body, stamp = path.read_bytes(), path.with_suffix(".mask").read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return []
    return body.split(b"\n") if stamp == stamp_of(body) else []


def lines_of(entries, old):
    """The lines of the copy. A line of the last copy is never believed: it only spares the masking when it is, letter for
    letter, what the log says now (then masking changed nothing in it)."""
    masks, audit = kept("secret_mask"), kept("audit_log")
    for number, entry in enumerate(entries):
        entry = audit.encodable(entry)
        line = json.dumps(entry, ensure_ascii=False).encode("utf-8")
        if number >= len(old) or old[number] != line:
            line = json.dumps(masks.mask_tree(entry), ensure_ascii=False).encode("utf-8")
        yield line + b"\n"


def put(path, body):
    """Write a file of the copy in one step; nothing to do when it holds that already."""
    for attempt in range(5):  # Windows refuses to replace a file another process is reading
        if path.is_file() and path.read_bytes() == body:
            return path
        temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        try:
            temp.write_bytes(body)
            os.replace(temp, path)
            return path
        except PermissionError:
            temp.unlink(missing_ok=True)
            if attempt == 4:
                raise
            time.sleep(0.2)
    return path


def export(session, events):
    """Write the copy of one conversation; its path. OSError when it cannot be written."""
    if not re.fullmatch(r"[\w-]+", str(session)):
        raise ValueError(f"not a session id: {session!r}")
    folder = chat_dir()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder.resolve() / f"{session}.jsonl"
    body = b"".join(lines_of(entries_of(events, kept("dsh_session")), masked_before(path)))
    put(path, body)
    try:
        put(path.with_suffix(".mask"), stamp_of(body).encode("ascii"))
    except OSError:
        pass  # the next copy masks every line again
    return path


def transcript_of(session):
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
        events, _ = dsh.read_events(logs[-1])
        copy = export(session, events)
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
    if not any(word.split("=")[0] in ("--session", "--transcript") for word in own):
        cwd = own[own.index("--cwd") + 1] if "--cwd" in own[:-1] else os.getcwd()
        session, why = (os.environ.get(ENV_SESSION, "").strip(), "") if os.environ.get(ENV_SESSION, "").strip() else this_session(cwd)
        if not session:
            print(f"CONSENT: REFUSED {why}")
            return 1
        print(f"  對話 {session}")
        argv = [argv[0], "--session", session, *argv[1:]]
    return kept("consent").main(argv)


if __name__ == "__main__":
    sys.exit(main())
