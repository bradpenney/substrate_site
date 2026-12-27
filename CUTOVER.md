# Moving each old site

Substrate went live on 2026-12-26. The old sites not yet moved keep running, and every page here names its old one as the
original, so nothing competes.

## Each wave

Moved: gitops and c (2026-12-27).

Order: gitops and c; then containers, networking, python, tools; then cs, linux, k8s.
Leave a couple of weeks after the first wave to see that search follows.

1. No edits to the old site from here on. `python3 tools/redirects.py --refresh`, then `npm run build`.
2. `python3 tools/cutover.py containers networking` shows the changes; add `--apply` to make them. It adds the hosts to the one
   redirect rule ("Old sites to Substrate"), then
3. replaces each host's CNAME to bradpenney.github.io with a proxied `AAAA 100::`. The rule only sees proxied hosts.
   The script's header says which Cloudflare token permissions it needs.
4. `python3 tools/redirects.py --live gitops c`: every old address, for real.
5. Add the hosts to `MOVED` in `src/data/site.mjs`, build, push.
6. Search Console, old property: Change of Address.
7. Archive the old repo.

**Undo:** `python3 tools/cutover.py <hosts> --undo --apply`, and take the hosts out of `MOVED`. Do step 7 last for that reason.
Permanent redirects stay cached in browsers that already followed one.
