// @ts-check
/**
 * Turns ```mermaid fenced code blocks into `<pre class="mermaid">source</pre>`.
 *
 * The output has no `<code>` child, so Expressive Code does not process it.
 * The client script in `src/scripts/site.ts` renders the diagram in the browser.
 */

/**
 * @typedef {import('mdast').Root} Root
 * @typedef {import('mdast').Nodes} Nodes
 */

/** @param {Nodes} node */
function visit(node) {
	if (!('children' in node)) return;

	node.children.forEach((child, index) => {
		if (child.type === 'code' && child.lang === 'mermaid') {
			// A custom mdast node; remark-rehype turns it into the element in `data`.
			const diagram = {
				type: 'mermaidDiagram',
				data: {
					hName: 'pre',
					hProperties: { className: ['mermaid', 'not-content'] },
					hChildren: [{ type: 'text', value: child.value }],
				},
			};

			node.children[index] = /** @type {any} */ (diagram);
		} else {
			visit(child);
		}
	});
}

export default function remarkMermaid() {
	/** @param {Root} tree */
	return (tree) => {
		visit(tree);
	};
}
