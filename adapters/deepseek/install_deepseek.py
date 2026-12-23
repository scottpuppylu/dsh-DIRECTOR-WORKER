r"""Install or upgrade the DeepSeek Harness adapter in a project's DIRECTOR/ (dsh-DIRECTOR-WORKER 3.0.0-ds.8).

  python -I -X utf8 adapters/deepseek/install_deepseek.py install --to <REPO>/DIRECTOR [--rules DIR] [--execute]
  python -I -X utf8 adapters/deepseek/install_deepseek.py check   --to <REPO>/DIRECTOR

The base tools go in first, with the base installer (it is not run from here):
  python -I -X utf8 <rules>/tools/install.py install --to <REPO>/DIRECTOR/tools --execute
This tool then puts the adapter folder adapters/deepseek/ of the rules checkout into <REPO>/DIRECTOR/adapters/deepseek/,
the same layout as the rules checkout: the DSH tools find the base tools two folders up (DIRECTOR/tools/).

install   a dry run by default (ADD / UPDATE / REMOVE per file, `~ EDITED`, `~ LOCAL`), the base install.py rules and
          code: --execute takes the lock folder deepseek.install.lock, puts the new folder together in a staging folder
          and checks every copied file's SHA-256, moves the old folder to deepseek.bak-<old version>-<time> and checks
          the backup, then puts the staging folder in place and writes INSTALL_MANIFEST.json (schema dw-install/1, so
          `tools/install.py check --to <REPO>/DIRECTOR/adapters/deepseek` reads it too). A failure puts the old folder
          back. A file the project added to the folder is kept.
check     the adapter files are there with their size and SHA-256 (MISSING / CHANGED), and the base tools folder
          <to>/tools has its own install record and passes tools/install.py check: a DSH tool without the base tools
          cannot run.
push check (6.0.0+ds.13): install --execute also puts dsh_push_check.py in as a git pre-push check of the project's
          repository, beside the hooks the project has (it changes none of them); --no-push-check leaves it out, and
          dsh_push_check.py remove takes it out for good. It is one line of the output, never a reason to fail.
rollback  6.0.0+ds.13 (KI-422): python -I -X utf8 <REPO>/DIRECTOR/adapters/deepseek/install_deepseek.py rollback --to <REPO>/DIRECTOR
          [--version 5.1.0+ds.12] [--execute]. One command back to the version before, from the backups beside the folders: the base
          tools first (its own install.py rollback), then this folder, so the two are never left at different versions; the same line
          again finishes one that was cut off. A push check the old version does not have is taken out of git. Nothing of the
          project is deleted, and the newer version stays as a backup.
--rules defaults to the checkout two folders above this file. Nothing else outside <to>/adapters/ is written.
Last line INSTALL_DEEPSEEK: DRY_RUN|DONE|OK|BUSY|FAIL, ROLLBACK_DEEPSEEK: DRY_RUN|DONE|OK|BUSY|FAIL or INSTALL_DEEPSEEK_CHECK: PASS|FAIL|NOT_INSTALLED;
exit 0 / 1 / 2 (cannot run: no rules checkout, no base installer). Standard library only.
"""
import argparse
import datetime
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ADAPTER = "adapters/deepseek"


class CannotRun(Exception):
    """exit 2"""


