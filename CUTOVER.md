# Going live, and moving each old site

## Once, before anything is public

1. `python3 tools/launch.py` says what's left.
2. Private GitHub repo `bradpenney/substrate_site`, pushed to main.
3. Cloudflare set-up, `worker/README.md`: database, bucket, sign-in, and the two values in `wrangler.jsonc`.
4. Workers & Pages, Create, connect the repo. Build command `npm run build`, deploy command `npx wrangler deploy`.
5. Custom domain `substrate.bradpenney.io` on the Worker.
6. Upload the narration: `cd audio && poetry run python render.py --upload-only`.
7. Search Console: add `substrate.bradpenney.io`, submit `/sitemap.xml`. Save the old sites' figures first.
8. Push the simplified bradpenney.io (it links here, and redirects its old pathway, deep dive and Day One pages here). Not before
   step 5 works: until then those links go nowhere.

The old sites keep running, and every page here names its old one as the original, so nothing competes.

## Each wave

Order: gitops and c; then containers, networking, python, tools; then cs, linux, k8s.
Leave a couple of weeks after the first wave to see that search follows.

1. No edits to the old site from here on. `python3 tools/redirects.py --refresh`, then `npm run build`.
2. Redirect rule (Rules, Redirect Rules, bradpenney.io zone). One rule serves every wave; add the new hosts to its list.
   - When (custom filter expression): `http.host in {"gitops.bradpenney.io" "c.bradpenney.io"}`
   - Then: Dynamic, 301, preserve query string off (the address already carries it):
     `wildcard_replace(http.request.full_uri, "http*://*.bradpenney.io/*", "https://substrate.bradpenney.io/${2}/${3}")`
3. DNS: replace each host's CNAME to bradpenney.github.io with a proxied `AAAA 100::`. The rule only sees proxied hosts.
4. `python3 tools/redirects.py --live gitops c`: every old address, for real.
5. Add the hosts to `MOVED` in `src/data/site.mjs`, build, push.
6. Search Console, old property: Change of Address.
7. Archive the old repo.

**Undo:** put the CNAME back (DNS only) and take the host out of the rule and `MOVED`. Do step 7 last for that reason.
Permanent redirects stay cached in browsers that already followed one.
