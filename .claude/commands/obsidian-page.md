---
description: Create or update a work-stream page in Serhat's Obsidian vault (decisions + conclusion, links back to the repo)
---

Create or update an Obsidian page for a Tierpsy 2.0 work stream. `$ARGUMENTS` = page title
(e.g. `Codec benchmark`); if empty, ask which work stream.

**Vault:** `~/Documents/obsidian` (the real vault: lab notes, grants, EXP-xxx logs; a git repo,
remote `github.com/s3rhat/obsidian`, branch `main`). NOT `~/Documents` (empty stub vault).
**Location:** `~/Documents/obsidian/Tierpsy 2.0/<Title>.md`. Reference example:
`Tierpsy 2.0/Codec benchmark.md` — copy its structure.

## What goes in the page (keep it short, one page per work stream)
- Header lines in the vault's `###` style: project, repo path, results page / key file.
- `## Goal`, `## Conclusion (<date>)`, `## Design` (criteria fixed before scoring),
  `## Decision log / pitfalls` (the *why*, gotchas, things that look right but aren't),
  `## Running / next` as `- [ ]` tasks, `## Sharing` if a page is served.
- Link to repo files by path; link vault notes with `[[Note]]`.

## What stays OUT
- Do not mirror `PROGRESS.md`, `notes/`, CSVs, scripts or long number tables. The repo is the
  source of truth (it syncs via git); the page holds the conclusion, decisions and links.
- Never write tokens, passwords or ssh details. (The vault's git remote URL already contains a
  token in plain text; never print or copy it. Mask URLs in command output.)

## Steps
1. Read `PROGRESS.md` and the relevant `notes/*.md` first so the page matches the repo.
2. If the page exists, read it and edit it in place (update date, tick tasks, extend the log);
   otherwise create it. Use the date in the section heading when the conclusion changes.
3. Save, then in the vault: `git add "Tierpsy 2.0/<Title>.md" && git commit -m "<msg>"` with the
   attribution line from the session reminder, `git pull --no-rebase`, `git push`. Only commit
   the page(s) you touched; the vault holds unrelated notes. Commit/push only when Serhat has
   asked (or this command was invoked), and tell them what was pushed.
4. When a work-stream milestone is saved to `PROGRESS.md` ("save"/"checkpoint"), offer to
   refresh the matching Obsidian page.

Note: Obsidian Sync is not used; sync is the obsidian-git plugin (auto commit/push every 2 min,
only while Obsidian has `~/Documents/obsidian` open as its vault — currently it does not on this PC).
