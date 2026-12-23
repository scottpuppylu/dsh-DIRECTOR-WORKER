r"""Shared library of dsh-DIRECTOR-WORKER (dshdw), DIRECTOR-WORK on DeepSeek Harness (DSH): read DSH session data.

No side effects on import: nothing is printed, written or listed until a function is called.

DSH keeps two things per session (both under the DSH home, default %USERPROFILE%\.dsh, override DSH_HOME):

  1. a plain-JSON projection cache
       storages/session_projcache/sessions/<session-id>.json
     One file per session. Verified shape (DSH desktop 0.2.2, projection version 7):
       record.identity            {formatVersion, createdAt(ms), cwd, isSeeded, inheritedEventCount}
       record.rows.tokenUsage.val {totals:{uncachedInputTokens, outputTokens, cacheReadTokens, cacheWriteTokens},
                                   last:{turn, step, buckets:{... the same four ...}}}
       record.rows.contextPressure.val {surfaceTokens, contextWindow, pressureTokens, sampledSurfaceTokens}
       record.rows.sessionStats.val    {turns, steps, llmMs, toolMs, ..., lastTurn, openStep, pendingCalls}
       record.rows.modelSelection.val  {lastUsed:{provider, model, reasoningEffort}, pending}
       record.rows.sandboxMode.val, approvalState.val {policy, turnOpen}, agentPreset.val, title.val,
       record.rows.permissions.val {preset, sandbox, approval, seeded}
       record.rows.subagentCatalog.val {head:{values:[{version, childId, childCreatedAt, mode, label, name}]}}
       record.rows.subagent.val {identity:{mode, label, seq}}     (only in subagent sessions)
       record.rows.agentTeam.val {id, tasks:[{id, ..., ownerId, ownerName}], ...}
     Pure Python: dsh_usage.py reads this first and needs no Node.

  2. the append-only event log
       sessions/--<normalised cwd>--/<session-id>/session.v4.jsonl.zstd
     A concatenation of independently compressed zstd frames; the concatenated payload is newline-delimited
     JSON events (session header, assistant/message with usage, tool/call, tool/ptc-dispatch, tool/result, ...).
     Python 3.12 has no zstd module, so Node 22+ (zlib.zstdDecompressSync) is required for this source.
     dsh_audit.py needs it; dsh_usage.py uses it only as a fallback for fields the cache lacks.

Session identity, verified against real DSH sessions: a root (human) session has an id of the form
"session-<uuid>" and its projection cache has no subagent identity; a subagent session has a bare "<uuid>" id and a
subagent identity row. The parent root's subagentCatalog names its children (childId -> name, e.g. "tools-port").
The root agent is called "lead" (adapters/deepseek/DSH_OPERATIONS.md, first section); a root session
may also be marked by ".sessions/delegationDepth" 0 in the event-log header.

Node is found as: env DSH_NODE, else <DSH_HOME>/dsh-runtimes/*/dependencies/node/bin/node.exe (or .../node), else
"node"/"node.exe" on PATH. Set DSH_NODE to override. All paths are handled with pathlib so Windows backslashes work.

Errors are clean exceptions: DshError (base), NodeMissing (no Node to decode zstd), DecodeError (file/frame cannot be
decoded), SessionNotFound. Callers print the message and choose their own exit code.
"""
import datetime
import glob
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback

VERSION = 1
SESSION_FILE = "session.v4.jsonl.zstd"
FRAME_MAGIC = b"\x28\xb5\x2f\xfd"
PROJECTION_VERSION = 7
PROJECTION_LIMIT = 64_000_000  # bytes of one cache file; a longer one is named, not read
ROOT_PREFIX = "session-"
ROOT_AGENT = "lead"

