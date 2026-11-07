/**
 * Prefixes a path relative to `public/` with the site base URL.
 *
 * `withBase('generated/a.png')` gives `/generated/a.png` without a base
 * and `/course/generated/a.png` with `BASE_PATH=/course`.
 * Leading and trailing slashes on either part are handled.
 * Absolute URLs (`https://...`, `data:...`) pass through unchanged.
 */
export function withBase(path: string): string {
	if (/^[a-z][a-z\d+.-]*:/i.test(path) || path.startsWith('//')) return path;

	const base = import.meta.env.BASE_URL.replace(/\/+$/, '');

	const rest = path.replace(/^\/+/, '');

	return `${base}/${rest}`;
}
