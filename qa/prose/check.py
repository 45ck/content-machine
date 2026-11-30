#!/usr/bin/env python3
"""Prose check: Harper (grammar, spelling) and Vale (terminology) on Markdown.

By default only the lines a change adds are reported, so existing text never
blocks unrelated work and CI cost stays proportional to the diff.

    qa/lint-prose.sh                 # branch + uncommitted lines vs origin/main
    qa/lint-prose.sh --staged        # staged lines (pre-commit)
    qa/lint-prose.sh --all docs/     # whole files, no diff filter
    qa/lint-prose.sh --json          # machine-readable findings

Each finding is `path:line:col: tool/Rule: message [-> suggestion]`.
Fix the text, or add a genuine project word to the vocabulary file named in
.prose.toml. The same copy of this script lives in every 45ck content repo;
repo-specific settings belong in .prose.toml, not here.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.request
from pathlib import Path

HARPER_VERSION = "3.2.0"
VALE_VERSION = "3.27.0"

HARPER_ASSETS = {
    ("Linux", "x86_64"): ("x86_64-unknown-linux-gnu", "eba1ce3dc16de887a5dc5d92de61aee28a9572dd59aae75f0791c03bc68cdc9e"),
    ("Linux", "aarch64"): ("aarch64-unknown-linux-gnu", "838d003cac811c777fb9a656bd29d1713441b66a881ffbe81c9a513a2fcb1c53"),
    ("Darwin", "arm64"): ("aarch64-apple-darwin", "0d88f8bc42186c61990cbccb2b2e0addbb1a3a725c656886e76792d8269753bc"),
    ("Darwin", "x86_64"): ("x86_64-apple-darwin", "b41e36ca5cfa60864b3884703dd6e06972f5f64dd1e4734f9c557f26498b0c58"),
}
VALE_ASSETS = {
    ("Linux", "x86_64"): ("Linux_64-bit", "c80d62f6bce87b81843ac5b512a26e63213927b957adba0a64fc594570da2000"),
    ("Linux", "aarch64"): ("Linux_arm64", "dcaee812fd892c5750702d16ed348a1f7113be57c73cf36fe9e016c789cae6e2"),
    ("Darwin", "arm64"): ("macOS_arm64", "91bcd6352a832e5995a61dde73ee6367c5006669c6efa4091e0404ec8d7dd7e3"),
    ("Darwin", "x86_64"): ("macOS_64-bit", "0288ab603ee6d67240ac5b97e67b0915efcfc28bb33f212a885110a2a5a6e2bc"),
}

# Style rules that fight house style or are too noisy for technical docs.
DEFAULT_HARPER_IGNORE = [
    "UseTitleCase",            # house style is sentence-case headings
    "OxfordComma",             # house style leaves it optional
    "LongSentences",
    "SentenceCapitalization",  # trips on list items and code-led sentences
    "ExpandTimeShorthands",
    "ExpandMemoryShorthands",
    "NumericRangeEnDash",
    "Dashes",
    "UseEllipsisCharacter",
    "Spaces",
    "SplitWords",              # flags tool names (vitest, meshopt)
    "DisjointPrefixes",
    "PhrasalVerbAsCompoundNoun",
    "CompoundNouns",
    "OrthographicConsistency",
    "MassNouns",
    "WrongNegative",           # flags unvalidated, unhashed
    "RoadMap",
    "ExpandConfiguration",     # config is fine in technical docs
    "ToDoHyphen",
]


def repo_root() -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(out.stdout.strip()) if out.returncode == 0 else Path.cwd()


def load_config(root: Path) -> dict:
    path = root / ".prose.toml"
    cfg = tomllib.loads(path.read_text()) if path.exists() else {}
    cfg.setdefault("dialect", "au")
    cfg.setdefault("include", ["*.md"])
    cfg.setdefault("exclude", [])
    cfg.setdefault("vocabulary", "")
    cfg.setdefault("harper_ignore", DEFAULT_HARPER_IGNORE)
    cfg["harper_ignore"] = list(cfg["harper_ignore"]) + list(cfg.get("harper_ignore_extra", []))
    cfg.setdefault("vale", (root / ".vale.ini").exists())
    return cfg


def cache_dir() -> Path:
    base = os.environ.get("PROSE_TOOLS_CACHE") or os.path.join(
        os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "prose-tools")
    return Path(base)


def fetch(url: str, sha256: str, dest_dir: Path, member: str) -> Path:
    dest = dest_dir / member
    if dest.exists():
        return dest
    dest_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "a.tar.gz"
        with urllib.request.urlopen(url, timeout=120) as resp, open(archive, "wb") as fh:
            shutil.copyfileobj(resp, fh)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != sha256:
            sys.exit(f"prose: checksum mismatch for {url}: {digest}")
        with tarfile.open(archive) as tar:
            info = tar.getmember(member)
            if not info.isfile():
                sys.exit(f"prose: unexpected archive entry {member} in {url}")
            tar.extract(info, tmp, filter="data")
        shutil.move(str(Path(tmp) / member), dest)
    dest.chmod(0o755)
    return dest


def platform_key() -> tuple[str, str]:
    machine = platform.machine()
    machine = {"amd64": "x86_64", "AMD64": "x86_64", "arm64": "arm64"}.get(machine, machine)
    system = platform.system()
    if system == "Linux" and machine == "arm64":
        machine = "aarch64"
    return system, machine


def harper_bin() -> Path:
    if os.environ.get("HARPER_BIN"):
        return Path(os.environ["HARPER_BIN"])
    key = platform_key()
    if key not in HARPER_ASSETS:
        sys.exit(f"prose: no pinned harper-cli for {key}; set HARPER_BIN")
    target, sha = HARPER_ASSETS[key]
    url = f"https://github.com/Automattic/harper/releases/download/v{HARPER_VERSION}/harper-cli-{target}.tar.gz"
    return fetch(url, sha, cache_dir() / f"harper-{HARPER_VERSION}", "harper-cli")


def vale_bin() -> Path:
    if os.environ.get("VALE_BIN"):
        return Path(os.environ["VALE_BIN"])
    key = platform_key()
    if key not in VALE_ASSETS:
        sys.exit(f"prose: no pinned vale for {key}; set VALE_BIN")
    target, sha = VALE_ASSETS[key]
    url = f"https://github.com/errata-ai/vale/releases/download/v{VALE_VERSION}/vale_{VALE_VERSION}_{target}.tar.gz"
    return fetch(url, sha, cache_dir() / f"vale-{VALE_VERSION}", "vale")


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"prose: git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


C_ESCAPES = {ord("a"): 7, ord("b"): 8, ord("t"): 9, ord("n"): 10, ord("v"): 11, ord("f"): 12,
             ord("r"): 13, ord('"'): 34, ord("\\"): 92}


def unquote_c(raw: bytes) -> bytes:
    """Undo git's C-style path quoting at the byte level (octal escapes, quotes, tabs)."""
    out, i = bytearray(), 0
    while i < len(raw):
        if raw[i] == 92 and i + 1 < len(raw):
            nxt = raw[i + 1]
            if 48 <= nxt <= 55 and i + 3 < len(raw):
                out.append(int(raw[i + 1:i + 4], 8))
                i += 4
                continue
            out.append(C_ESCAPES.get(nxt, nxt))
            i += 2
            continue
        out.append(raw[i])
        i += 1
    return bytes(out)


