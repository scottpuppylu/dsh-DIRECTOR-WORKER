#!/usr/bin/env python3
"""Make adapters/deepseek/AGENTS_PROJECT_SECTION.md from the base templates/AGENTS.md (4.0.0+ds.9, N10).

DSH reads the project AGENTS.md on every turn, so AGENTS.md is both the shared rule file and DSH's own rule file. The
section is the base template's DW section kept word for word, the repo address set to this variant, and one short DSH
block (DSH_BLOCK) appended: the rest of what is DSH-only lives in adapters/deepseek/README.md, because the DW section
counts in the 24 KB must-read chain (memory_size_check --chain --rules-file; the beginner chain has little room left).

  python -I -X utf8 adapters/deepseek/agents_section.py            # --check: exit 1 when the file is not what the
  python -I -X utf8 adapters/deepseek/agents_section.py --write    #   base makes; --write writes it
      [--base templates/AGENTS.md] [--out adapters/deepseek/AGENTS_PROJECT_SECTION.md]

The output is the same for the same base text (LF line ends, no time stamp), so it can be run again at every base
merge and a test compares it. Each change to the base text must match exactly once: when the base template moved
on, the tool says which one is gone (exit 2) instead of writing a half-changed file. Last line
`AGENTS_SECTION: OK|DIFF|WRITTEN|INVALID bytes=<n> dsh_bytes=<n> base_sha256=<12 hex>`; exit 0 OK / WRITTEN, 1 DIFF,
2 INVALID. Standard library only, Python 3.9 or later.
"""
import argparse
import hashlib
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
BASE_TEMPLATE = HERE.parent.parent / "templates" / "AGENTS.md"
OUT = HERE / "AGENTS_PROJECT_SECTION.md"
HEADER = ("<!-- 由 adapters/deepseek/agents_section.py 從基板 templates/AGENTS.md 產生，不要手改（基板改了就重跑 --write）。"
          "貼在專案根目錄 AGENTS.md 最上方（原內容一字不刪），DSH 每輪都會讀。把 <...> 換掉後刪除本行。 -->")
CHANGES = (  # (base text, DSH text): each must be in the base DW section exactly once
    # 5.0.0 C2W: the batch-2 base reworded this line; the repo address is still the one text DSH changes
    ("（https://github.com/scottpuppylu/DIRECTOR-WORK）", "（https://github.com/scottpuppylu/dsh-DIRECTOR-WORKER）"),
)
DSH_BLOCK = ("- **DSH（沒有 hook，不會擋）**：開工和壓縮後跑 `dsh_audit.py checkin`；開 worker 前跑 `dsh_dispatch.py`，印 GO 才開；"
             "危險動作前跑 `dsh_guard.py`，沒回答就不做；收工跑 `dsh_audit.py closeout --session <總監 id> --config director_work.json`，FAIL 照 NEXT 做。"
             "細節 `adapters/deepseek/README.md`。")
DSH_BLOCK_MAX = 400  # bytes (UTF-8, LF): the DSH-only part stays this small; the chain test is the hard line


class Invalid(Exception):
    pass


def read_text(path):
    try:
        return pathlib.Path(path).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as error:
        raise Invalid(f"cannot read {path}: {error}")


def make(base_text):
    """The section text for one base template text (LF)."""
    lines = base_text.split("\n")
    if not lines or not lines[0].startswith("<!--"):
        raise Invalid("the base template does not start with its <!-- paste note --> line")
    body = "\n".join(lines[1:]).strip("\n")
    for old, new in CHANGES:
        if body.count(old) != 1:
            raise Invalid(f"base text {old!r} is in the template {body.count(old)} times, not once")
        body = body.replace(old, new)
    if len(DSH_BLOCK.encode("utf-8")) > DSH_BLOCK_MAX:
        raise Invalid(f"DSH_BLOCK is {len(DSH_BLOCK.encode('utf-8'))} bytes, over {DSH_BLOCK_MAX}")
    return HEADER + "\n" + body + "\n" + DSH_BLOCK + "\n"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Make AGENTS_PROJECT_SECTION.md from the base templates/AGENTS.md")
    ap.add_argument("--base", default=str(BASE_TEMPLATE), help="the base template (default: templates/AGENTS.md)")
    ap.add_argument("--out", default=str(OUT), help="the section file (default: AGENTS_PROJECT_SECTION.md here)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare only (the default)")
    mode.add_argument("--write", action="store_true", help="write the section file")
    a = ap.parse_args(argv)
    try:
        base_text = read_text(a.base)
        text = make(base_text)
    except Invalid as error:
        print(f"INVALID {error}")
        print("AGENTS_SECTION: INVALID")
        return 2
    sizes = (f"bytes={len(text.encode('utf-8'))} dsh_bytes={len(DSH_BLOCK.encode('utf-8'))} "
             f"base_sha256={hashlib.sha256(base_text.encode('utf-8')).hexdigest()[:12]}")
    out = pathlib.Path(a.out)
    if a.write:
        try:
            with open(out, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        except OSError as error:
            print(f"INVALID cannot write {out}: {error}")
            print("AGENTS_SECTION: INVALID")
            return 2
        print(f"AGENTS_SECTION: WRITTEN {sizes}")
        return 0
    try:
        current = read_text(out) if out.is_file() else None
    except Invalid as error:
        print(f"INVALID {error}")
        print("AGENTS_SECTION: INVALID")
        return 2
    if current != text:
        print(f"DIFF {out.name} is not what the base template makes: run agents_section.py --write and review it")
        print(f"AGENTS_SECTION: DIFF {sizes}")
        return 1
    print(f"AGENTS_SECTION: OK {sizes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
