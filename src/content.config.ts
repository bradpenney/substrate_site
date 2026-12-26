import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const pages = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content', generateId: ({ entry }) => entry.replace(/\.md$/, '') }),
  schema: z.object({
    title: z.string(),
    heading: z.string(),
    description: z.string(),
    date: z.string(),
    reviewed: z.string().optional(),   // the day Brad approved an article that the old sites never published (tools/audit.py)
    level: z.enum(['Day One', 'Essentials', 'Efficiency']),
  }),
});
export const collections = { pages };