_DECODER = r"""
const fs = require('fs'), zlib = require('zlib');
const MAGIC = Buffer.from([0x28, 0xb5, 0x2f, 0xfd]);
// Where the zstd frame at the start of BUF ends, read from its own block sizes (RFC 8878 3.1.1): 0 when BUF does not hold all of
// it yet, -1 when it is no such frame. Many Node versions (22.22.2 and 24.14.1 were tried) decode a cut frame without an error and
// give what they have, so "it decompressed" does not say that a frame is whole.
function frameEnd(buf) {
  if (buf.length < 5) return 0;
  if (!buf.subarray(0, 4).equals(MAGIC)) return -1;
  const how = buf[4], single = how >> 5 & 1;
  let at = 5 + (single ? 0 : 1) + [0, 1, 2, 4][how & 3] + [single, 2, 4, 8][how >> 6];
  for (;;) {
    if (buf.length < at + 3) return 0;
    const head = buf.readUIntLE(at, 3), type = head >> 1 & 3;
    if (type === 3) return -1;
    at += 3 + (type === 1 ? 1 : head >> 3);
    if (head & 1) break;
  }
  at += how & 4 ? 4 : 0;
  return buf.length < at ? 0 : at;
}
const PIECE = 4 * 1024 * 1024;
function put(data) {
  let at = 0;
  while (at < data.length) {
    try { at += fs.writeSync(1, data, at, data.length - at); }
    catch (e) { if (e.code !== 'EAGAIN') throw e; Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 5); }
  }
}
// 6.0.0+ds.13 (KI-427): the log is read a piece at a time and each frame goes out as soon as it is decoded; a log is never held whole.
// A frame ends where its own block sizes say: the magic bytes inside a frame are no border.
function decode(f) {
  const fd = fs.openSync(f, 'r');
  try {
    let buf = Buffer.alloc(0), eof = false;
    const more = () => {
      if (eof) return false;
      const next = Buffer.allocUnsafe(Math.max(PIECE, buf.length));
      const n = fs.readSync(fd, next, 0, next.length, null);
      if (n <= 0) { eof = true; return false; }
      buf = Buffer.concat([buf, next.subarray(0, n)]);
      return true;
    };
    let first = -1;
    while ((first = buf.indexOf(MAGIC)) < 0 && more()) { /* until the first frame */ }
    if (first < 0) return ['no zstd frame found'];
    buf = buf.subarray(first);
    const notes = [];
    while (buf.length) {
      let end = frameEnd(buf);
      if (end === 0) {
        if (more()) continue;
        return [...notes, 'last frame not decoded (it is cut off); the session may still be being written'];
      }
      if (end > 0) {
        let out = null;
        try { out = zlib.zstdDecompressSync(buf.subarray(0, end)); }
        catch (e) { notes.push('a frame not decoded (' + String(e && e.message || e) + '); skipped'); }
        if (out) put(out);
      } else {
        while ((end = buf.indexOf(MAGIC, 1)) < 0 && more()) { /* until the next frame */ }
        notes.push('bytes that are no zstd frame; skipped');
        if (end < 0) return notes;
      }
      buf = buf.subarray(end);
    }
    return notes;
  } finally {
    fs.closeSync(fd);
  }
}
const HEADER_PREFIX_BYTES = 8192;
function readPrefix(f, maxBytes) {
  const fd = fs.openSync(f, 'r');
  try {
    const tmp = Buffer.allocUnsafe(maxBytes);
    let total = 0;
    while (total < maxBytes) {
      const n = fs.readSync(fd, tmp, total, maxBytes - total, total);
      if (n <= 0) break;
      total += n;
    }
    return tmp.subarray(0, total);
  } finally {
    fs.closeSync(fd);
  }
}
function extractHeader(buf) {
  let start = buf.indexOf(MAGIC), text = '';
  if (start < 0) return { ok: false, line: null, incomplete: false, warnings: ['no zstd frame found'] };
  while (text.indexOf('\n') < 0 && start < buf.length) {
    const rest = buf.subarray(start), end = frameEnd(rest);
    try { if (end > 0) text += zlib.zstdDecompressSync(rest.subarray(0, end)).toString('utf8'); } catch (e) { return { ok: false, line: null, incomplete: false, warnings: ['first frame not decoded'] }; }
    if (end <= 0) return { ok: false, line: null, incomplete: end === 0, warnings: ['last frame not decoded'] };
    start += end;
  }
  const nl = text.indexOf('\n');
  const line = (nl >= 0 ? text.slice(0, nl) : text).replace(/^\uFEFF/, '').trim();
  return { ok: Boolean(line), line: line || null, incomplete: nl < 0, warnings: [] };
}
const mode = process.argv[1];
let files = [];
try { files = JSON.parse(fs.readFileSync(0, 'utf8') || '[]'); } catch (e) { files = []; }
if (mode === 'header') {
  for (const f of files) {
    const out = { path: f, ok: false, line: null, warnings: [] };
    try {
      for (let size = HEADER_PREFIX_BYTES; ; size *= 8) {
        const head = readPrefix(f, size), got = extractHeader(head);
        out.ok = got.ok;
        out.line = got.line;
        out.warnings = got.warnings;
        if (got.ok && !got.incomplete || head.length < size) break;
      }
    } catch (e) {
      out.ok = false;
      out.line = null;
      out.warnings = ['cannot read: ' + String(e && e.message || e)];
    }
    process.stdout.write(JSON.stringify(out) + '\n');
  }
} else {
  for (const f of files) {
    let note = null;
    try { note = { path: f, warnings: decode(f) }; }
    catch (e) { note = { path: f, error: 'cannot read: ' + String(e && e.message || e) }; }
    process.stderr.write(JSON.stringify(note) + '\n');
  }
}
"""


