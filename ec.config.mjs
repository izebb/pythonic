// @ts-check
import { defineEcConfig } from '@astrojs/starlight/expressive-code';
import { pluginLineNumbers } from '@expressive-code/plugin-line-numbers';

// Frames (titles), text/line markers, ins/del markers and copy buttons are built in.
export default defineEcConfig({
	// First theme is the base; Starlight maps each to its `data-theme` by theme type.
	themes: ['github-dark', 'github-light'],
	plugins: [pluginLineNumbers()],
	defaultProps: {
		showLineNumbers: true,
		overridesByLang: {
			'text,txt,plaintext,bash,sh,shell,zsh,console,powershell,ps1,toml,ini': {
				showLineNumbers: false,
			},
		},
	},
});
