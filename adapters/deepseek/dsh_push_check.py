r"""The one check DeepSeek Harness lets us make before something happens: git's own pre-push hook (6.0.0+ds.13).

  python -I -X utf8 adapters/deepseek/dsh_push_check.py install | check | remove [--repo DIR]
  (git runs) dsh_push_check.py hook REMOTE URL, with the branches on stdin

Purpose: a push the AI starts goes out only when the Director has recorded the user's words for it (dsh_consent.py). DSH
offers no hook before a command, so dsh_guard.py depends on being run; git runs this one by itself.
It asks a fact, never a wording: DSH starts every shell of the AI with DSH_SESSION_ID in its environment.
Let through without a question: a push the user starts himself (no DSH_SESSION_ID), a push the record covers, a project
DIRECTOR-WORK was taken out of.
Stopped: any other push of the AI, and always one that rewrites what is on the remote (the user's own step). The way out
stands in the message: record his words and push again, or he pushes himself. When this check breaks, the AI's push
waits and the reason is said; the user's push never gets here.

install   adds the check and changes no hook the project has: git 2.54 and later keep hooks in the settings too, and run
          them beside the hook files (settings hook.dw-dsh-push.* of this repository). For an older git the pre-push file
          runs the project's own one first (kept beside it as pre-push.before-dw), then this check. Hooks kept outside
          .git (core.hooksPath) are not touched: NOT_INSTALLED with the reason.
remove    takes it out again and keeps it out (install_deepseek.py does not bring it back; install does).
git push --dry-run sends nothing and still gets here: git does not say it is one.
It cannot see: git push --no-verify, a push by another program (gh, a web page), a window the user took over from the AI.
Last line PUSH_CHECK: INSTALLED|MISSING|OFF|NOT_INSTALLED|REMOVED; exit 0 / 1. Standard library only.
"""
import argparse
import importlib.util
import os
import pathlib
import re
import shlex
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ENV_SESSION = "DSH_SESSION_ID"
NAME = "dw-dsh-push"
OFF = "dw.dshpushcheck"
MARK = "# DIRECTOR-WORK push check (dsh_push_check.py)"
KEPT = "pre-push.before-dw"
NONE = re.compile(r"0+")
# What tools/rules_purpose_check.py reads (VARIANT.json block_rule_modules): why it stops, the way out, calls that must pass.
BLOCK_RULES = [
    {"id": "DSH_PUSH_NOT_AGREED",
     "purpose": "a push the AI starts goes out only with the user's yes on record (KI-372, KI-418)",
     "why_not_remind": "what is pushed is seen by others at once and cannot be called back",
     "exit": "the Director records his words (dsh_consent.py grant) and pushes again; nobody asked him yet: ask him once; "
             "a push he starts himself is never stopped",
     "negatives": ["git commit -m 'git push later'", "git fetch origin", "git stash push -u -m WIP-1", "git log origin/main..main",
                   "echo 'git push origin main'"]},
]
ABOUT_REPO = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_OBJECT_DIRECTORY")


def guard():
    spec = importlib.util.spec_from_file_location("dsh_push_guard", HERE / "dsh_guard.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def false_block_probe(rule_id, negative):
    """Does git run this check for the command line NEGATIVE: only for a push (its pre-push hook)."""
    check = guard().hook_guard()
    return any(name == "git" and check.git_split(rest)[0] == "push" for name, rest in check.simple_commands(negative, "bash"))


def git(repo, *args):
    """(exit code, what git said)."""
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", errors="replace",
                          timeout=60, stdin=subprocess.DEVNULL)
    return done.returncode, done.stdout.strip()


# ---- where git finds it ----

def line_of(script):
    """The shell line git runs; git adds the remote and its address at the end."""
    script, python = (shlex.quote(pathlib.Path(p).as_posix()) for p in (script, sys.executable))
    return (f'[ -z "${ENV_SESSION}" ] || {{ [ ! -f {script} ] && echo "DW: the push check is gone ({pathlib.Path(__file__).name}), '
            f'this push was not checked" >&2; }} || {python} -I -X utf8 {script} hook')


def file_text(line):
    return (f'#!/bin/sh\n{MARK}\nold="$(dirname "$0")/{KEPT}"\nrefs=$(cat)\n'
            'refs() { [ -z "$refs" ] || printf \'%s\\n\' "$refs"; }\n'
            'if [ -x "$old" ]; then refs | "$old" "$@" || exit $?; fi\n'
            f'check() {{ {line} "$@"; }}\nrefs | check "$@"\n')


def hook_file(repo):
    """The pre-push file git looks for, and whether it is in the repository's own .git folder."""
    folder = pathlib.Path(repo, git(repo, "rev-parse", "--git-path", "hooks")[1]).resolve()
    common = pathlib.Path(repo, git(repo, "rev-parse", "--git-common-dir")[1]).resolve()
    return folder / "pre-push", common in folder.parents


