import { sveltekit } from '@sveltejs/kit/vite';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';
import pkg from './package.json' with { type: 'json' };

export default defineConfig({
	plugins: [sveltekit(), tailwindcss()],
	server: {
		port: 42002,
		strictPort: true,
		proxy: { '/api': 'http://127.0.0.1:42001', '/avatars': 'http://127.0.0.1:42001' },
	},
	define: {
		__APP_VERSION__: JSON.stringify(pkg.version),
	},
});