def diff_path(header: bytes) -> str | None:
    """Decode the path in a `+++ b/...` header (tab-terminated, maybe C-quoted)."""
    raw = header[4:].rstrip(b"\n")
    if raw.startswith(b'"'):
        raw = unquote_c(raw[1:raw.rfind(b'"')])
    else:
        raw = raw.split(b"\t", 1)[0]
    path = raw.decode("utf-8", "surrogateescape")
    return path[2:] if path.startswith("b/") else None


def changed_lines(diff_args: list[str]) -> dict[str, set[int]]:
    """Map each changed file to the line numbers the diff adds."""
    out = subprocess.run(["git", "-c", "core.quotePath=false", "diff", "--no-color", "--no-ext-diff",
                          "--unified=0", "--diff-filter=ACMR", *diff_args], capture_output=True)
    if out.returncode != 0:
        sys.exit(f"prose: git diff failed: {out.stderr.decode(errors='replace').strip()}")
    result: dict[str, set[int]] = {}
    current = None
    for line in out.stdout.split(b"\n"):
        if line.startswith(b"+++ "):
            current = diff_path(line)
            if current:
                result.setdefault(current, set())
        elif current and line.startswith(b"@@") and (m := HUNK.match(line.decode("utf-8", "replace"))):
            start, count = int(m.group(1)), int(m.group(2) or 1)
            result[current].update(range(start, start + count))
    return result


