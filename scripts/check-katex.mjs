// Check every KaTeX formula in the content pages.
// rehype-katex renders a broken formula as red error text without failing the
// build, so this script renders each math node with throwOnError and reports it.
// Usage: node scripts/check-katex.mjs [file-or-folder ...]   (default: src/content/docs)
import katex from 'katex';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import remarkMdx from 'remark-mdx';
import remarkParse from 'remark-parse';
import { unified } from 'unified';
import { visit } from 'unist-util-visit';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

function collect(path) {
	if (statSync(path).isDirectory()) {
		return readdirSync(path).flatMap((name) => collect(join(path, name)));
	}

	return /\.mdx?$/.test(path) ? [path] : [];
}

const targets = process.argv.slice(2);

if (targets.length === 0) targets.push('src/content/docs');

const files = targets.flatMap(collect).sort();

const parser = unified().use(remarkParse).use(remarkMdx).use(remarkGfm).use(remarkMath);

let formulas = 0;

let failures = 0;

for (const file of files) {
	const source = readFileSync(file, 'utf8').replace(/^---\n[\s\S]*?\n---\n/, (m) =>
		'\n'.repeat(m.split('\n').length - 1),
	);

	const tree = parser.parse(source);

	visit(tree, ['math', 'inlineMath'], (node) => {
		formulas += 1;

		try {
			katex.renderToString(node.value, {
				displayMode: node.type === 'math',
				throwOnError: true,
				strict: 'ignore',
			});
		} catch (error) {
			failures += 1;
			const line = node.position?.start.line ?? '?';

			console.log(`FAIL  ${file}:${line}  ${error.message.split('\n')[0]}`);
		}
	});
}

console.log(`\nSummary: ${files.length} files, ${formulas} formulas, ${failures} failures`);
process.exit(failures ? 1 : 0);
