// One-time import of the cross-section routes from bradpenney_io (its TypeScript data files) into
// src/data/routes.json, which is the source from then on.  node tools/collections.mjs --write
//   pathways   ordered routes that cross sections. A step that isn't a page here (an unpublished draft)
//              is dropped, and a phase left empty goes with it.
//   day one    each section's starting sequence, with its forks.
// Deep Dives aren't imported: a deep dive is an ordered series inside one section, which is a topic here.
import { existsSync, writeFileSync } from 'node:fs';
// What each Day One sequence gets you, said to the reader (the hub's own descriptions are planning notes)
const ABOUT = {
  containers: `You've been told to containerize something. These take you from nothing to a running container your team can use, whether you have one app or a monolith to split.`,
  k8s: `You've just been given access to a cluster. These take you to a deployed app you understand, with kubectl or with Helm.`,
  gitops: `You've inherited a cluster that Flux manages. These show you how to check a deploy, read what Flux is telling you, and make sense of its resources.`,
  linux: `You have a login and a server you're wary of breaking. These cover getting in, finding your way around, permissions, looking without touching, and reading logs.`,
  python: `You already know Bash and have a problem it's getting awkward for. These are just enough Python to solve it.`,
};
const from = new URL('../../bradpenney_io/code/app/', import.meta.url);
const { pathways } = await import(new URL('pathways/pathways.ts', from));
const { dayOneCollections } = await import(new URL('day-one/day-one.ts', from));
const id = (u) => { const m = /^https:\/\/([a-z0-9]+)\.bradpenney\.io\/(.*?)\/?$/.exec(u); return `${m[1]}/${m[2]}`; };
const live = (u) => existsSync(`src/content/${id(u)}.md`);
const out = { pathways: {}, start: {} };
for (const p of pathways.filter((p) => p.status === 'live')) {
  let at = 0;
  const phases = p.phases.map((ph) => {
    const steps = p.steps.slice(at, at += ph.steps).filter((s) => { const ok = live(s.url); if (!ok) console.log(`left out of ${p.slug}: ${s.title}`); return ok; });
    return { title: ph.title, blurb: ph.blurb, steps: steps.map((s) => ({ page: id(s.url), why: s.why, tldr: s.tldr })) };
  }).filter((ph) => ph.steps.length);
  if (at !== p.steps.length) throw new Error(`${p.slug}: phases don't cover its steps`);
  out.pathways[p.slug] = { title: p.title, tagline: p.tagline, description: p.description, intro: p.intro, outcomes: p.outcomes, phases };
}
const list = (steps = []) => steps.map((s) => { if (!live(s.url)) throw new Error(`not a page: ${s.url}`); return id(s.url); });
for (const d of dayOneCollections) {
  const key = id(d.siteUrl + '/').split('/')[0];
  out.start[key] = { about: ABOUT[key], path: list(d.path ?? d.intro), forks: (d.forks ?? []).map((f) => ({ title: f.title, path: list(f.steps) })) };
}
const text = JSON.stringify(out, null, 2) + '\n';
if (process.argv.includes('--write')) { writeFileSync('src/data/routes.json', text); console.log('wrote src/data/routes.json'); }
console.log(Object.entries(out.pathways).map(([k, p]) => `${k}: ${p.phases.reduce((n, x) => n + x.steps.length, 0)}`).join(', '), '|', Object.keys(out.start).join(' '));