def base_install(rules):
    """The base tools/install.py of the rules checkout, loaded by path (its digest, plan and record code)."""
    path = pathlib.Path(rules) / "tools" / "install.py"
    if not path.is_file():
        raise CannotRun(f"no tools/install.py in {rules}: --rules must be a dsh-DIRECTOR-WORKER checkout")
    spec = importlib.util.spec_from_file_location("dsh_install_base", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def manifest(rules, base):
    rules = pathlib.Path(rules)
    source = rules / ADAPTER
    if not (rules / "VERSION").is_file() or not source.is_dir():
        raise CannotRun(f"no VERSION or {ADAPTER}/ in {rules}")
    return {"schema": base.SCHEMA, "version": (rules / "VERSION").read_text(encoding="utf-8-sig").strip(),
            "source": ADAPTER, "files": base.files_of(source)}


def install(rules, to, execute=False):
    """(exit, lines)."""
    base = base_install(rules)
    new = manifest(rules, base)
    target = (pathlib.Path(to) / ADAPTER).resolve()
    source = (pathlib.Path(rules) / ADAPTER).resolve()
    rows, counts, notes, local, old = base.plan(new, target)
    lines = [f"{tag} {path}" for tag, path in rows] + notes
    if not (pathlib.Path(to) / "tools" / base.RECORD).is_file():
        lines.append(f"~ the base tools are not installed in {pathlib.Path(to) / 'tools'}: run tools/install.py "
                     "install --to <REPO>/DIRECTOR/tools --execute first (check fails without them)")
    summary = " ".join(f"{k}={v}" for k, v in counts.items())
    if not counts["add"] + counts["update"] + counts["remove"] and old is not None and old.get("version") == new["version"]:
        return 0, lines + [f"INSTALL_DEEPSEEK: OK nothing to change version={new['version']} files={len(new['files'])}"]
    if not execute:
        return 0, lines + [f"INSTALL_DEEPSEEK: DRY_RUN {summary} version={new['version']} (add --execute to install)"]
    target.parent.mkdir(parents=True, exist_ok=True)
    lock = target.parent / (target.name + ".install.lock")
    if not base.take_lock(lock):
        return 1, lines + [f"INSTALL_DEEPSEEK: BUSY {lock} exists: another install is running"]
    try:
        return locked(base, new, source, target, lines, local)
    finally:
        base.drop_lock(lock)  # since 6.0.0 the lock holds a note of who took it


def locked(base, new, source, target, lines, local):
    """The base _install_locked steps with the adapter folder as the source (stage, verify, back up, activate)."""
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    staging = target.parent / f"{target.name}.staging-{stamp}"
    try:
        for item in new["files"]:
            dest = staging / item["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / item["path"], dest)
            if base.digest(dest) != item["sha256"] or dest.stat().st_size != item["bytes"]:
                raise OSError(f"{item['path']} changed while it was copied")
        for path in local:
            dest = staging / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target / path, dest)
        record = dict(new, installed=datetime.datetime.now().isoformat(timespec="seconds"))
        base.common.write_json_atomic(staging / base.RECORD, record)
    except OSError as error:
        shutil.rmtree(staging, ignore_errors=True)
        return 1, lines + [f"INSTALL_DEEPSEEK: FAIL staging: {error}; {target} not changed"]
    backup = None
    if target.exists():
        old = base.read_record(target)
        before = {f["path"]: f["sha256"] for f in base.files_of(target, skip=())}
        backup = target.parent / f"{target.name}.bak-{(old or {}).get('version', 'unknown')}-{stamp}"
        try:
            os.replace(target, backup)
        except OSError as error:
            shutil.rmtree(staging, ignore_errors=True)
            return 1, lines + [f"INSTALL_DEEPSEEK: FAIL backup: {error}; {target} not changed"]
        if not base.same_tree(backup, before):
            os.replace(backup, target)
            shutil.rmtree(staging, ignore_errors=True)
            return 1, lines + [f"INSTALL_DEEPSEEK: FAIL the backup {backup} does not match the old folder; put back"]
        lines.append(f"BACKUP: {backup} files={len(before)} verified")
    try:
        os.replace(staging, target)
    except OSError as error:
        if backup is not None:
            os.replace(backup, target)
        return 1, lines + [f"INSTALL_DEEPSEEK: FAIL activate: {error}; the old folder is back, staging left at {staging}"]
    if (target / "install_deepseek.py").is_file() and old_version(backup) and serial(old_version(backup)) < serial(new["version"]):
        lines.append(f"~ BACK 要退回 {old_version(backup)} 用這一行，工具和 DSH 的部分一起換（基板印的那一行只換工具）：python -I -X utf8 "
                     f'"{(target / "install_deepseek.py").as_posix()}" rollback --to "{target.parent.parent.as_posix()}" --execute')
    return 0, lines + [f"INSTALL_DEEPSEEK: DONE version={new['version']} files={len(new['files'])} to={target}"]


def old_version(backup):
    try:
        return json.loads((backup / "INSTALL_MANIFEST.json").read_text(encoding="utf-8")).get("version") if backup else None
    except (OSError, ValueError):
        return None


def serial(version):
    found = re.search(r"[+-]ds\.(\d+)", str(version or ""))
    return int(found.group(1)) if found else 0


def rollback(to, version=None, execute=False):
    """(exit, lines). Tools and adapter back to the version before."""
    to = pathlib.Path(to).resolve()
    target, tools = to / ADAPTER, to / "tools"
    base = base_install(to)
    now, tools_now = ((base.read_record(folder) or {}).get("version") for folder in (target, tools))
    kept = {}
    for folder in sorted(target.parent.glob(target.name + ".bak-*"), key=lambda p: p.name.rsplit("-", 2)[1:]):
        record = base.read_record(folder)
        if record and record.get("version"):
            kept[str(record["version"])] = (folder, record)  # the newest of each version
    older = sorted((v for v in kept if serial(v) < serial(now)), key=serial)
    version = version or (tools_now if tools_now in older else older[-1] if older else None)
    if now == version and tools_now == version:
        return 0, [f"ROLLBACK_DEEPSEEK: OK version={now} is there already"]
    if version not in kept and now != version:
        return 2, [f"ROLLBACK_DEEPSEEK: FAIL {now or 'no version'} is there now, no backup of {version or 'an older version'} beside {target} "
                   f"(there: {'、'.join(kept) or 'none'}); with a rules checkout of that version run its own tools/install.py and "
                   "adapters/deepseek/install_deepseek.py install --execute"]
    lines = []
    if tools_now != version:
        done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(tools / "install.py"), "rollback", "--to", str(tools), "--version", version,
                               *(["--execute"] if execute else [])], stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
        lines += [line for line in (done.stdout + done.stderr).splitlines() if line.strip() and "NO_DSH_HOOKS" not in line]  # DSH has no hook to set up
        if done.returncode:
            return 1, lines + ["ROLLBACK_DEEPSEEK: FAIL the base tools did not go back; the adapter is not changed"]
    if now == version:
        return 0, lines + [f"ROLLBACK_DEEPSEEK: {'DONE' if execute else 'DRY_RUN'} version={version}"]
    source, record = kept[version]
    if not execute:
        return 0, lines + [f"ROLLBACK_DEEPSEEK: DRY_RUN {now} -> {version} from {source} (add --execute)"]
    lock = target.parent / (target.name + ".install.lock")
    if not base.take_lock(lock):
        return 1, lines + [f"ROLLBACK_DEEPSEEK: BUSY {lock} exists: another install is running; run this again after it"]
    try:
        if not (source / "dsh_push_check.py").is_file():
            lines += push_check_out(to)
        listed = {item["path"] for item in (base.read_record(target) or {}).get("files", [])} | {item["path"] for item in record["files"]}
        local = [item["path"] for item in base.files_of(target) if item["path"] not in listed]
        code, lines = locked(base, {key: value for key, value in record.items() if key != "installed"}, source, target, lines, local)
    finally:
        base.drop_lock(lock)
    lines[-1] = lines[-1].replace("INSTALL_DEEPSEEK:", "ROLLBACK_DEEPSEEK:")
    return code, lines


