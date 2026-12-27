// Code annotations: a comment ending a line, `# (3)!`, becomes a numbered badge for item 3 of the ordered
// list after the block. remark-blocks pairs them and passes an id in the meta (annotations="note-2"); this
// plugin takes the markers out, so a copied block is clean, and draws the badges.
import { h, getClassNames } from '@expressive-code/core/hast';

export const MARK = /\s*(?:;|#|\/\/|--|<!--|\/\*)?\s*\((\d+)\)!\s*(?:-->|\*\/)?\s*$/;
const blocks = new WeakMap();

export function pluginAnnotations() {
  return {
    name: 'annotations',
    hooks: {
      preprocessCode: ({ codeBlock }) => {
        const id = codeBlock.metaOptions.getString('annotations');
        if (!id) return;
        const marks = new Map();
        codeBlock.getLines().forEach((line, i) => {
          const m = line.text.match(MARK);
          if (!m) return;
          marks.set(i, m[1]);
          line.editText(m.index, line.text.length, '');
        });
        blocks.set(codeBlock, { id, marks });
      },
      postprocessRenderedLine: ({ codeBlock, lineIndex, renderData }) => {
        const found = blocks.get(codeBlock);
        const n = found?.marks.get(lineIndex);
        if (!n) return;
        const line = renderData.lineAst;
        const code = line.children.find((c) => c.type === 'element' && getClassNames(c).includes('code')) ?? line;
        code.children.push(h('a', { class: 'annot', href: `#${found.id}-${n}`, 'aria-label': `Note ${n}`, 'data-n': n }));  // drawn by CSS, so selecting the code by hand doesn't copy it
      },
    },
  };
}
