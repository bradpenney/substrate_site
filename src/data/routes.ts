// Pathways (routes that cross sections) and each section's Day One sequence, joined to the articles they name.
import { getCollection } from 'astro:content';
import data from './routes.json';
import { SECTIONS, type Article } from './structure';
const all = new Map((await getCollection('pages')).map((p) => [p.id, p]));
const find = (id: string): Article => { const a = all.get(id); if (!a) throw new Error(`routes.json names ${id}, but there is no such page`); return a; };
const sectionOf = (id: string) => (id.startsWith('c/') ? 'cs' : id.split('/')[0]);

export const PATHWAYS = Object.entries(data.pathways).map(([slug, p]) => {
  const phases = p.phases.map((ph) => ({ ...ph, steps: ph.steps.map((s) => ({ ...s, article: find(s.page), section: sectionOf(s.page) })) }));
  const steps = phases.flatMap((ph) => ph.steps);
  return { slug, ...p, phases, steps, sections: [...new Set(steps.map((s) => s.section))].map((k) => SECTIONS[k].name) };
});
export type Pathway = (typeof PATHWAYS)[number];
/** The pathways an article is a stop on, with the stops either side. */
export const pathwaysOf = (a: Article) => PATHWAYS.flatMap((p) => {
  const i = p.steps.findIndex((s) => s.article.id === a.id);
  return i < 0 ? [] : [{ p, i, prev: p.steps[i - 1]?.article, next: p.steps[i + 1]?.article }];
});
export const START = Object.entries(data.start).map(([key, d]) => ({ key, section: SECTIONS[key], about: d.about,
  path: d.path.map(find), forks: d.forks.map((f) => ({ title: f.title, path: f.path.map(find) })) }));
/** `code` in the route data's one-line strings. */
export const inline = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/`([^`]+)`/g, '<code>$1</code>');
