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
  s = s.replace(/^\.\//, 'dot slash ').replace(/(^|[\s/])\.(?=\w)/g, '$1dot ').replace(/^\//, 'slash ').replace(/\/$/, '').replace(/\//g, ' slash ')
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
  return s.replace(/\s+/g, ' ').replace(/\b(\d+) ?([KMGT])i?B\+/g, (_, n, u) => `${n} ${{ K: 'kilo', M: 'mega', G: 'giga', T: 'tera' }[u]}bytes or more`).replace(/\$([@*#?])/g, (_, c) => ` dollar ${{ '@': 'at', '*': 'star', '#': 'hash', '?': 'question mark' }[c]}`).replace(/C\+\+/g, 'C plus plus').replace(/\bO\(([^()]*)\)/g, 'O of $1').replace(/\b(\d+)ms\b/g, '$1 milliseconds').replace(/\b(\d+)x\b/g, '$1 times').replace(/(\w)=(\w)/g, '$1 equals $2')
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

/** Tables whose columns are separate lists: read down each column, not across. */
const COLUMNS = {
  'pros|cons': ['Here are some of the pros.', 'And some of the cons.'],
  'safe (read-only)|dangerous (modifies)': ['These are safe, because they only read.', 'And these are dangerous, because they change something.'],
  'cross-examine|skip it': ['These are worth cross-examining.', 'And these you can skip.'],
};
/** First columns that don't name a kind of thing: how to introduce the table. */
const LEADS = {
  'what you did': 'Here is what you did, and the command for each.', 'who': 'Here is each one, and its meaning.', 'before gitops': 'Here is how things change, from before GitOps to with it.',
  'windows': 'Here are some things you may know from Windows, and the Linux equivalent of each.', 'active directory': 'Here are some things you may know from Active Directory, and the Linux equivalent of each.',
  'installed via': 'Where the binary lives depends on how it was installed.', 'consumed as': 'What happens on an update depends on how it is consumed.', 'from': 'Here is where each input leads, state by state.',
  'ingress': 'Here is each part of Ingress, and its counterpart in the Gateway API.', '#': 'Here are the checks, in order, and what to look for.', 'os': 'Here is what differs between operating systems.', 'rhel / fedora': 'Here are the names on RHEL and Fedora, then on Debian and Ubuntu, and what each one means.',
  "what you're looking for": 'Here is where to look, depending on what you want.', 'what you need': 'Here is what to use, depending on what you need.', 'what you need to match': 'Here is the right tool, depending on what you need to match.',
  'you need to...': 'Here is what to reach for, depending on what you need to do.', 'if you want to...': 'Here is what to use, depending on what you want to do.', "you're investigating...": 'Here is where to start, depending on what you are investigating.',
  'question being asked': 'Does containerizing it as it is answer the question? That depends on the question.', 'the message says': 'Here is what to add, depending on what the message says.', 'ls shows': 'Here is what the output of L S can show, and what each one means.',
};
/** Tables too wide or long to read aloud, described. */
const WHOLE = {
  'step|alice|bob|eve sees': 'The page has a table here, showing what Alice and Bob each do, step by step, and what Eve sees.',
  'from|nickel (+5¢)|dime (+10¢)|quarter (+25¢)': 'The page has a table here, showing where each coin leads from each state.',
  'context|variable expands?|word splitting?|globbing?': 'The page has a table here, showing what the shell expands, splits and globs in each context.',
  'big-o|n=10|n=100|n=1,000|n=1,000,000': 'The page has a table here, showing how the number of steps grows with the size of the input.',
  'pathtype|path: /app matches|doesn\'t match|notes': 'The page has a table here, showing what each path type matches.',
};
const ASPECT = /^(|feature|dimension|aspect|approach|situation|operation|error type)$/;
const plural = (w) => (/^(uid range|url of the page|part of the contract)$/i.test(w) ? { u: 'ranges of UID', url: 'URLs', p: 'parts of the contract' }[/^url/i.test(w) ? 'url' : w[0].toLowerCase()]
  : /(s|x|ch|sh)$/i.test(w) ? `${w}es` : /[^aeiou]y$/i.test(w) ? `${w.slice(0, -1)}ies` : /[A-Z]$/.test(w) ? `${w}s` : `${w}s`);
const lower = (h) => h.split(' ').map((w) => (/^\W?([A-Z][\w.-]*[A-Z0-9]|[A-Z]$)/.test(w) || /^(Python|Linux|Podman|Docker|Kubernetes|Pod)/.test(w) ? w : w.toLowerCase())).join(' ');
/** What a column tells you, as the end of "for each one, ...". */
const COLUMN = {
  'safe?': 'whether it is safe', safety: 'how safe it is', 'safety level': 'how safe it is', 'can be caught?': 'whether it can be caught', 'lives on': 'where it lives', 'sent by': 'who sends it', 'on failure': 'what happens when it fails',
  'use it for': 'what to use it for', use: 'what to use', allows: 'what it allows', checks: 'what it checks', maps: 'what it maps', matches: 'what it matches', match: 'what it matches', "doesn't match": "what doesn't match", carries: 'what it carries',
  'listens on (by default)': 'where it listens', avoid: 'what to avoid', 'persistent?': 'whether it persists', 'same origin?': 'whether that is the same origin', 'in the message': 'what it is in the message', 'reach for it when': 'when to reach for it',
  'if yes...': 'what a yes means', 'url it calls': 'the URL it calls', 'you interact with it?': 'whether you interact with it', 'question to ask': 'the question to ask', 'for files': 'what it does for files', 'for directories': 'what it does for directories',
  examples: 'some examples', commands: 'the commands', 'cumulative total': 'the running total', 'job': 'its job', 'add this': 'what to add', 'red flag': 'the red flag',
};
const column = (h, raw) => { if (COLUMN[raw]) return COLUMN[raw]; const l = lower(h.replace(/[?.]+$/, '')); return /^(what|when|why|how|where|who|which)\b/.test(l) ? l : `the ${l}`; };
/** A table is read with what it's about first, then a sentence or two for each row. */
function table(n, introduced) {
  const [head, ...rows] = n.children.map((r) => r.children.map((c) => { const s = say(c); return /[\p{L}\p{N}]/u.test(s) ? s : ''; }));
  const raw = n.children[0].children.map((c) => (c.children ?? []).map((x) => x.value ?? (x.children ?? []).map((y) => y.value).join('')).join('').trim().toLowerCase());
  const cap = (s) => s && s[0].toUpperCase() + s.slice(1);
  const columns = COLUMNS[raw.join('|')];
  if (columns) return columns.map((lead, k) => [lead, ...rows.map((r) => stop(cap(r[k]))).filter(Boolean)].join(' '));
  const [first, ...rest] = head;
  const long = rows.length > 9 || head.length > 3;
  const compares = ASPECT.test(raw[0]) && rest.length === 2 && !/^(command|flag|type|meaning|purpose|how|what|recommended|combining|example)/.test(raw[1]);
  const count = NUM[rows.length] ?? rows.length;
  const things = plural(first ? lower(first) : 'point');
  const tells = rest.map((h, k) => h && column(h, raw[k + 1])).filter(Boolean);
  const lead = LEADS[raw[0]];
  if (long) return [WHOLE[raw.join('|')] ?? (compares ? `The page has a table here, comparing ${list.format(rest)}.` : lead ? `The page has a table here. ${lead.replace(/^Here (is|are) /, 'It gives ')}`
    : `The page has a table here of ${count} ${things}. For each one, it gives ${list.format(tells)}.`)];
  const out = [];
  if (!introduced) out.push(LEADS[raw[0]] ?? (compares ? `Here is how ${rest[0]} and ${rest[1]} compare, point by point.` : `Here are ${count} ${things} and, for each one, ${list.format(tells)}.`));
  for (const [a, ...cells] of rows) {
    const said = cells.map((c, k) => (c && cells.length > 1 && head[k + 1] ? `${compares ? `for ${head[k + 1]}` : lower(head[k + 1]).replace(/\?$/, '')}, ${c}` : c)).filter(Boolean);
    if (a || said.length) out.push(stop(said.length ? `${a}: ${said.join('; ').replace(/\.;/g, ';')}` : a));
  }
  return out;
}

function blocks(nodes, out, depth = 0) {
  let skipping = 0;
  /** "With real values:" and then nothing: finish the thought, or leave it out. */
  const dangling = (where) => {
    const l = out.at(-1);
    if (!l || l.startsWith('#') || !/:$/.test(l)) return;
    if (l.split(' ').length < 5) out.pop(); else out.push(where);
  };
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
        else dangling('The command is on the page.');
      } else dangling(n.lang === 'text' || !n.lang ? 'The page shows it.' : 'The code is on the page.');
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
      out.push(...table(n, /:$/.test(out.at(-1) ?? '')));
    } else if (n.type === 'math') out.push('The formula is on the page.');
    else if (n.type === 'blockquote') blocks(n.children, out, depth + 1);
    else if (n.type === 'html') {
      const alt = /<img[^>]* alt="([^"]*)"/.exec(n.value)?.[1];
      if (alt) out.push(`In the figure: ${stop(tidy(sayAlt(entities(alt.replace(/^(Diagram|Figure): /, '')))))}`);
    } else if (n.type === 'containerDirective' && n.name === 'tabs') {
      const tabs = n.children.filter((c) => c.name === 'tab');
      const labels = tabs.map(label);
      const short = labels.map((l) => l.replace(/ \((recommended|default|quick start|windows quick start)\)$/i, ''));
      const told = tabs.map((c) => { const o = []; blocks(body(c), o, depth + 1); return o; });
      // the same program in several programming languages: read one. Anything else is read tab by tab.
      if (tabs.length > 1 && /^python\b/i.test(labels[0]) && /^(javascript|typescript|go)\b/i.test(labels[1])) {
        const langs = list.format(short.map((l) => l.split(',')[0]));
        out.push(told[0].length ? `The page has this in ${langs}. Here is the Python version.` : `The page has this in ${langs}.`, ...told[0]);
      } else if (told.every((o) => !o.length)) { if (tabs.length > 1) out.push(`The page has the details for ${list.format(short)}.`); }
      else {
        const own = /^(scenario|option|step|part|method|approach)\b/i.test(labels[0]);
        const system = labels.every((l) => /\b(linux|macos|mac|windows|rhel|debian|ubuntu|fedora|podman|docker|zsh|powershell)\b/i.test(l));
        if (system) out.push(`The page covers this for ${list.format(short)}.`);
        else if (!own && tabs.length > 1) out.push(short.every((l) => l.split(' ').length < 5 && !/[,:?;]/.test(l)) ? `There are ${NUM[tabs.length]} to cover here: ${list.format(short)}.` : `There are ${NUM[tabs.length]} to cover here.`);
        for (const [k, o] of told.entries()) {
          const at = k === 0 ? 'First' : k === tabs.length - 1 ? tabs.length > 2 ? 'Last' : 'Second' : 'Next';
          if (!o.length) out.push(`${system ? `For ${short[k]}` : short[k]}, the commands are on the page.`);
          else out.push(stop(own || tabs.length < 2 ? labels[k] : system ? `Now, for ${short[k]}` : `${at}: ${labels[k]}`), ...o);
        }
      }
    } else if (n.type === 'containerDirective' && n.name === 'question') {
      if (nodes[i - 1]?.name === 'question' || !/:$/.test(out.at(-1) ?? '')) continue;
      const names = [];
      for (let k = i; nodes[k]?.name === 'question'; k++) names.push(label(nodes[k]));
      out.push(names.some((l) => !l || /[?.]$/.test(l)) ? 'The page has them.' : `The page has an entry on each of these: ${list.format(names)}.`);
    } else if (n.type === 'containerDirective') {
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
  // a lead-in that a heading follows ends there
  kept.forEach((b, i) => { if (/:$/.test(b) && (kept[i + 1] ?? '## ').startsWith('## ')) kept[i] = b.replace(/:$/, '.'); });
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