class DshError(Exception):
    """Base: the library cannot give the caller what it asked for."""


class NodeMissing(DshError):
    """No Node.js executable is available, so zstd session logs cannot be decoded."""


class DecodeError(DshError):
    """A session log or projection file cannot be decoded."""


class SessionNotFound(DshError):
    """A requested session id / prefix does not match any session file."""


# ---------------------------------------------------------------- paths and Node


def dsh_home():
    r"""The DSH home: env DSH_HOME, else %USERPROFILE%\.dsh (or ~/.dsh)."""
    value = os.environ.get("DSH_HOME")
    return pathlib.Path(value).expanduser() if value else pathlib.Path.home() / ".dsh"


def default_sessions_root():
    """The sessions root: env DSH_SESSIONS_ROOT, else <DSH_HOME>/sessions."""
    value = os.environ.get("DSH_SESSIONS_ROOT")
    return pathlib.Path(value).expanduser() if value else dsh_home() / "sessions"


def default_projcache_root():
    """The projection cache root: env DSH_PROJCACHE_ROOT, else <DSH_HOME>/storages/session_projcache/sessions."""
    value = os.environ.get("DSH_PROJCACHE_ROOT")
    return pathlib.Path(value).expanduser() if value else dsh_home() / "storages" / "session_projcache" / "sessions"


MIN_NODE_MAJOR = 22
_NODE_PROBE_CACHE = {}


def _parse_node_semver(text):
    match = re.match(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", (text or "").strip())
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2) or 0), int(match.group(3) or 0))


