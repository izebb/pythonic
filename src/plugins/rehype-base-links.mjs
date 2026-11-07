// @ts-check
/**
 * Prefixes the Astro `base` to root-relative links in Markdown/MDX content.
 *
 * Authors write `/python-foundations/01-python-basics/` or `/data/sales.csv`.
 * With `BASE_PATH=/course` the built HTML gets `/course/python-foundations/...`.
 * Handles `<a href>` elements and `href` props of JSX components (e.g. `LinkCard`).
 * Runs before the links validator, so the validator sees the final URLs.
 */

/**
 * @typedef {import('hast').Root} Root
 * @typedef {import('hast').Nodes} Nodes
 * @typedef {import('mdast-util-mdx-jsx').MdxJsxFlowElementHast} MdxJsxFlowElementHast (adds MDX JSX nodes to hast types)
 */

/** @param {{ base?: string }} [options] */
export default function rehypeBaseLinks(options = {}) {
	const base = (options.base ?? '/').replace(/^\/+|\/+$/g, '');

	const prefix = `/${base}`;

	/** @param {unknown} href */
	const rewrite = (href) => {
		if (typeof href !== 'string') return href;

		if (!href.startsWith('/') || href.startsWith('//')) return href;

		if (href === prefix || href.startsWith(`${prefix}/`)) return href;

		return `${prefix}${href}`;
	};

	/** @param {Nodes} node */
	const visit = (node) => {
		if (node.type === 'element' && node.tagName === 'a') {
			node.properties.href = /** @type {string | undefined} */ (rewrite(node.properties.href));
		}

		if (node.type === 'mdxJsxFlowElement' || node.type === 'mdxJsxTextElement') {
			for (const attr of node.attributes) {
				if (attr.type === 'mdxJsxAttribute' && attr.name === 'href' && typeof attr.value === 'string') {
					attr.value = /** @type {string} */ (rewrite(attr.value));
				}
			}
		}

		if ('children' in node) node.children.forEach(visit);
	};

	/** @param {Root} tree */
	return (tree) => {
		if (base) visit(tree);
	};
}
