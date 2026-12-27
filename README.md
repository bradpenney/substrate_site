# Substrate

The source of [substrate.bradpenney.io](https://substrate.bradpenney.io/): Brad Penney's articles on the
systems everything else runs on. GitOps, Kubernetes, containers, Linux, computer science, networking,
Python and dev tools, in one Astro site that replaces nine separate `exploring_*` ones.

```bash
npm ci
npm run build      # the real site, to dist/, with every check on links, old addresses and review marks
npm run preview    # everything, sign-in and narration included, on http://localhost:4472 (this network only)
npm run check      # the Worker's tests, and that every script and narration is up to date
python3 tools/launch.py   # what still stands between here and going live
```

| Where | What |
|---|---|
| `src/content/<section>/` | The articles. The path is the URL, and the URLs came from the old sites: don't rename one without a line in `public/_redirects` |
| `drafts/<section>/` | 120 articles the old sites never published. Never built. `DRAFTS.md` is the review queue |
| `tools/sections.py` | Which article belongs to which topic, in what order; also the PACE ladders. Writes `src/data/sections.json` |
| `src/data/routes.json` | Pathways and Day One sequences. The source: edit it here |
| `tools/convert.py` | The one-time move from MkDocs. Rerunning it overwrites `src/content`: not after cutover |
| `tools/redirects.py` | Every old address still lands (`--check` on a build, `--live` after a section's cutover) |
| `worker/` | Reading log and signed-in audio (`/api/*`). Its README has the Cloudflare set-up |
| `audio/script.mjs`, `audio/render.py` | Article to spoken script, script to MP3 |

## Publishing a draft

1. Brad reviews it. Nothing goes live without that.
2. Move it from `drafts/` to the same place in `src/content/`, and its images from `drafts/images/` to `public/images/`.
3. Fill in its front matter and add `reviewed: YYYY-MM-DD`. The build fails on a new article without one.
4. List it under a topic in `tools/sections.py` and run that with `--write`.
5. Narrate it (below), then `npm run build`.

## Narration

```bash
node audio/script.mjs --write k8s/essentials/pods              # by rule, from the article
cd audio && poetry run python render.py k8s/essentials/pods    # to MP3, and up to the bucket
```

To fix how one word is said, add it to `SAY_AS` in `audio/render.py`. To rewrite a passage for the ear,
edit the script and add `hand: true` to its front matter, so the rules leave it alone.

## Levels

Day One, Essentials, Efficiency. They give a reader somewhere to start. Everything is free.

## Licence

[MIT](LICENSE), the articles and figures included.
