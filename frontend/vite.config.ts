import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

const api = 'http://127.0.0.1:42001';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// Single-page app: the backend serves this page for every address.
			adapter: adapter({ fallback: '200.html' })
		})
	],
	server: {
		port: 42002,
		strictPort: true,
		proxy: { '/api': api, '/avatars': api, '/mcp': api }
	}
});