def text_of(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def runs_a_copy(text):
    """Whether the text calls a dsh_push_check.py that is there: this one, or the copy of another worktree of the project."""
    found = re.search(r"\[ ! -f ('[^']+'|\S+) \]", text)
    return bool(found) and pathlib.Path(found.group(1).strip("'")).is_file()


def runs_settings(repo):
    """Whether this git lists our setting as a hook: the only proof that it runs hooks from the settings."""
    code, out = git(repo, "hook", "list", "pre-push")
    return code == 0 and NAME in out.split()


def state(repo):
    """(INSTALLED|MISSING|OFF|NOT_INSTALLED, detail) of the repository."""
    if git(repo, "rev-parse", "--git-dir")[0]:
        return "NOT_INSTALLED", "no git repository here"
    if runs_a_copy(git(repo, "config", "--local", "--get", f"hook.{NAME}.command")[1]) and runs_settings(repo):
        return "INSTALLED", "in the git settings, beside the project's own hooks"
    path, _ = hook_file(repo)
    if MARK in text_of(path):
        return ("INSTALLED", f"in {path}") if runs_a_copy(text_of(path)) else ("MISSING", f"{path} calls a file that is gone")
    if git(repo, "config", "--local", "--get", OFF)[1] == "off":
        return "OFF", "taken out for this repository"
    return "MISSING", "an AI push is not checked before it goes out"


def take_out(repo):
    git(repo, "config", "--local", "--remove-section", f"hook.{NAME}")
    path, own = hook_file(repo)
    if own and MARK in text_of(path):
        path.unlink()
        if path.with_name(KEPT).exists():
            path.with_name(KEPT).rename(path)


def install(repo):
    """(state, detail) after putting the check in; what the project has stays and keeps running."""
    if git(repo, "rev-parse", "--git-dir")[0]:
        return state(repo)
    if state(repo)[0] == "INSTALLED":
        return state(repo)
    take_out(repo)
    git(repo, "config", "--local", "--unset", OFF)
    line = line_of(HERE / "dsh_push_check.py")
    git(repo, "config", "--local", f"hook.{NAME}.event", "pre-push")
    git(repo, "config", "--local", f"hook.{NAME}.command", line)
    if runs_settings(repo):
        return state(repo)
    git(repo, "config", "--local", "--remove-section", f"hook.{NAME}")
    path, own = hook_file(repo)
    if not own:
        return "NOT_INSTALLED", (f"this git runs no hooks from its settings (2.54 does), and the project keeps its hooks in {path.parent}, "
                                 "which is not changed here: an AI push is only checked by dsh_guard.py")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.rename(path.with_name(KEPT))
    path.write_bytes(file_text(line).encode("utf-8"))  # write_text(newline=) needs 3.10
    path.chmod(0o755)
    return state(repo)


# ---- the question git asks ----

def pushes(repo, remote, lines):
    """[(git command, why it can never be released or "")] of what is about to go out."""
    out = []
    for line in filter(str.strip, lines):
        local, sha, there, old = line.rsplit(None, 3)  # the first is what was typed and may hold spaces; a line of another form is not read, so it stops
        kind, name = "tag" if there.startswith("refs/tags/") else "branch", re.sub(r"^refs/(?:heads|tags)/", "", there)
        shown, why = there if kind == "tag" else name, ""
        if NONE.fullmatch(sha):
            out.append((shlex.join(["git", "push", remote, "--delete", shown]), ""))
            continue
        if not NONE.fullmatch(old) and (kind == "tag" or git(repo, "merge-base", "--is-ancestor", old, sha)[0]):
            why = f"會改寫遠端已經有的 {name}：這是使用者自己做的步驟，不能由 AI 推"
        elif local != there and git(repo, "rev-parse", "--verify", "-q", f"{there}^{{}}")[1] != git(repo, "rev-parse", f"{sha}^{{}}")[1]:
            why = f"推出去的是 {local}，不是這裡的 {name}：先在 {name} 上提交，再推 {name}"
        out.append((shlex.join(["git", "push", remote, shown]), why))
    return out


def hook(remote, given, repo):
    """The exit code for git: 0 lets the push go. given: what stands on stdin, bytes or text; a byte order mark and UTF-16 are read too."""
    if not os.environ.get(ENV_SESSION, "").strip():
        return 0  # the user's own push
    for name in ABOUT_REPO:  # git sets them for a hook; the checks below name the folder themselves
        os.environ.pop(name, None)
    stopped = []
    try:
        check = guard()
        lines = check.hook_guard().load_runtime().hook_text(given).splitlines()
        for command, why in pushes(repo, remote, lines):
            if not why:
                _, done, notes, _ = check.consented(command, "bash", str(repo))
                why = "" if done else "；".join(dict.fromkeys(notes)) or "沒有使用者同意的紀錄"
            if why:
                stopped.append(f"  {command}\n    {why}")
    except Exception as error:  # noqa: BLE001 - not checked is never a yes; the user can still push
        stopped.append(f"  檢查本身壞了，不是你的推送有問題（{type(error).__name__}: {error}）：再推一次；還是一樣就回報總監")
    if not stopped:
        return 0
    print("DW 推送檢查：這次推送是 AI 發起的，沒有送出。\n" + "\n".join(stopped)
          + "\n  使用者同意過：總監照上面的指令記錄他那則話，再推一次。沒問過：先問他。他也可以在自己的終端機推，不會被擋。",
          file=sys.stderr)
    return 1


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("install", "check", "remove"):
        sub.add_parser(name).add_argument("--repo", default=os.getcwd(), help="a folder of the project (default: here)")
    p = sub.add_parser("hook")
    p.add_argument("remote")
    p.add_argument("url", nargs="?")
    a = ap.parse_args(argv)
    if a.cmd == "hook":
        return hook(a.remote, sys.stdin.buffer.read(), os.getcwd())
    try:
        if a.cmd == "remove":
            take_out(a.repo)
            git(a.repo, "config", "--local", OFF, "off")
            word, detail = "REMOVED", "install puts it back"
        else:
            word, detail = install(a.repo) if a.cmd == "install" else state(a.repo)
    except (OSError, subprocess.SubprocessError) as error:
        word, detail = "NOT_INSTALLED", f"{type(error).__name__}: {error}"
    print(f"PUSH_CHECK: {word} {detail}")
    return 0 if word in ("INSTALLED", "REMOVED", "OFF") else 1


if __name__ == "__main__":
    sys.exit(main())
