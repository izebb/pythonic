// @ts-check
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';
import { unified } from '@astrojs/markdown-remark';
import starlight from '@astrojs/starlight';
import starlightLinksValidator from 'starlight-links-validator';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import remarkMermaid from './src/plugins/remark-mermaid.mjs';
import rehypeBaseLinks from './src/plugins/rehype-base-links.mjs';

// Deployment: `SITE_URL=https://example.org BASE_PATH=/course npm run build`.
const SITE_URL = process.env.SITE_URL || undefined;

const BASE_PATH = process.env.BASE_PATH || undefined;

const DOCS_DIR = fileURLToPath(new URL('./src/content/docs/', import.meta.url));

/**
 * @typedef {{ number: number; slug: string; title: string }} Entry
 * @typedef {{
 *   parts: { number: number; dir: string; title: string; modules: Entry[] }[];
 *   capstones: { dir: string; title: string; items: Entry[] };
 * }} Curriculum
 */

/** @type {Curriculum} */
const curriculum = JSON.parse(
	readFileSync(new URL('./src/data/curriculum.json', import.meta.url), 'utf-8'),
);

/**
 * True if a content page exists for this slug (`<slug>.md(x)` or `<slug>/index.md(x)`).
 * @param {string} slug
 */
function pageExists(slug) {
	return ['.mdx', '.md', '/index.mdx', '/index.md'].some((suffix) =>
		existsSync(`${DOCS_DIR}${slug}${suffix}`),
	);
}

/**
 * True if a directory contains at least one Markdown/MDX page (recursively).
 * @param {string} dir
 */
function dirHasPages(dir) {
	const path = `${DOCS_DIR}${dir}`;

	if (!existsSync(path)) return false;

	return readdirSync(path, { recursive: true }).some((f) => /\.mdx?$/.test(String(f)));
}

/** @param {number} n */
const pad = (n) => String(n).padStart(2, '0');

/**
 * A one-element list with a sidebar link if the page exists, else an empty list.
 * @param {string} label
 * @param {string} slug
 */
function link(label, slug) {
	return pageExists(slug) ? [{ label, slug }] : [];
}

/**
 * Sidebar from `src/data/curriculum.json`; only pages that exist are listed.
 * @returns {NonNullable<import('@astrojs/starlight/types').StarlightUserConfig['sidebar']>}
 */
function buildSidebar() {
	/** @type {ReturnType<typeof buildSidebar>} */
	const sidebar = [];

	if (dirHasPages('start-here')) {
		sidebar.push({ label: 'Start here', items: [{ autogenerate: { directory: 'start-here' } }] });
	}

	for (const part of curriculum.parts) {
		const modules = part.modules.flatMap((mod) => {
			const base = `${part.dir}/${mod.slug}`;

			const items = [
				...link('Lesson', base),
				...link('Exercises', `${base}/exercises`),
				...link('Mini-project', `${base}/project`),
				...link('Cheat sheet', `${base}/cheatsheet`),
			];

			return items.length
				? [{ label: `${pad(mod.number)}. ${mod.title}`, collapsed: true, items }]
				: [];
		});

		const items = [...modules, ...link('Checkpoint', `${part.dir}/checkpoint`)];

		if (items.length) sidebar.push({ label: part.title, items });
	}

	const { capstones } = curriculum;

	const capstoneItems = [
		...link('Overview', capstones.dir),
		...capstones.items.flatMap((c) =>
			link(`${pad(c.number)}. ${c.title}`, `${capstones.dir}/${c.slug}`),
		),
	];

	if (capstoneItems.length) sidebar.push({ label: capstones.title, items: capstoneItems });

	const cheatGroups = [
		['python', 'Python'],
		['oop', 'OOP'],
		['dsa', 'Algorithms & data structures'],
		['data', 'Data'],
		['math', 'Math & statistics'],
		['ml', 'Machine learning'],
		['decisions', 'Decision guides'],
	];

	const cheatItems = [
		...link('Overview', 'cheatsheet'),
		...cheatGroups
			.filter(([dir]) => dirHasPages(`cheatsheet/${dir}`))
			.map(([dir, label]) => ({
				label,
				collapsed: true,
				items: [{ autogenerate: { directory: `cheatsheet/${dir}` } }],
			})),
		...link('ML workflow', 'cheatsheet/ml-workflow'),
		...link('Printable all-in-one', 'cheatsheet/printable'),
	];

	if (cheatItems.length) sidebar.push({ label: 'Cheat sheet', collapsed: true, items: cheatItems });

	sidebar.push(...link('Glossary', 'glossary'));

	return sidebar;
}

/** Static files in `public/` that the links validator must not treat as pages. */
const STATIC_PREFIXES = ['/data/', '/downloads/', '/generated/'];

const basePrefix = BASE_PATH ? `/${BASE_PATH.replace(/^\/+|\/+$/g, '')}` : '';

/**
 * True for links to static files, with or without the base path.
 * @param {{ link: string }} args
 */
function isStaticFileLink({ link }) {
	const path = basePrefix && link.startsWith(`${basePrefix}/`) ? link.slice(basePrefix.length) : link;

	return STATIC_PREFIXES.some((prefix) => path.startsWith(prefix));
}

// https://astro.build/config
export default defineConfig({
	site: SITE_URL,
	base: BASE_PATH,
	markdown: {
		// Astro 7 defaults to the Sätteri processor. remark/rehype plugins need `unified()`.
		processor: unified({
			remarkPlugins: [remarkMath, remarkMermaid],
			rehypePlugins: [rehypeKatex, [rehypeBaseLinks, { base: BASE_PATH ?? '/' }]],
		}),
	},
	integrations: [
		starlight({
			title: 'The Ultimate Python for Data Science & ML Guide',
			description:
				'A hands-on course from Python basics to data analysis and machine learning, with runnable examples, exercises, projects and cheat sheets.',
			customCss: ['katex/dist/katex.min.css', './src/styles/custom.css'],
			components: {
				Head: './src/components/overrides/Head.astro',
			},
			sidebar: buildSidebar(),
			plugins: [starlightLinksValidator({ exclude: isStaticFileLink })],
		}),
	],
});
