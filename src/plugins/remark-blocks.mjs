// Turns the content's directives into HTML.
//   :::tip[Title]  and the other callouts; {collapsed} or {open} makes one a <details>
//   ::::tabs + :::tab[Name]   alternatives; Enhance.astro turns them into a tab set, and without script
//                             they read one after another under their names
//   :::grid, :::recap         a set of short items
// A text directive (":word" in prose) is always a false positive here, so it goes back to being text.
import { visit, SKIP } from 'unist-util-visit';
import { MARK } from './ec-annotations.mjs';

const LABELS = {
  tip: 'Tip', warning: 'Warning', danger: 'Danger', info: 'Info', note: 'Note', question: 'Question', example: 'Example',
  abstract: 'Summary', success: 'Success', failure: 'Failure', quote: 'Quote',
};
const text = (value) => ({ type: 'text', value });
const el = (hName, children, hProperties = {}) => ({ type: 'paragraph', data: { hName, hProperties }, children });

function annotate(tree, file) {
  let k = 0;
  visit(tree, 'code', (node, index, parent) => {
    const marks = (node.value ?? '').split('\n').map((l) => l.match(MARK)?.[1]).filter(Boolean);
    if (!marks.length) return;
    // the list follows the block, or follows an output block or a screenshot shown in between
    let at = index + 1;
    const between = (n) => n?.type === 'code' || (n?.type === 'paragraph' && n.children.every((c) => c.type === 'image'));
    while (between(parent.children[at])) at++;
    const list = parent.children[at];
    const highest = Math.max(...marks.map(Number));
    if (list?.type !== 'list' || !list.ordered || list.children.length < highest) {
      throw new Error(`${file.path}:${node.position?.start.line}: code marks up to (${highest}) need an ordered list that long right after the block`);
    }
    const id = list.data?.hProperties?.id ?? `note-${++k}`;
    node.meta = `${node.meta ?? ''} annotations="${id}"`.trim();
    list.data = { ...list.data, hProperties: { className: ['annotations'], id } };
    list.children.forEach((item, i) => { item.data = { ...item.data, hProperties: { id: `${id}-${i + 1}` } }; });
  });
}

export default function remarkBlocks() {
  return (tree, file) => {
    annotate(tree, file);
    visit(tree, (node, index, parent) => {
      if (node.type === 'textDirective') {
        const inner = node.children?.length ? [text('['), ...node.children, text(']')] : [];
        parent.children.splice(index, 1, text(':' + node.name), ...inner);
        return [SKIP, index];
      }
      if (node.type === 'leafDirective') throw new Error(`${file.path}: unknown directive ::${node.name}`);
      if (node.type !== 'containerDirective') return;
      const { name } = node;
      const attrs = node.attributes ?? {};
      const label = node.children[0]?.data?.directiveLabel ? node.children.shift().children : null;
      if (['grid', 'recap', 'tabs'].includes(name)) {
        node.data = { hName: 'div', hProperties: { className: name === 'recap' ? ['grid', 'recap'] : [name] } };
        return;
      }
      if (name === 'tab') {
        if (!label) throw new Error(`${file.path}: a :::tab needs a [name]`);
        node.data = { hName: 'section', hProperties: { className: ['tab'] } };
        node.children.unshift(el('p', label, { className: ['tab-name'] }));
        return;
      }
      if (!(name in LABELS)) throw new Error(`${file.path}: unknown directive :::${name}`);
      const title = label ?? [text(LABELS[name])];
      const className = ['callout', `callout-${name}`];
      if ('collapsed' in attrs || 'open' in attrs) {
        node.data = { hName: 'details', hProperties: { className, open: 'open' in attrs || undefined } };
        node.children.unshift(el('summary', title));
      } else {
        node.data = { hName: 'aside', hProperties: { className } };
        node.children.unshift(el('p', title, { className: ['callout-title'] }));
      }
    });
  };
}
