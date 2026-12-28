// The site's structure, from sections.json, joined to the articles it names.
import { getCollection, type CollectionEntry } from 'astro:content';
import data from './sections.json';

export interface Ladder { goal: string; rungs: string[]; draft?: boolean }
export interface Topic { slug: string; name: string; about: string; pages: string[]; pace?: Ladder }
export interface Section { name: string; colour: string; blurb: string; topics: Topic[] }
export const SECTIONS = data.sections as unknown as Record<string, Section>;
/** The layers, top to bottom, then what runs through all of them. */
export const LAYERS = ['gitops', 'k8s', 'containers', 'linux', 'cs'];
export const THROUGH = ['networking', 'python', 'tools'];
/** What all of it stands on. */
export const GROUND = 'security';

export type Article = CollectionEntry<'pages'>;
const id = (section: string, page: string) => (page.startsWith('/') ? page.slice(1) : `${section}/${page}`);
export const count = (s: Section) => s.topics.reduce((n, t) => n + t.pages.length, 0);

const all = new Map((await getCollection('pages')).map((p) => [p.id, p]));
export function articles(section: string, topic: Topic): Article[] {
  return topic.pages.map((p) => {
    const a = all.get(id(section, p));
    if (!a) throw new Error(`sections.json lists ${id(section, p)}, but there is no such page in src/content`);
    return a;
  });
}
/** Every article with its place: section, topic, position, and what is either side of it. */
export const PLACES = Object.entries(SECTIONS).flatMap(([section, s]) =>
  s.topics.flatMap((topic, t) => {
    const list = articles(section, topic);
    return list.map((article, i) => ({
      section, topic, article, position: i + 1, total: list.length,
      prev: list[i - 1] ?? null, next: list[i + 1] ?? null, nextTopic: list[i + 1] ? null : s.topics[t + 1] ?? null,
    }));
  }));
export const url = (a: Article) => `/${a.id}/`;
/** "Essentials", or "Essentials to Efficiency" when a topic spans levels. */
export function levels(list: Article[]) {
  const found = ['Day One', 'Essentials', 'Efficiency'].filter((l) => list.some((a) => a.data.level === l));
  return found.length > 1 ? `${found[0]} to ${found.at(-1)}` : found[0];
}
