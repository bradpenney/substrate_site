// @ts-check
import { defineConfig } from 'astro/config';
import expressiveCode from 'astro-expressive-code';
import { pluginLineNumbers } from '@expressive-code/plugin-line-numbers';
import remarkDirective from 'remark-directive';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { pluginAnnotations } from './src/plugins/ec-annotations.mjs';
import remarkBlocks from './src/plugins/remark-blocks.mjs';
import rehypeSlugs from './src/plugins/rehype-slugs.mjs';
import { HOST } from './src/data/site.mjs';

export default defineConfig({
  site: `https://${HOST}`,
  trailingSlash: 'always',
  integrations: [
    expressiveCode({
      themes: ['github-dark-dimmed'],
      shiki: { langAlias: { bnf: 'txt', pycon: 'python' } },
      plugins: [pluginLineNumbers(), pluginAnnotations()],
      defaultProps: { showLineNumbers: false, wrap: false, overridesByLang: { 'python,go,rust,cpp,c,java,javascript,yaml,dockerfile': { showLineNumbers: true } } },
      styleOverrides: {
        borderRadius: '4px',
        borderColor: '#2f3b4b',
        codeBackground: '#10161f',
        codeFontFamily: "'IBM Plex Mono', ui-monospace, monospace",
        codeFontSize: '0.875rem',
        codeLineHeight: '1.6',
        uiFontFamily: "'IBM Plex Sans', system-ui, sans-serif",
        lineNumbers: { foreground: '#8b98a8' },
        frames: {
          editorTabBarBackground: '#1a2330', editorActiveTabBackground: '#10161f', editorActiveTabIndicatorTopColor: '#f0b44c',
          editorTabBarBorderBottomColor: '#2f3b4b', terminalTitlebarBackground: '#1a2330', terminalBackground: '#10161f',
          terminalTitlebarBorderBottomColor: '#2f3b4b', frameBoxShadowCssValue: 'none',
        },
      },
    }),
  ],
  markdown: {
    smartypants: false,  // it turns the -- of a command-line flag into a dash
    remarkPlugins: [remarkDirective, remarkBlocks, [remarkMath, { singleDollarTextMath: false }]],
    rehypePlugins: [rehypeSlugs, rehypeKatex],
  },
});
