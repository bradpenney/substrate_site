# The old sites

All nine learning sites (gitops, c, containers, networking, python, tools, cs, linux, k8s) moved here on 2026-12-27. Their
addresses redirect, page by page, and their repos are archived.

- **How:** one Cloudflare redirect rule, "Old sites to Substrate", and a proxied `AAAA 100::` for each host, both set by
  `python3 tools/cutover.py`. The rule only sees proxied hosts, so don't delete those records.
- **What isn't a page any more** (old overviews, images, feeds) is in `public/_redirects`, written from `src/data/old_urls.json`.
- **Check:** `python3 tools/redirects.py --live` requests every old address for real. `npm run build` checks them against the build.
- **Undo a site:** unarchive its repo, `python3 tools/cutover.py <host> --undo --apply`, and take it out of `MOVED` in
  `src/data/site.mjs`. Browsers that already followed a permanent redirect remember it.
