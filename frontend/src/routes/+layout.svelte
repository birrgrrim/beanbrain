<script lang="ts">
	import '@fontsource/sofia-sans/400.css';
	import '@fontsource/sofia-sans/600.css';
	import '@fontsource/sofia-sans/700.css';
	import '@fontsource/sofia-sans-condensed/800.css';
	import '../app.css';

	import { beforeNavigate } from '$app/navigation';
	import { page, updated } from '$app/state';
	import { api } from '#lib/api.ts';
	import Logo from '#lib/components/Logo.svelte';
	import { i18n, t } from '#lib/i18n.svelte.ts';
	import { store, toast } from '#lib/store.svelte.ts';

	let { children } = $props();

	store.load();

	$effect(() => {
		document.documentElement.lang = i18n.language;
	});

	let stale = $state(false);
	const checkBackups = () =>
		api.backups().then(
			(status) => (stale = status.stale),
			() => {}
		);
	checkBackups();

	// Opened from the home screen, the site has no reload button. Move to a new version on a tap.
	beforeNavigate(({ willUnload, to }) => {
		if (updated.current && !willUnload && to?.url) location.href = to.url.href;
	});

	const here = (path: string) => (page.url.pathname === path ? 'page' : undefined);

	async function undo() {
		const action = toast.undo;
		toast.hide();
		try {
			await action?.();
		} catch (error) {
			toast.say(t('failed', (error as Error).message));
		}
		await store.load();
	}
</script>

<!-- The phone keeps the page open for days, and the other person may have changed something. -->
<svelte:document
	onvisibilitychange={() => {
		if (document.visibilityState !== 'visible') return;
		store.load();
		checkBackups();
		updated.check().catch(() => {});
	}}
/>

<header>
	<div class="w">
		<a class="brand" href="/"><Logo /><b>BeanBrain</b></a>
		<nav aria-label={t('pages')}>
			<a href="/" aria-current={here('/')}>{t('home')}</a>
			<a href="/all" aria-current={here('/all')}>{t('all')}</a>
		</nav>
	</div>
</header>

<main>
	{#if store.status === 'ready'}
		{@render children()}
	{:else}
		<div class="w">
			<section>
				{#if store.status === 'failed'}
					<h1>{t('offline')}</h1>
					<div class="acts"><button class="fill" onclick={() => store.load()}>{t('retry')}</button></div>
				{:else}
					<p class="mute">{t('loading')}</p>
				{/if}
			</section>
		</div>
	{/if}
</main>

<footer>
	<div class="w mute">
		{#if stale}<p role="alert">{t('backupStale')}</p>{/if}
		<div class="foot">
			<a href="/settings">{t('settings')}</a>
			<div role="group" aria-label={t('language')}>
				<button aria-pressed={i18n.language === 'uk'} lang="uk" title="Українська" onclick={() => (i18n.language = 'uk')}>УКР</button>
				<button aria-pressed={i18n.language === 'en'} lang="en" title="English" onclick={() => (i18n.language = 'en')}>ENG</button>
			</div>
		</div>
	</div>
</footer>

<div class={['toast', toast.text && 'shown']} role="status">
	{#if toast.text}
		<span>{toast.text}</span>
		{#if toast.undo}<button onclick={undo}>{t('undo')}</button>{/if}
	{/if}
</div>

<style>
	header .w {
		display: flex;
		align-items: center;
		height: 64px;
	}
	.brand {
		display: flex;
		align-items: center;
		gap: 10px;
		text-decoration: none;
	}
	.brand b {
		font: 800 24px var(--display);
	}
	nav {
		margin-left: auto;
		display: flex;
		gap: 4px;
	}
	nav a {
		padding: 10px 16px;
		min-height: 44px;
		border-radius: 22px;
		text-decoration: none;
		font-weight: 600;
		line-height: 24px;
	}
	nav a[aria-current] {
		background: var(--ink);
		color: var(--bg);
	}
	footer {
		margin-top: 44px;
		border-top: 1px solid var(--line);
		padding-block: 8px;
	}
	.foot {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}
	footer button {
		border: 0;
		padding: 0 10px;
		background: none;
		color: var(--mute);
		font-weight: 400;
	}
	footer button[aria-pressed='true'] {
		background: none;
		color: var(--ink);
		font-weight: 700;
	}
	footer button:last-child {
		margin-right: -10px;
	}
	footer a {
		display: inline-block;
		padding-block: 10px;
	}
	.toast {
		display: none;
		position: fixed;
		left: 50%;
		bottom: 24px;
		transform: translateX(-50%);
		background: var(--ink);
		color: var(--bg);
		border-radius: 26px;
		padding: 4px 8px 4px 20px;
		min-height: 52px;
		align-items: center;
		gap: 8px;
		width: max-content;
		max-width: calc(100vw - 32px);
		z-index: 5;
	}
	.toast.shown {
		display: flex;
	}
	.toast button {
		border: 0;
		text-decoration: underline;
		padding: 0 12px;
	}
	@media (max-width: 700px) {
		nav {
			position: fixed;
			inset: auto 0 0;
			background: var(--bg);
			border-top: 1px solid var(--line);
			padding: 10px 12px calc(10px + env(safe-area-inset-bottom));
			z-index: 4;
		}
		nav a {
			flex: 1;
			text-align: center;
		}
		footer {
			padding-bottom: calc(84px + env(safe-area-inset-bottom));
		}
		.toast {
			bottom: calc(84px + env(safe-area-inset-bottom));
		}
	}
</style>
