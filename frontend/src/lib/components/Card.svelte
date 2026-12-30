<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
	import { t } from '#lib/i18n.svelte.ts';
	import { judged, needsGrind, rating, store, summary, verdictText } from '#lib/store.svelte.ts';
	import Bag from './Bag.svelte';
	import Num from './Num.svelte';

	/** `brew` shows the grind, `buy` shows whether it was liked. */
	let { coffee, mode }: { coffee: Coffee; mode: 'brew' | 'buy' } = $props();
	const views = $derived(mode === 'buy' ? judged(coffee) : []);
	const next = $derived(mode === 'brew' ? store.next(coffee) : null);
</script>

<a
	class={['card', mode === 'brew' && coffee.opened_at && 'dark']}
	href="/coffees/{coffee.id}{mode === 'buy' ? '/taste' : ''}"
>
	<span class="photo"><Bag {coffee} /></span>
	<span class={['text', mode === 'buy' && 'wide']}>
		<h3>{coffee.name}</h3>
		{#each views as view (view.way)}<b class="verdict">{verdictText(view)}</b>{/each}
		<span class="mute">{summary(coffee)}</span>
		{#if mode === 'buy' && coffee.in_stock}<span class="home">{t('atHome')}</span>{/if}
	</span>
	{#if mode === 'brew' && store.setup && needsGrind(store.setup)}<span class="n">{#if next?.state === 'shifted'}≈{/if}<Num value={next?.value ?? null} />{#if next?.state}<i>{t(next.state)}</i>{/if}</span>{/if}
	<span class="foot">
		{#each views as { way, opinions } (way)}
			<span>
				{#if way}<span class="who">{way}:</span>{/if}
				{#each opinions as { name, rating } (name)}
					<span class="who">{name} <b>{rating ?? '–'}</b></span>
				{/each}
			</span>
		{:else}
			<span>
				{#each store.tasters as { id, name } (id)}
					<span class="who">{name} <b>{rating(coffee, id)?.rating ?? '–'}</b></span>
				{/each}
			</span>
		{/each}
	</span>
</a>

<style>
	.card {
		display: grid;
		grid-template-columns: 84px minmax(0, 1fr) auto;
		grid-template-rows: 1fr auto;
		gap: 4px 14px;
		align-items: start;
		border-radius: 18px;
		padding: 14px;
		text-decoration: none;
	}
	.card:not(.dark) {
		background: var(--soft);
	}
	.card:hover {
		outline: 2px solid var(--crema);
	}
	.photo {
		border-radius: 9px;
	}
	.text.wide {
		grid-column: 2/-1;
	}
	.verdict,
	.mute {
		display: block;
	}
	.n {
		font-size: 52px;
		line-height: 0.95;
	}
	.n i {
		display: block;
		font: 600 14px/1.4 'Sofia Sans', sans-serif;
	}
	.n {
		text-align: right;
	}
	.home {
		font-size: 15px;
		font-weight: 600;
	}
	.foot {
		grid-column: 1/-1;
		display: flex;
		flex-wrap: wrap;
		justify-content: space-between;
		gap: 2px 16px;
		margin-top: 8px;
		padding-top: 9px;
		border-top: 1px solid color-mix(in srgb, currentColor 20%, transparent);
		font-size: 15px;
	}
	.who {
		margin-right: 12px;
	}
</style>
