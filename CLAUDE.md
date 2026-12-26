# Substrate

Read README.md first. Writing standards: `../exploring_standards/core.md`, then its `sites/<site>.md` for the
section you're in. Published pages never state who a level is aimed at, or why the site exists as a strategy.

- **Never publish what Brad hasn't reviewed.** `reviewed:` dates are his to give: never add one yourself.
- **Git:** discuss, and get Brad's yes, before every commit, push, PR or merge. `-s -S`, a subject under ten
  words, and an `Assisted-by: Claude Code` trailer, never Co-Authored-By.
- **Never break an address.** Old URLs and heading anchors keep working (`tools/redirects.py --check`).
- PACE ladders are Brad's own or approved by him, and never describe his homelab's real recovery steps.
- There are three levels. A paid fourth one, Mastery, was dropped: don't mention or tease it.
- Rendering narration is slow and this machine also runs the homelab cluster: use `audio/render_all.sh`, which does one article at a time under a memory cap. Never run two, or anything heavy beside it (Brad, 2026-12-26: the server ran out of memory).
