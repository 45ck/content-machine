# Prose checks

`qa/lint-prose.sh` checks Markdown with two pinned, checksum-verified tools:

- [Harper](https://github.com/Automattic/harper) 3.2.0 for grammar and spelling. It is fast, offline and tuned for few false positives, and it understands Markdown, so code spans and fenced code are skipped.
- [Vale](https://github.com/errata-ai/vale) 3.27.0 for terminology only: the project vocabulary and the ontology's preferred terms.

Only lines that a change adds are reported, so existing text never blocks unrelated work.

```sh
qa/lint-prose.sh                  # branch commits and uncommitted edits vs origin/main
qa/lint-prose.sh --staged         # staged lines, as the pre-commit hook runs it
qa/lint-prose.sh --all docs/      # whole files
qa/lint-prose.sh --json           # one JSON object per finding, for agents
```

It needs Python 3.11 or newer. `--staged` lints the staged (index) version of each file and exits at once when no Markdown is staged.

Each finding reads `path:line:col: tool/Rule: message -> suggestion`. The first run downloads both tools into `~/.cache/prose-tools` (override with `PROSE_TOOLS_CACHE`, or point `HARPER_BIN` and `VALE_BIN` at existing binaries).

## When a finding is wrong

- A real project word (a tool, a name, a codec): add it to `.vale/styles/config/vocabularies/Local/accept.txt`. Words shared by all four 45ck content repos go in `Shared/accept.txt`, which is kept identical across them. One word per line; both Harper and Vale read these files. Vale enforces the exact capitalisation of names (`FFmpeg`, `glTF`); prefix ordinary words with `(?i)` so any casing is accepted.
- A word Harper should accept but Vale should still police (such as bare `Quantive`, which must be qualified): add it to `harper_words` in `.prose.toml`, because a Vale vocabulary entry would also exempt it from term rules.
- A noisy Harper rule: add its name to `harper_ignore_extra` in `.prose.toml`.
- A deprecated term: a repo style such as `.vale/styles/ContentFactory/Terms.yml` maps it to the preferred term from content-factory's `docs/ontology.md`.

`qa/lint-prose.sh`, `qa/prose/` and `Shared/accept.txt` are the same in every 45ck content repo; change them in all four together. Repo settings live in `.prose.toml` and `.vale.ini`.

## Hooks and CI

The pre-commit hook (`.pre-commit-config.yaml`, or Husky in content-machine) runs `qa/lint-prose.sh --staged` on commits that touch Markdown. CI runs `qa/lint-prose.sh` on Ubicloud for pull requests that change Markdown; it needs `fetch-depth: 2` so it can diff against the parent commit.