def wanted(path: str, cfg: dict) -> bool:
    name = path.rsplit("/", 1)[-1]
    if not any(fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(path, pat) for pat in cfg["include"]):
        return False
    return not any(fnmatch.fnmatch(path, pat) for pat in cfg["exclude"])


def ref_exists(ref: str) -> bool:
    return subprocess.run(["git", "rev-parse", "--verify", "-q", ref], capture_output=True).returncode == 0


def default_diff() -> list[str]:
    """Pick what to diff against when no --base is given.

    In GitHub Actions a pull_request checkout is a merge commit whose first
    parent is the base tip, and a push has the previous tip as HEAD^1, so
    `fetch-depth: 2` is enough history. Locally, diff the working tree
    against the merge base with origin/main.
    """
    if os.environ.get("GITHUB_ACTIONS") == "true":
        if ref_exists("HEAD^1"):
            return ["HEAD^1", "HEAD"]
        sys.exit("prose: need the parent commit; set fetch-depth: 2 on actions/checkout")
    for ref in (os.environ.get("PROSE_BASE"), "origin/main", "origin/master"):
        if ref and ref_exists(ref):
            # Merge base against the working tree: commits on this branch plus
            # staged and unstaged edits, so a pre-commit run sees pending text.
            return [git("merge-base", ref, "HEAD").strip()]
    sys.exit("prose: cannot find a base ref; pass --base or --all")


def vocabulary_words(root: Path, cfg: dict) -> list[str]:
    paths = cfg["vocabulary"]
    # Words Harper should accept but Vale must not, because a Vale vocabulary
    # entry would also exempt it from term rules (bare "Quantive").
    words = list(cfg.get("harper_words", []))
    for rel in [paths] if isinstance(paths, str) else paths:
        path = root / rel
        if not rel or not path.is_file():
            continue
        for raw in path.read_text().splitlines():
            # "(?i)word" makes Vale accept any casing; Harper wants the bare word.
            word = raw.strip().removeprefix("(?i)")
            # Harper takes literal words; regex entries are for Vale only.
            if word and not word.startswith("#") and not re.search(r"[\\\[\]()?*+|^$]", word):
                words.append(word)
    return words


def batches_with_unique_basenames(files: list[str]) -> list[list[str]]:
    """harper-cli reports only basenames, so never mix two files that share one."""
    batches: list[list[str]] = []
    for path in files:
        name = os.path.basename(path)
        for batch in batches:
            if all(os.path.basename(p) != name for p in batch):
                batch.append(path)
                break
        else:
            batches.append([path])
    return batches


def run_harper(files: list[str], root: Path, cfg: dict, src: Path) -> list[dict]:
    findings = []
    with tempfile.TemporaryDirectory() as tmp:
        dict_path = Path(tmp) / "dictionary.txt"
        dict_path.write_text("\n".join(vocabulary_words(root, cfg)) + "\n")
        cmd = [str(harper_bin()), "lint", "--no-color", "--quiet", "--format", "json",
               "--dialect", cfg["dialect"], "--user-dict-path", str(dict_path),
               "--file-dict-path", tmp]
        if cfg["harper_ignore"]:
            cmd += ["--ignore", ",".join(cfg["harper_ignore"])]
        for batch in batches_with_unique_basenames(files):
            by_name = {os.path.basename(p): p for p in batch}
            out = subprocess.run(cmd + batch, capture_output=True, text=True, cwd=src)
            start = out.stdout.find("[")
            if start < 0:
                if out.returncode != 0 and "Lints were found" not in out.stderr:
                    sys.exit(f"prose: harper failed: {out.stderr.strip()[:2000]}")
                continue
            for entry in json.loads(out.stdout[start:]):
                path = by_name.get(os.path.basename(entry["file"]), entry["file"])
                for lint in entry.get("lints", []):
                    match = lint.get("matched_text", "")
                    # IDs (U12, R05, v2) and initials (H. in H.264) are not words.
                    if lint["rule"] == "SpellCheck" and (re.search(r"\d", match) or len(match.rstrip(".")) < 2):
                        continue
                    findings.append({
                        "file": path, "line": lint["line"], "column": lint["column"],
                        "tool": "harper", "rule": lint["rule"], "message": lint["message"],
                        "match": match,
                        "suggestions": [x.removeprefix("Replace with: ").strip("“”") for x in lint.get("suggestions", [])],
                    })
    return findings


