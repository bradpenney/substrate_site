// Articles -> spoken scripts:  node audio/script.mjs [--write|--check] [section/slug ...]
//
// Turns an article's Markdown into what a narrator would read, by rule: nothing is added that the
// article doesn't say. Prose is read; a figure is read from its description; numbered notes on code are
// read with the line they explain; code itself is left to the page. Further reading, exercises, quick
// references and interview questions are skipped, being no use without the page in front of you.
//
// Scripts land in audio/scripts/<section>/<slug>.md, and audio/render.py speaks them. To polish one by
// hand, edit it and add `hand: true` to its front matter: it is then left alone, and render.py --check
// says when its article has moved on. Pronunciation of single words lives in render.py (SAY_AS).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { unified } from 'unified';
import remarkParse from 'remark-parse';
import remarkGfm from 'remark-gfm';
import remarkDirective from 'remark-directive';
import remarkMath from 'remark-math';

const { sections } = JSON.parse(readFileSync('src/data/sections.json', 'utf8'));
const md = unified().use(remarkParse).use(remarkGfm).use(remarkDirective).use(remarkMath, { singleDollarTextMath: false });
const SKIP = /^(further reading|practice|quick reference|technical interview|prerequisites?$|what's next|what’s next|you've completed|exercise)/i;
const MARK = /\s*(?:#|\/\/|<!--|\/\*|--|;)?\s*\((\d+)\)!\s*(?:-->|\*\/)?\s*$/;
const SHELL = new Set(['bash', 'sh', 'shell', 'console', 'powershell', 'text', undefined, null]);
const NUM = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen'];
const list = new Intl.ListFormat('en');

const SYMBOL = {
  '|': 'pipe', '||': 'double pipe', '&&': 'double ampersand', '&': 'ampersand', '>': 'greater than', '>>': 'double greater than', '<': 'less than',
  '<<': 'double less than', '*': 'star', '**': 'double star', '.': 'dot', '..': 'dot dot', '...': 'dot dot dot', '/': 'slash', '//': 'double slash', '\\': 'backslash', '~': 'tilde', '$': 'dollar sign', '#': 'hash', '#!': 'shebang',
  '?': 'question mark', '!': 'exclamation mark', '^': 'caret', '+': 'plus', '-': 'dash', '--': 'dash dash', '=': 'equals', '==': 'double equals', '===': 'triple equals', '!=': 'not equal', '%': 'percent',
  '@': 'at sign', ':': 'colon', '::': 'double colon', ';': 'semicolon', '()': 'parentheses', '(': 'open parenthesis', ')': 'close parenthesis', '[]': 'square brackets', '[ ]': 'square brackets', '[[ ]]': 'double square brackets', '[[': 'double open bracket', '{}': 'curly braces', '{': 'open brace', '}': 'close brace', '[': 'open bracket', ']': 'close bracket',
  "'": 'single quote', '"': 'double quote', '`': 'backtick', ',': 'comma', '_': 'underscore', '<=': 'less than or equal', '>=': 'greater than or equal', '=~': 'equals tilde', '=>': 'fat arrow', '->': 'arrow', '&>': 'ampersand greater than', '2>': 'two greater than', '2>&1': 'two to ampersand one', '$?': 'dollar question mark', '$@': 'dollar at', '$#': 'dollar hash', '$*': 'dollar star', '$$': 'double dollar', '$0': 'dollar zero', '$!': 'dollar exclamation mark',
};
const letters = (s) => [...s].map((c) => (/[a-zA-Z]/.test(c) ? (c.toLowerCase() === 'a' ? 'eh' : c.toUpperCase()) : c)).join(' ');
const camel = (s) => s.replace(/([a-z0-9])([A-Z])/g, '$1 $2').replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2');

/** One word of code, as it would be said aloud. */
function sayWord(w) {
  if (w in SYMBOL) return SYMBOL[w];
  if (/^\d+(\.\d+){3}(\/\d+)?$/.test(w)) return w.replace(/\//, ' slash ').replace(/\./g, ' dot ');
  if (/^v?\d+(\.\d+)+$/.test(w)) return w.replace(/^v/, 'version ').replace(/\./g, ' point ');
  let m;
  if ((m = /^--([a-zA-Z][\w-]*)(?:[= ](.*))?$/.exec(w))) return `dash dash ${m[1].replace(/-/g, ' ')}${m[2] ? ` ${sayWord(m[2])}` : ''}`;
  if ((m = /^-([a-zA-Z]{1,4})$/.exec(w))) return `dash ${m[1].length < 4 ? [...m[1]].map((c) => (/[A-Z]/.test(c) && m[1].length === 1 ? `capital ${letters(c)}` : letters(c))).join(' ') : m[1]}`;
  if ((m = /^\$\{?(\w+)\}?$/.exec(w))) return `dollar ${sayWord(m[1])}`;
  if (/^[\w.-]+@[\w.-]+$/.test(w)) return w.split('@').map(sayWord).join(' at ');
  if (/^:\w+!?$/.test(w)) return `colon ${letters(w.slice(1).replace('!', ''))}${w.endsWith('!') ? ' bang' : ''}`;
  let s = w.replace(/^https?:\/\//, '').replace(/["'`;,]/g, '').replace(/\(\)$/, '').replace(/^~\//, 'home slash ');
  s = s.replace(/^\.\//, 'dot slash ').replace(/^\.(?=\w)/, 'dot ').replace(/^\//, 'slash ').replace(/\/$/, '').replace(/\//g, ' slash ')
    .replace(/(?<=[\w)])\.(?=\w)/g, ' dot ').replace(/=/g, ' equals ').replace(/:(?=\d)/g, ' port ').replace(/:/g, ' ').replace(/\*/g, ' star ')
    .replace(/<([^>]+)>/g, ' $1 ').replace(/[<>{}()[\]|&$\\^~!?#%@+]/g, ' ').replace(/_/g, ' ').replace(/(?<=\w)-(?=\w)/g, '-');
  return s.split(' ').filter(Boolean).map((x) => (/^[A-Z][A-Z0-9]+$/.test(x) ? x : camel(x))).join(' ');
}
/** Inline code. Something too symbolic to follow by ear is left for the page. */
function sayCode(v) {
  const t = v.trim().replace(/^(["'])(.*)\1$/, '$2') || v.trim();
  if (t in SYMBOL) return SYMBOL[t];
  if (/^[aA]$/.test(t)) return 'eh';
  if (/^https?:\/\/$/.test(t)) return t.startsWith('https') ? 'HTTPS' : 'HTTP';
  const words = t.split(/\s+/);
  const noise = (t.match(/[^\w\s./-]/g) ?? []).length;
  if (words.length > 7 || noise > 5 || (noise > 2 && noise > t.length / 4)) return spell(t);
  return words.map(sayWord).join(' ').replace(/\s+/g, ' ').trim() || null;
}
/** Short and symbolic, like \\d+ or users["alice"]: every mark by name. */
function spell(t) {
  const parts = t.match(/[A-Za-z0-9]+|&&|\|\||::|[^\sA-Za-z0-9]/g).filter((x) => !/["']/.test(x));
  if (parts.length > 8) return null;
  return parts.map((x) => (/^[A-Za-z0-9]/.test(x) ? (x.length === 1 ? letters(x) : camel(x)) : ({ '(': 'open paren', ')': 'close paren', '[': 'open bracket', ']': 'close bracket', '-': 'dash' }[x] ?? SYMBOL[x] ?? ''))).join(' ');
}
/** A line of shell short enough to say. */
function sayLine(line) {
  const t = line.replace(MARK, '').trim();
  if (!t || t.length > 42 || /[|{}()[\]\\^*;<>=]|\$\(/.test(t) || t.startsWith('#')) return null;
  return sayCode(t.replace(/\s+#.*$/, ''));
}

function sayMath(tex) {
  if (/\\begin|\\frac|\\sum|\\delta.*\\to|\\text/.test(tex)) return 'the formula on the page';
  return tex.replace(/\\left|\\right|\\,|\\;|\\ /g, ' ').replace(/\{,\}/g, ',').replace(/O\(([^()]*)\)/g, 'O of $1').replace(/([A-Z])\(([^()]*)\)/g, '$1 of $2').replace(/\\log_?\{?(\d*)\}?/g, (_, b) => (b ? `log base ${b} of ` : 'log '))
    .replace(/\^\{?2\}?(?!\d)/g, ' squared').replace(/\^\{?3\}?(?!\d)/g, ' cubed').replace(/\^\{([^}]*)\}|\^(\w)/g, (_, a, b) => ` to the ${a ?? b}`)
    .replace(/_\{?(\w+)\}?/g, ' $1').replace(/\\times/g, ' times ').replace(/\\cdot/g, ' times ').replace(/\\approx/g, ' is about ').replace(/\\geq?/g, ' is at least ').replace(/\\leq?/g, ' is at most ').replace(/\\to/g, ' to ').replace(/\\mid/g, ' such that ')
    .replace(/\\(Sigma|delta|alpha|epsilon|varepsilon|lambda|phi)/gi, ' $1 ').replace(/\\bmod/g, ' mod ').replace(/\\[a-zA-Z]+/g, ' ').replace(/[\\{}]/g, ' ').replace(/=/g, ' equals ').replace(/!/g, ' factorial').replace(/</g, ' is less than ').replace(/>/g, ' is greater than ')
    .replace(/(?<=[\w)]) *- *(?=[\w(])/g, ' minus ').replace(/\+/g, ' plus ').replace(/(\d)([a-z])\b/g, '$1 $2').replace(/\s+/g, ' ').trim();
}

/** Prose tidied for the ear. */
function tidy(s) {
  return s.replace(/\s+/g, ' ').replace(/\$([@*#?])/g, (_, c) => ` dollar ${{ '@': 'at', '*': 'star', '#': 'hash', '?': 'question mark' }[c]}`).replace(/C\+\+/g, 'C plus plus').replace(/\bO\(([^()]*)\)/g, 'O of $1').replace(/\b(\d+)ms\b/g, '$1 milliseconds').replace(/\b(\d+)x\b/g, '$1 times').replace(/(\w)=(\w)/g, '$1 equals $2')
    .replace(/https?:\/\/\S+/g, 'the address on the page')
    .replace(/^\s*[✓✅✔]\uFE0F?\s*$/u, 'yes').replace(/^\s*[❌✗✘]\uFE0F?\s*$/u, 'no')
    .replace(/#!(?=\/)/g, 'shebang ').replace(/(^|[\s(,])((?:\/[\w.-]+)+)(?=[\s,.;:)]|$)/g, (_, a, x) => `${a}${sayWord(x.replace(/\.$/, ''))}`)
    .replace(/\b(\w|\d+) - (\w|\d+)\b/g, '$1 minus $2').replace(/\s+-\s+/g, ', ')
    .replace(/,\s*(?:\.\.\.|…),?/g, ', and so on,').replace(/\.\.\.|…/g, ', ')
    .replace(/US\$(\d+)( million| billion)?/g, '$1$2 US dollars').replace(/\s*→\s*/g, (m, i, all) => ((all.match(/→/g).length > 1 && !/[;,]/.test(all)) || all.slice(0, i).split(/[.:;(]/).at(-1).trim().split(' ').length > 3 ? ', then ' : ' to ')).replace(/\s*[⇒↔]\s*/g, ' to ').replace(/←/g, ' from ').replace(/×/g, ' times ').replace(/≈\s*/g, 'about ').replace(/≥\s*/g, 'at least ').replace(/≤\s*/g, 'at most ').replace(/≠/g, ' is not ')
    .replace(/[✓✅✔❌✗✘⚠️🎉\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}️]/gu, '').replace(/\s*[—–]\s*(?=\D)/g, ', ').replace(/(\d)\s*[–—]\s*(\d)/g, '$1 to $2')
    .replace(/\be\.g\.,?/g, 'for example,').replace(/\bi\.e\.,?/g, 'that is,').replace(/\bvs\.?(?=\s)/g, 'versus').replace(/\betc\.(?=\s*[a-z(,])/g, 'and so on').replace(/\betc\./g, 'and so on.').replace(/and so on\.(?=\s*[),;:])/g, 'and so on')
    .replace(/(?<=[A-Za-z])\s*\/\s*(?=[A-Za-z])/g, (m, i, all) => (/\b(?:CI|TCP|I|N|A|TLS|and|client|read)$/i.test(all.slice(0, i)) ? ' ' : ' or '))
    .replace(/(?<=\d)\s*%/g, ' percent').replace(/\(\s*\)/g, '').replace(/\b(\d+)([KMG]i?B)\b/g, '$1 $2').replace(/\bGiB\b|\bGB\b/g, 'gigabytes').replace(/\bMiB\b|\bMB\b/g, 'megabytes').replace(/\bKiB\b|\bKB\b/g, 'kilobytes').replace(/\bms\b/g, 'milliseconds')
    .replace(/ \+ /g, ' plus ').replace(/(\d[KMG]?)\+(?=\W|$)/g, '$1 or more').replace(/\+/g, ' plus ').replace(/[*_|`~^]/g, ' ').replace(/ ?& ?/g, ' and ').replace(/[<>{}[\]\\#]/g, ' ').replace(/ = /g, ' equals ').replace(/=/g, ' ').replace(/"/g, '')
    .replace(/\s+([.,;:!?)])/g, '$1').replace(/([(])\s+/g, '$1').replace(/,\s*,/g, ',').replace(/([.!?]),/g, '$1').replace(/\(,\s*/g, '(').replace(/\(\s*[,.;]?\s*\)/g, '').replace(/([.:;,!?])\1+/g, '$1').replace(/\s+/g, ' ').trim();
}

function inline(node) {
  switch (node.type) {
    case 'text': return node.value;
    case 'inlineCode': return sayCode(node.value) ?? 'the expression on the page';
    case 'inlineMath': return sayMath(node.value);
    case 'break': return ' ';
    case 'image': case 'html': case 'footnoteReference': return '';
    case 'textDirective': return `:${node.name}${(node.children ?? []).map(inline).join('')}`;  // "10:30" parses as a directive
    case 'link': return (node.children ?? []).map(inline).join('').replace(/ \((Linux|Kubernetes|Computer Science|GitOps|Python|Networking|Dev Tools|Containers|C)\)$/, '');
    default: return (node.children ?? []).map(inline).join('');
  }
}
const say = (node) => tidy(inline(node));
const stop = (s) => (s && !/[.!?]\)?$/.test(s) ? `${s.replace(/[,;]$/, '')}${/:$/.test(s) ? '' : '.'}` : s);
const entities = (s) => s.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#39;/g, "'").replace(/&amp;/g, '&');
const label = (n) => { const l = n.children.find((c) => c.data?.directiveLabel); return l ? say(l) : n.attributes?.title ?? ''; };
const body = (n) => n.children.filter((c) => !c.data?.directiveLabel);
const words = (nodes) => nodes.reduce((n, c) => n + (['code', 'html'].includes(c.type) ? 0 : ['list', 'tabs', 'tab', 'grid', 'listItem'].includes(c.type) || c.children ? c.type === 'paragraph' ? say(c).split(' ').length : words(c.children) : 0), 0);

function blocks(nodes, out, depth = 0) {
  let skipping = 0;
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    if (n.type === 'heading') {
      if (skipping && n.depth > skipping) continue;
      skipping = 0;
      const h = say(n);
      if (SKIP.test(h)) { skipping = n.depth; continue; }
      out.push(`## ${stop(h)}`);
      continue;
    }
    if (skipping) continue;
    if (n.type === 'paragraph') {
      if (n.children.every((c) => c.type === 'image' || (c.type === 'text' && !c.value.trim()))) continue;
      const only = n.children.length === 1 && n.children[0].type === 'inlineCode';
      if (!only || sayCode(n.children[0].value)) out.push(stop(say(n)));
    } else if (n.type === 'code') {
      const lines = n.value.split('\n');
      const marks = lines.flatMap((l) => { const m = MARK.exec(l); return m ? [[+m[1], l]] : []; });
      if (marks.length) {
        let at = i + 1;
        while (nodes[at] && (nodes[at].type === 'code' || (nodes[at].type === 'paragraph' && nodes[at].children.every((c) => c.type === 'image')))) at++;
        const notes = nodes[at]?.type === 'list' && nodes[at].ordered ? nodes[at] : null;
        if (!notes) throw new Error(`no notes after the code block "${n.meta ?? lines[0]}"`);
        notes.spoken = true;
        for (const [k, l] of marks) {
          const item = notes.children[k - 1];
          if (!item) continue;
          const line = SHELL.has(n.lang) ? sayLine(l) : null;
          const note = item.children.filter((c) => c.type === 'paragraph').map((c) => stop(say(c))).join(' ');
          if (note) out.push(line ? `${stop(line[0].toUpperCase() + line.slice(1))} ${note}` : marks.length > 1 && !SHELL.has(n.lang) ? `Note ${NUM[k] ?? k}. ${note}` : note);
        }
      } else if (SHELL.has(n.lang) && n.lang !== 'text' && lines.filter((l) => l.trim()).length <= 2) {
        const said = lines.map(sayLine);
        if (said.every(Boolean)) out.push(said.map((s) => stop(s[0].toUpperCase() + s.slice(1))).join(' '));
      }
    } else if (n.type === 'list') {
      if (n.spoken) continue;
      const simple = n.children.every((li) => li.children.length === 1 && li.children[0].type === 'paragraph');
      if (simple) {
        const items = n.children.map((li) => stop(say(li.children[0]))).filter(Boolean);
        let run = [];
        for (const it of items) { run.push(it); if (run.join(' ').length > 280) { out.push(run.join(' ')); run = []; } }
        if (run.length) out.push(run.join(' '));
      } else for (const li of n.children) blocks(li.children, out, depth + 1);
    } else if (n.type === 'table') {
      const [head, ...rows] = n.children.map((r) => r.children.map((c) => say(c)));
      if (rows.length <= 9 && head.length <= 3) for (const r of rows) {
        const [a, ...rest] = r;
        out.push(stop(`${a}: ${rest.map((c, k) => (!c || /^\W*$/.test(c) ? '' : rest.length > 1 && head[k + 1] ? `${head[k + 1]}, ${c}` : c)).filter(Boolean).join('; ')}`));
      } else out.push(`The page has a table here, comparing ${list.format(head.filter(Boolean).map((h) => h.toLowerCase() === h || /^[A-Z]{2,}/.test(h) ? h : h[0].toLowerCase() + h.slice(1)))}.`);
    } else if (n.type === 'math') out.push('The formula is on the page.');
    else if (n.type === 'blockquote') blocks(n.children, out, depth + 1);
    else if (n.type === 'html') {
      const alt = /<img[^>]* alt="([^"]*)"/.exec(n.value)?.[1];
      if (alt) out.push(`In the figure: ${stop(tidy(sayAlt(entities(alt.replace(/^(Diagram|Figure): /, '')))))}`);
    } else if (n.type === 'containerDirective' && n.name === 'tabs') {
      const tabs = n.children.filter((c) => c.name === 'tab');
      const labels = tabs.map(label);
      // tabs that hold the same code in several languages, or for several systems: read the first
      const samey = tabs.length > 1 && tabs.every((t) => words(body(t)) < 45 || /^(python|javascript|go|rust|java|c\+\+|typescript|bash|macos|linux|windows|debian|fedora|rhel|ubuntu|docker|podman)/i.test(label(t)));
      if (samey) { out.push(`The page has versions of this for ${list.format(labels)}. This is the one for ${labels[0]}.`); const n0 = out.length; blocks(body(tabs[0]), out, depth + 1); if (out.length === n0) out.pop(); }
      else for (const [k, t] of tabs.entries()) { out.push(stop(labels[k])); blocks(body(t), out, depth + 1); }
    } else if (n.type === 'containerDirective' && n.name !== 'question') {
      const l = label(n);
      if (/prerequisite|before you start|part of|related article/i.test(l)) continue;
      const lead = { warning: 'A warning', danger: 'Danger', tip: 'A tip', success: '', info: '', abstract: '', example: 'An example', note: 'A note' }[n.name] ?? '';
      if (n.name !== 'grid') out.push(stop(lead && l ? `${lead}: ${l}` : l || lead));
      if (out.at(-1) === '') out.pop();
      blocks(body(n), out, depth + 1);
    } else if (['containerDirective', 'thematicBreak', 'definition', 'leafDirective'].includes(n.type)) continue;
    else throw new Error(`nothing says how to read a ${n.type}`);
  }
  return out;
}
/** A figure's description is plain text, with commands and paths in it unmarked. */
const sayAlt = (s) => s.split(' ').map((w) => {
  if (/^:([\w!]*)([,.;)]*)$/.test(w)) return w.replace(/^:/, 'colon ').replace('!', ' bang').trim();
  const [, a, x, b] = /^([("']*)(.*?)([)"',.;:]*)$/.exec(w); return /[/_=$@]|^-{1,2}\w|\w\.\w|[a-z][A-Z]/.test(x) && !/^\d[\d.,]*$/.test(x) ? `${a}${sayWord(x)}${b}` : w; }).join(' ');

export function script(id, place) {
  const text = readFileSync(`src/content/${id}.md`, 'utf8');
  const [head, ...rest] = text.slice(4).split('\n---\n');
  const heading = JSON.parse(/^heading: (.*)$/m.exec(head)[1]);
  const out = blocks(md.parse(rest.join('\n---\n')).children, []);
  // a heading with nothing under it says nothing
  const kept = out.filter((b, i) => b && !(b.startsWith('## ') && (!out[i + 1] || out[i + 1].startsWith('## '))));
  const intro = `Substrate. ${place.section}, ${place.topic}. ${stop(tidy(heading.replace(/`/g, '')))}`;
  return `---\ntitle: ${JSON.stringify(heading.replace(/`/g, ''))}\n---\n\n${[intro, '[pause 1]', ...kept].join('\n\n')}\n`;
}
/** Faults a listener would hear. */
export function lint(text) {
  const t = text.split('\n---\n').slice(1).join('');
  return [...t.matchAll(/[`*_{}<>|\\=^~$→]|https?:|\]\(|:::|undefined\.$/gm)].map((m) => t.slice(Math.max(0, m.index - 30), m.index + 30).replace(/\n/g, ' '));
}

const PLACES = Object.entries(sections).flatMap(([k, s]) => s.topics.flatMap((t) => t.pages.map((p) => [p.startsWith('/') ? p.slice(1) : `${k}/${p}`, { section: s.name, topic: t.name }])));
if (import.meta.main) {
  const args = process.argv.slice(2), only = args.filter((a) => !a.startsWith('--'));
  let bad = 0, n = 0, total = 0;
  for (const [id, place] of PLACES) {
    if (only.length && !only.includes(id)) continue;
    const f = `audio/scripts/${id}.md`;
    if (existsSync(f) && /^hand: true$/m.test(readFileSync(f, 'utf8').split('\n---\n')[0])) continue;
    let text;
    try { text = script(id, place); } catch (e) { console.log(`${id}: ${e.message}`); bad++; continue; }
    for (const l of lint(text)) { console.log(`${id}: unspeakable: ${l}`); bad++; }
    n++; total += text.split(/\s+/).length;
    if (args.includes('--write')) { mkdirSync(dirname(f), { recursive: true }); writeFileSync(f, text); }
    else if (args.includes('--check') && (!existsSync(f) || readFileSync(f, 'utf8') !== text)) { console.log(`${id}: its script is out of date (node audio/script.mjs --write ${id}, then render it)`); bad++; }
  }
  console.log(`scripts: ${n}, ${total} words, about ${(total / 150 / 60).toFixed(1)} hours; ${bad} faults`);
  process.exit(bad ? 1 : 0);
}