def probe_node(exe):
    """Check that EXE is runnable Node >= 22 with zlib.zstdDecompressSync."""
    path = pathlib.Path(exe)
    try:
        st = path.stat()
        key = (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return {"path": str(path), "version": None, "major": None, "has_zstd": False,
                "ok": False, "reason": "executable not found"}
    if key in _NODE_PROBE_CACHE:
        return dict(_NODE_PROBE_CACHE[key])
    script = "process.versions.node + '|' + (typeof require('zlib').zstdDecompressSync === 'function')"
    info = {"path": str(path), "version": None, "major": None, "has_zstd": False, "ok": False, "reason": ""}
    try:
        done = subprocess.run([str(path), "-p", script], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120)  # a full machine needs over 20 s
    except (OSError, subprocess.SubprocessError) as error:
        info["reason"] = f"failed to run: {error}"
        _NODE_PROBE_CACHE[key] = info
        return dict(info)
    if done.returncode != 0:
        detail = _short(done.stderr or done.stdout) or f"exit {done.returncode}"
        info["reason"] = f"probe exited {done.returncode}: {detail}"
        _NODE_PROBE_CACHE[key] = info
        return dict(info)
    out = (done.stdout or "").strip()
    ver_str, _, zstd_str = out.partition("|")
    parsed = _parse_node_semver(ver_str)
    if parsed is None or not zstd_str:
        info["reason"] = f"unexpected probe output: {_short(out)}"
        _NODE_PROBE_CACHE[key] = info
        return dict(info)
    major = parsed[0]
    has_zstd = zstd_str.strip().lower() == "true"
    info["version"] = f"v{ver_str.strip().lstrip('v')}"
    info["major"] = major
    info["has_zstd"] = has_zstd
    if major < MIN_NODE_MAJOR:
        info["reason"] = f"Node {info['version']} is below minimum required Node {MIN_NODE_MAJOR}+"
    elif not has_zstd:
        info["reason"] = f"Node {info['version']} lacks zlib.zstdDecompressSync"
    else:
        info["ok"] = True
    _NODE_PROBE_CACHE[key] = info
    return dict(info)


def find_node_info():
    """Return probe dict for the first usable Node 22+ executable, or first rejected/missing diagnostic."""
    override = (os.environ.get("DSH_NODE") or "").strip()
    if override:
        found = _node_candidate(pathlib.Path(override))
        if not found and os.sep not in override and "/" not in override:
            which = shutil.which(override)
            if which:
                found = pathlib.Path(which)
        if not found:
            return {"path": override, "version": None, "major": None, "has_zstd": False,
                    "ok": False, "reason": f"DSH_NODE does not point to a file: {override}"}
        return probe_node(found)
    candidates = []
    seen = set()

    def add(path):
        resolved = _node_candidate(pathlib.Path(path))
        if not resolved:
            return
        norm = os.path.normcase(os.path.abspath(str(resolved)))
        if norm not in seen:
            seen.add(norm)
            candidates.append(resolved)

    pattern = str(dsh_home() / "dsh-runtimes" / "*" / "dependencies" / "node" / "bin")
    for bindir in sorted(glob.glob(pattern), reverse=True):
        add(pathlib.Path(bindir))
    for name in ("node", "node.exe"):
        which = shutil.which(name)
        if which:
            add(which)
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        if folder:
            add(pathlib.Path(folder))
    rejected = None
    for cand in candidates:
        info = probe_node(cand)
        if info["ok"]:
            return info
        if rejected is None:
            rejected = info
    if rejected is not None:
        return rejected
    return {"path": None, "version": None, "major": None, "has_zstd": False,
            "ok": False, "reason": f"no Node {MIN_NODE_MAJOR}+ executable found"}


def find_node():
    """Path to a Node executable that is Node >= 22 and has zlib.zstdDecompressSync, or None.

    Looked up in this order: env DSH_NODE (an executable or a folder holding one), DSH_HOME/dsh-runtimes/*/
    dependencies/node/bin/node.exe (and .../node), then "node"/"node.exe" on PATH.
    """
    info = find_node_info()
    return info["path"] if info and info.get("ok") else None


def _node_candidate(path):
    """PATH as a Node executable: the file itself, or node.exe/node inside a folder."""
    if path.is_file():
        return path
    if path.is_dir():
        for name in ("node.exe", "node"):
            inner = path / name
            if inner.is_file():
                return inner
    return None


def require_node():
    """The Node executable, or NodeMissing with the places that were tried or why it failed."""
    info = find_node_info()
    if info and info.get("ok"):
        return info["path"]
    if info and info.get("path"):
        raise NodeMissing(f"Node executable {info['path']} cannot decode zstd session logs ({info.get('reason')}); "
                          f"set DSH_NODE to a Node {MIN_NODE_MAJOR}+ executable or install the DSH runtime under "
                          f"{dsh_home() / 'dsh-runtimes'} "
                          "(dsh_usage.py can still read the plain-JSON projection cache)")
    raise NodeMissing(f"no Node {MIN_NODE_MAJOR}+ found to decode zstd session logs; set DSH_NODE to a Node 22+ executable "
                      f"or install the DSH runtime under {dsh_home() / 'dsh-runtimes'} "
                      "(dsh_usage.py can still read the plain-JSON projection cache)")


def _run_node(mode, paths, timeout=300):
    node = require_node()
    command = [node, "-e", _DECODER, mode]
    payload = json.dumps([str(p) for p in paths]).encode("utf-8")
    try:
        done = subprocess.run(command, input=payload, capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as error:
        raise DecodeError(f"node failed to run ({node}): {error}") from error
    stdout = done.stdout.decode("utf-8", "replace")
    stderr = done.stderr.decode("utf-8", "replace")
    if done.returncode != 0:
        raise DecodeError(f"node decoder exited {done.returncode}: {_short(stderr)}")
    return stdout, stderr


def _short(text, limit=400):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit] + "..."


# ---------------------------------------------------------------- session log decoding


class DecodeResult:
    """Decoded payload text plus non-fatal warnings."""

    def __init__(self, text, warnings=None):
        self.text = text
        self.warnings = list(warnings or [])

    def __repr__(self):
        return f"DecodeResult(text={len(self.text)} chars, warnings={len(self.warnings)})"


def raw_lines(path, warnings, timeout=300):
    """6.0.0+ds.13 (KI-427): each decoded line (bytes) of one .jsonl.zstd session log, in file order, while Node decodes it: neither
    side holds the log whole. What went wrong and is not fatal is added to the list WARNINGS when the last line was given.

    Raises NodeMissing when no Node exists and DecodeError when no frame can be decoded."""
    path = pathlib.Path(path)
    if not path.is_file():
        raise DecodeError(f"no such session log: {path}")
    node, late, some = require_node(), [], False
    with tempfile.TemporaryFile() as said:
        try:
            run = subprocess.Popen([node, "-e", _DECODER, "all"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=said)
        except OSError as error:
            raise DecodeError(f"node failed to run ({node}): {error}") from error
        watch = threading.Timer(timeout, lambda: (late.append(True), run.kill()))
        watch.daemon = True
        watch.start()
        try:
            try:
                run.stdin.write(json.dumps([str(path)]).encode("utf-8"))
                run.stdin.close()
            except OSError:
                pass  # it ended at once: its exit code says so below
            for line in run.stdout:
                some = True
                yield line
            run.wait()
        finally:
            watch.cancel()
            if run.poll() is None:  # the one who asked had enough
                run.kill()
                run.wait()
            run.stdout.close()
        if late:
            raise DecodeError(f"node failed to run ({node}): timed out after {timeout} seconds")
        said.seek(0)
        stderr = said.read(1_000_000).decode("utf-8", "replace")
    if run.returncode != 0:
        raise DecodeError(f"node decoder exited {run.returncode}: {_short(stderr)}")
    noted = []
    for line in filter(None, map(str.strip, stderr.splitlines())):
        try:
            note = json.loads(line)
        except ValueError:
            noted.append(_short(line))
            continue
        noted += [str(warning) for warning in note.get("warnings") or []] + ([str(note["error"])] if note.get("error") else [])
    if not some and noted:
        raise DecodeError(f"{path}: {noted[-1]}")
    warnings += noted


def decode_session(path, timeout=300):
    """Decoded text of one .jsonl.zstd session log (DecodeResult), sorted by file order: the whole text at once, so for a small log.
    raw_lines / iter_events give it piece by piece. Raises what raw_lines raises."""
    warnings = []
    text = b"".join(raw_lines(path, warnings, timeout)).decode("utf-8", "replace")
    return DecodeResult(text, warnings)


def decode_headers(paths, timeout=300):
    """{path: (header dict or None, warnings list)} for many logs in ONE Node process (fast enumeration).

    A header is the first JSON event of the log ({"type": "session", ...})."""
    paths = [pathlib.Path(p) for p in paths]
    result = {str(p): (None, []) for p in paths}
    if not paths:
        return result
    stdout, stderr = _run_node("header", paths, timeout=timeout)
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            note = json.loads(line)
        except ValueError:
            continue
        key = str(note.get("path"))
        warnings = [str(w) for w in (note.get("warnings") or [])]
        header = None
        if note.get("ok") and note.get("line"):
            try:
                header = json.loads(note["line"])
            except ValueError:
                warnings.append("first line is not JSON")
        result[key] = (header if isinstance(header, dict) else None, warnings)
    for line in stderr.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            note = json.loads(line)
        except ValueError:
            continue
        key = str(note.get("path"))
        if key in result:
            result[key][1].append(str(note.get("error") or "node decoder warning"))
    return result


def decode_header(path, timeout=300):
    """(header dict or None, warnings) of one log, one Node process."""
    return decode_headers([path], timeout=timeout)[str(pathlib.Path(path))]


def events_of(lines, warnings):
    """Each event dict of the lines of a log (text or UTF-8 bytes), one at a time; a bad line goes into WARNINGS, it is not fatal."""
    for number, line in enumerate(lines, 1):
        line = (line.decode("utf-8", "replace") if isinstance(line, bytes) else line).strip().lstrip("\ufeff")
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            warnings.append(f"line {number}: not JSON; skipped")
            continue
        if not isinstance(event, dict):
            warnings.append(f"line {number}: not a JSON object; skipped")
            continue
        yield event


def parse_jsonl(text):
    """([event dict], [warning]) from newline-delimited JSON text; bad lines are warned about, not fatal."""
    warnings = []
    return list(events_of(text.split("\n"), warnings)), warnings


def file_events(path, warnings):
    """6.0.0+ds.13 (KI-427): each event of a plain JSONL file, read line by line. OSError when it cannot be read."""
    with open(path, "rb") as lines:
        yield from events_of(lines, warnings)


def iter_events(path, warnings, timeout=300):
    """6.0.0+ds.13 (KI-427): each event of one session log, while it is decoded; raises NodeMissing/DecodeError."""
    yield from events_of(raw_lines(path, warnings, timeout), warnings)


def read_events(path, timeout=300):
    """([event dict], [warning]) of one session log; raises NodeMissing/DecodeError. For who needs the events more than once;
    the text of the log is not kept beside them."""
    warnings = []
    return list(iter_events(path, warnings, timeout)), warnings


def file_sha256(path):
    """(sha256, size) of a file, read piece by piece. OSError when it cannot be read."""
    found, size = hashlib.sha256(), 0
    with open(path, "rb") as fh:
        for piece in iter(lambda: fh.read(1 << 20), b""):
            found.update(piece)
            size += len(piece)
    return found.hexdigest(), size


# ---------------------------------------------------------------- session files


class SessionRef:
    """One session log found under the sessions root."""

    def __init__(self, path, project_dir=None):
        self.path = pathlib.Path(path)
        self.project_dir = project_dir
        self.session_id = self.path.parent.name
        try:
            stat = self.path.stat()
        except OSError:
            stat = None
        self.mtime = stat.st_mtime if stat else 0.0
        self.size = stat.st_size if stat else 0

    @property
    def dir_name(self):
        return self.path.parent.name

    def __repr__(self):
        return f"SessionRef({self.session_id}, {self.path})"


def list_session_files(sessions_root=None):
    """[SessionRef] for every session log under SESSIONS_ROOT (one level of project folders).

    Raises DshError when the root is missing so tools can print one clear message."""
    root = pathlib.Path(sessions_root) if sessions_root else default_sessions_root()
    if not root.is_dir():
        raise DshError(f"sessions root not found: {root} (pass --sessions-root, or set DSH_SESSIONS_ROOT)")
    paths = sorted(root.glob("*/*/session.v*.jsonl.zstd"))
    if not paths:
        paths = sorted(root.glob("*/session.v*.jsonl.zstd"))
    if not paths:
        paths = sorted(root.rglob("session.v*.jsonl.zstd"))
    return [SessionRef(path, path.parent.parent.name) for path in paths]


def find_session_files(root=None, session_filters=None):
    """SessionRef list restricted by id / id-prefix / session-dir-name filters (case-insensitive)."""
    sessions = list_session_files(root)
    if session_filters:
        wanted = [w.lower() for w in session_filters if w]
        sessions = [s for s in sessions
                    if any(w in (s.session_id.lower(), s.session_id.lower().removeprefix(ROOT_PREFIX))
                           or (s.session_id.lower().removeprefix(ROOT_PREFIX)).startswith(w)
                           or s.session_id.lower().startswith(w) for w in wanted)]
    return sessions


def read_session_header(session, node=None):
    """(header dict or None, warnings) for one SessionRef (Node required)."""
    return decode_header(session.path)


# ---------------------------------------------------------------- projection cache


class Projection:
    """One projection-cache JSON file (record part) with its read error, if any."""

    def __init__(self, path, session_id, record=None, version=None, error=None, modified=0.0):
        self.path = pathlib.Path(path)
        self.session_id = session_id
        self.record = record if isinstance(record, dict) else None
        self.version = version
        self.error = error
        self.modified = modified

    def row(self, key, default=None):
        """record.rows[key].val (DSH 0.2.2), or the raw row if it has no "val" wrapper."""
        if not self.record:
            return default
        rows = self.record.get("rows")
        if not isinstance(rows, dict):
            return default
        row = rows.get(key)
        if isinstance(row, dict) and "val" in row:
            return row["val"]
        return default if row is None else row

    def identity(self):
        value = self.record.get("identity") if self.record else None
        return value if isinstance(value, dict) else {}

    def __repr__(self):
        return f"Projection({self.session_id}, error={self.error!r})"


def read_projection(path):
    """A Projection read from one cache file; a read/parse error is kept on the object, not raised."""
    path = pathlib.Path(path)
    session_id = path.stem
    try:
        modified = path.stat().st_mtime
    except OSError:
        modified = 0.0
    try:
        with open(path, "rb") as fh:
            body = fh.read(PROJECTION_LIMIT + 1)
    except OSError as error:
        return Projection(path, session_id, error=f"cannot read: {error}", modified=modified)
    if len(body) > PROJECTION_LIMIT:  # 6.0.0+ds.13 (KI-427): said, never cut and never taken as empty
        return Projection(path, session_id, error=f"not read: larger than {PROJECTION_LIMIT // 1_000_000} MB; the event log has the same facts", modified=modified)
    try:
        data = json.loads(body.decode("utf-8-sig"))
    except ValueError as error:
        return Projection(path, session_id, error=f"not JSON: {error}", modified=modified)
    if not isinstance(data, dict):
        return Projection(path, session_id, error="not a JSON object", modified=modified)
    record = data.get("record")
    if not isinstance(record, dict):
        return Projection(path, session_id, error="no record object", version=data.get("version"),
                          modified=modified)
    return Projection(path, session_id, record=record, version=data.get("version"), modified=modified)


def load_projections(cache_root=None, session_ids=None):
    """{session_id: Projection} for every .json under the projection cache root.

    Raises DshError when the root is missing. Files that cannot be read keep an error on their Projection."""
    root = pathlib.Path(cache_root) if cache_root else default_projcache_root()
    if not root.is_dir():
        raise DshError(f"projection cache not found: {root} (pass --cache-root, or set DSH_PROJCACHE_ROOT)")
    out = {}
    for path in sorted(root.glob("*.json")):
        if session_ids is not None and path.stem not in session_ids:
            continue
        projection = read_projection(path)
        out[projection.session_id] = projection
    return out


# ---------------------------------------------------------------- identity, role, agent names


def session_role(session_id, projection=None):
    """("director" | "worker" | "unknown", evidence) for one session.

    worker    the projection has a subagent descriptor (rows.subagent.val.identity)
    director  id starts with "session-" and there is no subagent descriptor (root/human session)
    unknown   neither can be proven from the cache; the caller may fall back to the event-log header
              (delegationDepth 0 = director, >=1 = worker)."""
    if projection is not None and projection.record:
        subagent = projection.row("subagent")
        if isinstance(subagent, dict) and isinstance(subagent.get("identity"), dict) and subagent["identity"]:
            return "worker", "projection:subagent-descriptor"
        catalog = projection.row("subagentCatalog")
        head = ((catalog or {}).get("head") or {}).get("values") if isinstance(catalog, dict) else None
        team = projection.row("agentTeam")
        if session_id.startswith(ROOT_PREFIX):
            return "director", "session-id-prefix"
        if head or (isinstance(team, dict) and team.get("tasks")):
            return "director", "projection:child-catalog"
    if session_id.startswith(ROOT_PREFIX):
        return "director", "session-id-prefix"
    return "unknown", "not-provable-from-cache"


def agent_catalog(projections):
    """{child_session_id: {"name", "label", "parent"}} from every parent projection's subagentCatalog and task owners."""
    catalog = {}
    for parent_id, projection in projections.items():
        if projection is None or not projection.record:
            continue
        value = projection.row("subagentCatalog")
        head = ((value or {}).get("head") or {}).get("values") if isinstance(value, dict) else None
        for entry in head or []:
            if not isinstance(entry, dict):
                continue
            child = entry.get("childId")
            if isinstance(child, str) and child and child not in catalog:
                catalog[child] = {"name": _text(entry.get("name")), "label": _text(entry.get("label")),
                                  "parent": parent_id}
        team = projection.row("agentTeam")
        tasks = team.get("tasks") if isinstance(team, dict) else None
        for task in tasks or []:
            if not isinstance(task, dict):
                continue
            owner, name = task.get("ownerId"), _text(task.get("ownerName"))
            if isinstance(owner, str) and owner and name and owner not in catalog:
                catalog[owner] = {"name": name, "label": None, "parent": parent_id}
    return catalog


def _text(value):
    return value if isinstance(value, str) and value else None


def session_agent(session_id, role, catalog, projection=None):
    """(agent name, source) — the root is "lead" by convention, a subagent is named by its parent's catalog."""
    entry = catalog.get(session_id)
    if entry and entry.get("name"):
        return entry["name"], "parent-catalog"
    if role == "director":
        return ROOT_AGENT, "convention:root-is-lead"
    if projection is not None:
        subagent = projection.row("subagent")
        label = ((subagent or {}).get("identity") or {}).get("label") if isinstance(subagent, dict) else None
        if isinstance(label, str) and label:
            return None, "label-only:" + label
    return None, "unknown"


# ---------------------------------------------------------------- small shared helpers


def norm_path(value):
    """Absolute, normcase path text for comparing paths on Windows. 5.0.1 (KI-279): realpath, so a Windows short
    name (the CI runner's RUNNER~1) and its long name give the same text; abspath kept the short one."""
    try:
        text = os.path.expanduser(os.fspath(value))
        text = os.path.realpath(text)
    except (OSError, ValueError):
        text = str(value)
    return os.path.normcase(text)


def path_is_under(path, root):
    """Whether PATH is ROOT or lies below it (normcase, absolute)."""
    if not path or not root:
        return False
    target, base = norm_path(path), norm_path(root)
    return target == base or target.startswith(base.rstrip(os.sep) + os.sep)


def iso_from_ms(milliseconds):
    """"2026-11-12T23:11:05.088+08:00" (local offset) from epoch milliseconds; None when not a number."""
    if not isinstance(milliseconds, (int, float)) or isinstance(milliseconds, bool):
        return None
    return datetime.datetime.fromtimestamp(milliseconds / 1000.0).astimezone().isoformat(timespec="milliseconds")


_BASE_RUNTIME = []


def base_runtime():
    """The base tools/_runtime.py (two folders up), loaded once."""
    if not _BASE_RUNTIME:
        path = pathlib.Path(__file__).resolve().parent.parent.parent / "tools" / "_runtime.py"
        spec = importlib.util.spec_from_file_location("dsh_session_base_runtime", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _BASE_RUNTIME.append(module)
    return _BASE_RUNTIME[0]


def parse_iso_local(text):
    """An aware datetime from ISO 8601 text, or None: the base tools/_runtime.parse_iso with local=True (5.0.0 C2W,
    BASE_PULLBACK_B2: the adapter's own copy went into the base). Z is UTC; a fraction of any length is read on Python
    3.9 too (KI-100); a time without a zone is LOCAL time (what a person types for --wake-at and what this adapter has
    always meant), not UTC."""
    return base_runtime().parse_iso(text, local=True)


def parse_day(text, end=False):
    """Aware local datetime for a YYYY-MM-DD date (end=True: the next day, for an inclusive --until).

    Raises ValueError when the text is not a date."""
    day = datetime.datetime.strptime(text, "%Y-%m-%d").date()
    when = datetime.datetime.combine(day, datetime.time.min).astimezone()
    if end:
        when += datetime.timedelta(days=1)
    return when


def day_of_ms(milliseconds):
    """Local YYYY-MM-DD from epoch milliseconds."""
    if not isinstance(milliseconds, (int, float)) or isinstance(milliseconds, bool):
        return None
    return datetime.datetime.fromtimestamp(milliseconds / 1000.0).astimezone().strftime("%Y-%m-%d")


def event_time_ms(event):
    """Epoch milliseconds of an event (event.time, else event.data.time), or None."""
    value = event.get("time")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value)
    return None


def event_seq(event):
    value = event.get("seq")
    return value if isinstance(value, int) and not isinstance(value, bool) else -1


def session_header(events):
    """The first {"type": "session"} event of a session, or {}."""
    for event in events:
        if event.get("type") == "session":
            return event
    return {}


def keep_whole(home, name, rows):
    """Write the whole output of a step to <home>/.dw_state/dsh_out/<name>.txt (home: the DIRECTOR folder; the last one of a
    name replaces the one before) -> its path, or None when there is no such folder or it cannot be written."""
    if home is None:
        return None
    try:
        path = base_runtime().ready_state_dir(pathlib.Path(home) / ".dw_state") / "dsh_out" / (re.sub(r"[^\w.-]", "_", name) + ".txt")
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(("\n".join(rows) + "\n").encode("utf-8"))  # write_text(newline=) needs 3.10
        return path
    except OSError:
        return None


def capped(rows, most, home, name, picked=None):
    """6.0.0+ds.13 (KI-405): the rows to print: all of them, or PICKED (else the first MOST) and a last line that says how many
    more there are and which file holds everything. With no file nothing is left out."""
    picked = list(rows[:most]) if picked is None else picked
    if len(picked) >= len(rows):
        return rows
    path = keep_whole(home, name, rows)
    if path is None:
        return rows
    return picked + [f"  還有 {len(rows) - len(picked)} 行；全文：{path}"]


MOVED = {"--temp-env": "temp WORK_DIR", "--worker-worktree": "open REPO --order WO", "--cwd-check": "cwd WS",
         "--worktree-status": "status DIR"}


def main(argv=None):
    """3.0.0-ds.8: dsh_session.py is a library only. Its worktree, cwd and TEMP commands (2.2.4-ds.4 to 2.3.0-ds.5)
    moved into the base tools/worktree.py (series plan D3), which also runs the R6 spec gate before it opens a
    worktree. An old command prints where it went and exits 2, so a script that still calls it stops loudly."""
    sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:] if argv is None else argv
    if any(arg in ("-h", "--help") for arg in argv) or not argv:
        print("dsh_session.py: the DSH session library (read the module text). No commands of its own since "
              "3.0.0-ds.8; worktree, cwd and TEMP lines: python -I -X utf8 tools/worktree.py open|status|cwd|temp")
        return 0
    for arg in argv:
        if arg in MOVED:
            print(f"MOVED: {arg} is now `tools/worktree.py {MOVED[arg]}` (3.0.0-ds.8); nothing was done")
            return 2
    print(f"UNKNOWN: {' '.join(argv)}; dsh_session.py has no commands, see tools/worktree.py")
    return 2


if __name__ == "__main__":
    sys.exit(main())
