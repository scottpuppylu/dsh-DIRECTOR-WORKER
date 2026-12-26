r"""Release dsh-DIRECTOR-WORKER (3.0.0-ds.8): the dsh checks first, then the base tools/release.py.

  python -I -X utf8 adapters/deepseek/release_ds.py --base BASE [--repo DIR] [--config FILE] [release.py options]

Steps (each a separate process; a step with no exit code, a timeout or a code other than 0 stops the release):
  ds_version      adapters/deepseek/ds_version.py check --head --remote <remote>: VERSION at HEAD is
                  <BASE_VERSION>-ds.<N> and N is above every earlier ds serial (CHANGELOG headings, local and remote
                  tags). The base release.py alone would accept a serial that starts again.
  base_sync       adapters/deepseek/base_sync_check.py --base <BASE> --variant <repo>: every base file is a byte copy
                  or a registered override (BASE_SYNC.json); BASE_VERSION and CHANGELOG-upstream.md match the base.
                  --base (a checkout of the base at BASE_VERSION) is required.
  selftest_ds     6.0.1 (KI-507): the newest round of deepseek-adapter.yml on GitHub for this very commit ran it on every system and is green. No
                  such round, or nobody can tell: it says so and stops, dry run too. --tests-here runs adapters/deepseek/selftest_deepseek.py on
                  this computer (as tools/release.py --tests-here does with the new tests of the base, which gets the option too)
  release         tools/release.py with the remaining options (dry run unless --execute; its own selftest step
                  runs the base tools/selftest.py)
Nothing is pushed, tagged or published without --execute, as in release.py. The remote is the "release" object's
"remote" in --config (default origin).
Ends with `RELEASE_DS: PASS|FAIL step=<name>`; exit = the release.py exit, or 1 when a dsh step stops it, 2 usage.
"""
import argparse
import importlib.util
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
FLOW = "deepseek-adapter.yml"


def run(cmd, timeout):
    """Exit code or None (could not start, timed out, killed)."""
    try:
        done = subprocess.run(cmd, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"  ! {type(error).__name__}: {error}")
        return None
    code = done.returncode
    return code if isinstance(code, int) and not isinstance(code, bool) and code >= 0 else None


def base_tool(repo, name):
    spec = importlib.util.spec_from_file_location(f"dw_release_ds_{name}", pathlib.Path(repo) / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cloud_selftest(repo, remote, name=None):
    """(the green round of HEAD on GitHub or None, one sentence). It has to be the newest round of this commit that ended, and the newest one of main or a
    candidate/ branch (another branch runs a part of the machines) has to have run the self-test, or name the round that did (KI-506). What a green
    round is, and how GitHub is asked, is the base's. Anything that cannot be read is no proof."""
    try:
        base, release = base_tool(repo, "selftest"), base_tool(repo, "release")
        head = release.git(repo, "rev-parse", "HEAD").strip()
        name = name or release.gh_repo_from_url(release.git(repo, "remote", "get-url", remote).strip())
        said = json.loads(base.cloud_api(f"repos/{name}/actions/workflows/{FLOW}/runs?head_sha={head}&per_page=100") or b"")["workflow_runs"]
        ended = [r for r in said if r["head_sha"] == head and r["status"] == "completed" and r["event"] != "pull_request"]
        whole = [r for r in ended if r["head_branch"] == "main" or str(r["head_branch"]).startswith("candidate/")]
        if not whole:
            return None, f"GitHub shows no finished round of {FLOW} on main or a candidate/ branch for {head[:10]}"
        newest = max(whole, key=lambda r: r["id"])
        for one in (max(ended, key=lambda r: r["id"]), newest):
            if not base.green_round(one):
                return None, f"round {one['id']} of {head[:10]} is no proof (it ended {one['conclusion']}, {one['created_at']})"
        jobs = json.loads(base.cloud_api(f"repos/{name}/actions/runs/{newest['id']}/jobs?per_page=100") or b"")["jobs"]
        ends = [s["conclusion"] for j in jobs for s in j["steps"] if s["name"].startswith("selftest_deepseek") and s["conclusion"] != "skipped"]
    except (Exception, SystemExit) as error:  # noqa: BLE001 - not told is no proof
        return None, f"GitHub could not be asked about the round of this commit ({type(error).__name__}: {str(error)[:200]})"
    if not ends or set(ends) != {"success"}:
        return None, f"round {newest['id']} of {head[:10]} did not run the self-test"
    return newest, f"round {newest['id']} of {head[:10]} on GitHub is green: {newest.get('html_url')}"


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=str(HERE.parent.parent))
    ap.add_argument("--config", help="director_work.json with a release object (remote, branch, ...)")
    ap.add_argument("--base", required=True, help="a checkout of the base at BASE_VERSION (base_sync_check --base)")
    ap.add_argument("--timeout", type=float, default=3600.0, help="seconds per dsh step (default 3600)")
    ap.add_argument("--tests-here", action="store_true", help="run the self-tests on this computer instead of taking the green round on GitHub (KI-507)")
    a, rest = ap.parse_known_args(argv)
    rest += ["--tests-here"] if a.tests_here else []
    remote, gh_repo = "origin", None
    if a.config:
        try:
            said = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8-sig")).get("release") or {}
            remote, gh_repo = said.get("remote") or "origin", said.get("gh_repo")
        except (OSError, ValueError, AttributeError) as error:
            print(f"RELEASE_DS: FAIL step=config ({error})")
            return 2
    py = [sys.executable, "-I", "-X", "utf8"]
    steps = (("ds_version", py + [str(HERE / "ds_version.py"), "check", "--repo", a.repo, "--head", "--remote", remote]),
             ("base_sync", py + [str(HERE / "base_sync_check.py"), "--base", a.base, "--variant", a.repo]),
             ("selftest_ds", py + [str(HERE / "selftest_deepseek.py")]))
    for name, cmd in steps:
        if name == "selftest_ds" and not a.tests_here:
            seen, why = cloud_selftest(a.repo, remote, gh_repo)
            print(f"STEP {name}: {'OK' if seen else 'FAIL'} {why}")
            if seen:
                continue
            print(f"  -> wait for a green round of {FLOW} for this commit (a candidate/ branch starts one) and run again; or add --tests-here to run "
                  "the self-test on this computer")
            print(f"RELEASE_DS: FAIL step={name}")
            return 1
        code = run(cmd, a.timeout)
        print(f"STEP {name}: {'OK' if code == 0 else 'FAIL'} exit={code}")
        if code != 0:
            print(f"RELEASE_DS: FAIL step={name}")
            return 1
    release = py + [str(pathlib.Path(a.repo) / "tools" / "release.py"), "--repo", a.repo]
    release += (["--config", a.config] if a.config else []) + rest
    code = run(release, None)
    print(f"RELEASE_DS: {'PASS' if code == 0 else 'FAIL'} step=release exit={code}")
    return code if code is not None else 1


if __name__ == "__main__":
    sys.exit(main())
