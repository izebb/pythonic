// Fast MDX syntax check for content pages, without a full Astro build.
// Usage: node scripts/check-mdx.mjs <file-or-folder> [...]
// It compiles each page with the same remark plugins the site uses for parsing
// (GFM + math), so unescaped `{`, `}` or `<` and broken JSX fail here.
import { compile } from '@mdx-js/mdx';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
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
let failures = 0;
for (const file of files) {
	const source = readFileSync(file, 'utf8').replace(/^---\n[\s\S]*?\n---\n/, (m) =>
		'\n'.repeat(m.split('\n').length - 1),
	);
	try {
		await compile(source, { remarkPlugins: [remarkGfm, remarkMath] });
	} catch (error) {
		failures += 1;
		const where = error.place?.start ?? error.place ?? {};
		console.log(`FAIL  ${file}:${where.line ?? '?'}:${where.column ?? '?'}  ${error.reason ?? error.message}`);
	}
}
console.log(`\nSummary: ${files.length} MDX files compiled, ${failures} failures`);
process.exit(failures ? 1 : 0);