def run_vale(files: list[str], root: Path, src: Path) -> list[dict]:
    out = subprocess.run([str(vale_bin()), "--output=JSON", "--no-exit", f"--config={root / '.vale.ini'}", *files],
                         capture_output=True, text=True, cwd=src)
    if out.returncode != 0:
        sys.exit(f"prose: vale failed: {out.stderr.strip()[:2000]}")
    findings = []
    for path, alerts in (json.loads(out.stdout or "{}") or {}).items():
        for a in alerts:
            findings.append({
                "file": os.path.relpath(path, src) if os.path.isabs(path) else path,
                "line": a["Line"], "column": a["Span"][0], "tool": "vale", "rule": a["Check"],
                "message": a["Message"], "match": a.get("Match", ""),
                "suggestions": a.get("Action", {}).get("Params") or [],
            })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", help="limit to these files or directories")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--all", action="store_true", help="check whole files, not just changed lines")
    mode.add_argument("--staged", action="store_true", help="check staged changes (pre-commit)")
    mode.add_argument("--base", help="diff against this ref (default: PR base or origin/main)")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    ap.add_argument("--install-only", action="store_true", help="download the pinned tools and exit")
    args = ap.parse_args()

    root = repo_root()
    cfg = load_config(root)
    if args.install_only:
        harper_bin()
        if cfg["vale"]:
            vale_bin()
        return 0

    if args.all:
        listed = git("ls-files", "--", *(args.paths or ["."])).splitlines()
        lines: dict[str, set[int] | None] = {p: None for p in listed}
    else:
        diff_args = ["--cached"] if args.staged else ([git("merge-base", args.base, "HEAD").strip()] if args.base else default_diff())
        lines = dict(changed_lines(diff_args + ["--", *args.paths]))
    targets = sorted(p for p in lines if wanted(p, cfg) and (args.staged or (root / p).is_file()))
    if not targets:
        if not args.json:
            print("prose: no Markdown changes to check")
        else:
            print("[]")
        return 0

    with tempfile.TemporaryDirectory() as staged_dir:
        src = root
        if args.staged:
            # Lint what will be committed (the index), not the working tree.
            src = Path(staged_dir)
            for path in targets:
                blob = subprocess.run(["git", "show", f":{path}"], capture_output=True, cwd=root)
                if blob.returncode != 0:
                    sys.exit(f"prose: cannot read staged {path}: {blob.stderr.decode().strip()}")
                (src / path).parent.mkdir(parents=True, exist_ok=True)
                (src / path).write_bytes(blob.stdout)
        findings = run_harper(targets, root, cfg, src)
        if cfg["vale"]:
            findings += run_vale(targets, root, src)
    findings = [f for f in findings if lines.get(f["file"]) is None or f["line"] in lines[f["file"]]]
    # Vale.Terms explains a casing miss better than Harper's spelling guess at the same spot.
    vale_spots = {(f["file"], f["line"], f["column"]) for f in findings if f["tool"] == "vale"}
    findings = [f for f in findings if not (f["rule"] == "SpellCheck" and (f["file"], f["line"], f["column"]) in vale_spots)]
    findings.sort(key=lambda f: (f["file"], f["line"], f["column"]))

    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            hint = f" -> {f['suggestions'][0]}" if f["suggestions"] else ""
            print(f"{f['file']}:{f['line']}:{f['column']}: {f['tool']}/{f['rule']}: {f['message']}{hint}")
        scope = "whole files" if args.all else "changed lines"
        print(f"prose: {len(findings)} finding(s) in {len(targets)} file(s), {scope}", file=sys.stderr)
        if findings:
            vocab = cfg["vocabulary"]
            vocab = vocab if isinstance(vocab, str) else (vocab[-1] if vocab else "")
            vocab = vocab or "a vocabulary file listed in .prose.toml"
            print(f"prose: fix the text, or add genuine project words to {vocab}", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
