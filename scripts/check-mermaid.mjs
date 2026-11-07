// Parse every ```mermaid block in the content pages with mermaid.parse.
// Mermaid renders in the browser, so a syntax error would only show there.
// Usage: node scripts/check-mermaid.mjs [file-or-folder ...]   (default: src/content/docs)
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

// mermaid imports DOMPurify, which needs a DOM; parsing does not, so stub it.
const purify = (await import('dompurify')).default;

purify.addHook = () => {};
purify.removeHook = () => {};
purify.removeHooks = () => {};
purify.sanitize = (text) => text;

const { default: mermaid } = await import('mermaid');

function collect(path) {
	if (statSync(path).isDirectory()) {
		return readdirSync(path).flatMap((name) => collect(join(path, name)));
	}

	return /\.mdx?$/.test(path) ? [path] : [];
}

const targets = process.argv.slice(2);

if (targets.length === 0) targets.push('src/content/docs');

const files = targets.flatMap(collect).sort();

let diagrams = 0;

let failures = 0;

for (const file of files) {
	const source = readFileSync(file, 'utf8');
	const pattern = /^[ \t]*```mermaid[^\n]*\n([\s\S]*?)^[ \t]*```/gm;

	for (const match of source.matchAll(pattern)) {
		diagrams += 1;

		try {
			await mermaid.parse(match[1]);
		} catch (error) {
			failures += 1;
			const line = source.slice(0, match.index).split('\n').length;

			console.log(`FAIL  ${file}:${line}  ${String(error.message ?? error).split('\n')[0]}`);
		}
	}
}

console.log(`\nSummary: ${files.length} files, ${diagrams} diagrams, ${failures} failures`);
process.exit(failures ? 1 : 0);
