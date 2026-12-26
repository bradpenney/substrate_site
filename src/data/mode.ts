// What this build may show. A preview build (PREVIEW=1, npm run preview) shows drafts and sign-in;
// a real build never shows a draft, and shows sign-in only once wrangler.jsonc is filled in.
import { readFileSync } from 'node:fs';
export const PREVIEW = process.env.PREVIEW === '1';
const config = readFileSync('wrangler.jsonc', 'utf8').replace(/^\s*\/\/.*$/gm, '');
export const SIGNIN = PREVIEW || !config.includes('"TODO"');
