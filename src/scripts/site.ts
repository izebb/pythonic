/**
 * Site-wide client script, loaded on every page through the `Head` override.
 *
 * 1. Mermaid: lazy-loads `mermaid` only if the page has `pre.mermaid` blocks,
 *    renders them with a theme that matches Starlight's light/dark mode,
 *    and re-renders when the user toggles the theme (`data-theme` on `<html>`).
 *    The original source stays in `data-mermaid-source`. Rendered SVGs are
 *    cached per theme, so a toggle after the first render is instant.
 * 2. Print: before printing, opens every `<details>` (hints and solutions) and
 *    switches to the light theme (code blocks and diagrams print dark-on-white).
 *    After printing, the previous state comes back.
 */

type MermaidApi = typeof import('mermaid').default;

type Theme = 'dark' | 'light';

const MERMAID_SELECTOR = 'pre.mermaid';

const svgCache = new WeakMap<HTMLElement, Partial<Record<Theme, string>>>();

let mermaidPromise: Promise<MermaidApi> | undefined;

let renderCount = 0;

let renderQueue: Promise<void> = Promise.resolve();

function currentTheme(): Theme {
	return document.documentElement.dataset.theme === 'light' ? 'light' : 'dark';
}

function otherTheme(theme: Theme): Theme {
	return theme === 'light' ? 'dark' : 'light';
}

function loadMermaid(): Promise<MermaidApi> {
	mermaidPromise ??= import('mermaid').then((module) => module.default);

	return mermaidPromise;
}

function mermaidBlocks(): HTMLElement[] {
	return [...document.querySelectorAll<HTMLElement>(MERMAID_SELECTOR)];
}

/** Shows the cached SVG for `theme`. Returns false if it is not cached yet. */
function showCached(block: HTMLElement, theme: Theme): boolean {
	const svg = svgCache.get(block)?.[theme];

	if (svg === undefined) return false;

	block.innerHTML = svg;
	block.dataset.mermaidTheme = theme;
	block.dataset.mermaidState = 'rendered';
	keepReadable(block);

	return true;
}

/** Smallest scale a diagram may shrink to (0.62 keeps 16 px labels at about 10 px). */
const MERMAID_MIN_SCALE = 0.62;

/**
 * Mermaid scales an SVG down to fit its box, which makes labels unreadable on
 * phones. Never shrink a diagram below MERMAID_MIN_SCALE of its natural width;
 * a wider diagram scrolls sideways inside `pre.mermaid` instead.
 */
function keepReadable(block: HTMLElement): void {
	const svg = block.querySelector<SVGSVGElement>('svg');

	if (!svg) return;

	const natural = Number.parseFloat(svg.style.maxWidth) || svg.viewBox.baseVal.width;

	if (natural > 0) svg.style.minWidth = `${Math.round(natural * MERMAID_MIN_SCALE)}px`;
}

/** Renders every block for `theme` into the cache. Shows it if `theme` is still current. */
async function renderTheme(theme: Theme): Promise<void> {
	const mermaid = await loadMermaid();

	mermaid.initialize({
		startOnLoad: false,
		securityLevel: 'strict',
		theme: theme === 'dark' ? 'dark' : 'default',
		fontFamily: 'inherit',
	});

	for (const block of mermaidBlocks()) {
		// Keep the original source so the diagram can be re-rendered later.
		block.dataset.mermaidSource ??= block.textContent ?? '';

		const cache = svgCache.get(block) ?? {};

		svgCache.set(block, cache);

		if (cache[theme] === undefined) {
			renderCount += 1;

			try {
				const { svg } = await mermaid.render(`mermaid-diagram-${renderCount}`, block.dataset.mermaidSource);

				cache[theme] = svg;
			} catch (error) {
				block.dataset.mermaidState = 'error';
				console.error('Mermaid render failed', error);
				continue;
			}
		}

		if (currentTheme() === theme) showCached(block, theme);
	}
}

/** Queues renders so two passes (e.g. fast theme toggles) never interleave. */
function queueRender(theme: Theme): Promise<void> {
	renderQueue = renderQueue.then(() => renderTheme(theme)).catch(console.error);

	return renderQueue;
}

function syncDiagramsToTheme(): void {
	const theme = currentTheme();

	const missing = mermaidBlocks().filter(
		(block) => block.dataset.mermaidTheme !== theme && !showCached(block, theme),
	);

	if (missing.length > 0) void queueRender(theme);
}

function initMermaid(): void {
	if (!document.querySelector(MERMAID_SELECTOR)) return;

	const theme = currentTheme();

	// Render the visible theme first, then pre-render the other theme in the background.
	void queueRender(theme).then(() => queueRender(otherTheme(theme)));

	const observer = new MutationObserver(syncDiagramsToTheme);

	observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
}

function initPrint(): void {
	let opened: HTMLDetailsElement[] = [];

	let themeBeforePrint: string | undefined;

	window.addEventListener('beforeprint', () => {
		opened = [...document.querySelectorAll('details')].filter((details) => !details.open);
		opened.forEach((details) => {
			details.open = true;
		});

		themeBeforePrint = document.documentElement.dataset.theme;

		if (themeBeforePrint !== 'light') {
			document.documentElement.dataset.theme = 'light';
			// Swap diagrams synchronously; the observer would run too late for some browsers.
			mermaidBlocks().forEach((block) => showCached(block, 'light'));
		}
	});

	window.addEventListener('afterprint', () => {
		opened.forEach((details) => {
			details.open = false;
		});
		opened = [];

		if (themeBeforePrint !== undefined && themeBeforePrint !== 'light') {
			document.documentElement.dataset.theme = themeBeforePrint;
		}

		themeBeforePrint = undefined;
	});
}

initMermaid();
initPrint();