def push_check_out(to):
    """Take the push check of this folder out of the project's git: the older version has no such file. That of another copy stays."""
    try:
        path = pathlib.Path(to) / ADAPTER / "dsh_push_check.py"
        spec = importlib.util.spec_from_file_location("dsh_rollback_push_check", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.git(to, "rev-parse", "--git-dir")[0]:
            return []
        held = module.git(to, "config", "--local", "--get", f"hook.{module.NAME}.command")[1] + module.text_of(module.hook_file(to)[0])
        if path.as_posix() not in held:
            return []
        module.take_out(to)
        return ["PUSH_CHECK: taken out, the older version has none; an AI push is only checked by dsh_guard.py again"]
    except Exception as error:  # noqa: BLE001 - said; git's line lets a push through when the file is gone, with a note
        return [f"~ WARN PUSH_CHECK not taken out ({type(error).__name__}: {error})"]


def push_check(to, execute):
    """The PUSH_CHECK line: the check of the project's git, put in (execute) or only looked at. It never fails the install."""
    path = pathlib.Path(to) / ADAPTER / "dsh_push_check.py"
    if not path.is_file():
        return "PUSH_CHECK: MISSING it goes in with --execute (an AI push without the user's recorded word is then stopped)"
    try:
        spec = importlib.util.spec_from_file_location("dsh_install_push_check", path.resolve())
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        word, detail = module.state(to)
        if execute and word == "MISSING":
            word, detail = module.install(to)
    except Exception as error:  # noqa: BLE001 - the adapter itself is in; the reason is shown
        word, detail = "NOT_INSTALLED", f"{type(error).__name__}: {error}"
    return f"PUSH_CHECK: {word} {detail}"


def check(to, rules):
    """(exit, lines): the adapter record, then the base tools record (both must pass)."""
    base = base_install(rules)
    code, lines = base.check(pathlib.Path(to) / ADAPTER)
    lines = [line.replace("INSTALL_CHECK:", "adapter:") for line in lines]
    tools_code, tools_lines = base.check(pathlib.Path(to) / "tools")
    lines.append("base tools: " + tools_lines[-1].replace("INSTALL_CHECK: ", ""))
    if code == 2:
        return 2, lines + [f"INSTALL_DEEPSEEK_CHECK: NOT_INSTALLED no {base.RECORD} in {pathlib.Path(to) / ADAPTER}"]
    if code != 0 or tools_code != 0:
        return 1, lines + ["INSTALL_DEEPSEEK_CHECK: FAIL" + ("" if tools_code == 0 else
                                                             " (the base tools must be installed and unchanged too)")]
    return 0, lines + ["INSTALL_DEEPSEEK_CHECK: PASS"]


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("install", "check"):
        p = sub.add_parser(name)
        p.add_argument("--to", required=True, help="the project's DIRECTOR folder")
        p.add_argument("--rules", default=str(HERE.parent.parent), help="the rules checkout (default: two folders up)")
        if name == "install":
            p.add_argument("--execute", action="store_true", help="really install (default: dry run)")
            p.add_argument("--no-push-check", action="store_true", help="leave the project's git without the push check")
    p = sub.add_parser("rollback")
    p.add_argument("--to", required=True, help="the project's DIRECTOR folder")
    p.add_argument("--version", help="the version to go back to (default: the newest older one that has a backup)")
    p.add_argument("--execute", action="store_true", help="really go back (default: dry run)")
    a = ap.parse_args(argv)
    if a.cmd == "rollback":
        try:
            code, lines = rollback(a.to, a.version, a.execute)
        except CannotRun as error:
            code, lines = 2, [f"ROLLBACK_DEEPSEEK: FAIL cannot run: {error}"]
        print("\n".join(lines))
        return code
    try:
        code, lines = install(a.rules, a.to, a.execute) if a.cmd == "install" else check(a.to, a.rules)
    except CannotRun as error:
        word = "INSTALL_DEEPSEEK" if a.cmd == "install" else "INSTALL_DEEPSEEK_CHECK"
        print(f"{word}: FAIL cannot run: {error}")
        return 2
    if code == 0 and not getattr(a, "no_push_check", False):
        lines.insert(-1, push_check(a.to, getattr(a, "execute", False)))
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
