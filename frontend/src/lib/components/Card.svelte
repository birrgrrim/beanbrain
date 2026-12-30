<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
	import { t } from '#lib/i18n.svelte.ts';
	import { rating, store, summary, verdictText } from '#lib/store.svelte.ts';
	import Beans from './Beans.svelte';
	import Bag from './Bag.svelte';
	import Num from './Num.svelte';

	/** `brew` shows the grind, `buy` shows whether it was liked. */
	let { coffee, mode }: { coffee: Coffee; mode: 'brew' | 'buy' } = $props();
	const next = $derived(mode === 'brew' ? store.next(coffee) : null);
</script>

<a
	class={['card', mode === 'brew' && coffee.opened_at && 'dark']}
	href="/coffees/{coffee.id}{mode === 'buy' ? '/taste' : ''}"
>
	<span class="photo"><Bag {coffee} /></span>
	<span class={['text', mode === 'buy' && 'wide']}>
		<h3>{coffee.name}</h3>
		{#if mode === 'buy'}<b class="verdict">{verdictText(coffee)}</b>{/if}
		<span class="mute">{summary(coffee)}</span>
		{#if mode === 'buy' && coffee.in_stock}<span class="home">{t('atHome')}</span>{/if}
	</span>
	{#if mode === 'brew'}<span class="n"><Num value={next?.value ?? null} />{#if next?.state}<i>{t(next.state)}</i>{/if}</span>{/if}
	<span class="foot">
		<span>
			{#each store.tasters as { id, name } (id)}
				{const given = $derived(rating(coffee, id)?.rating ?? null)}
				<span class="who">{name} <Beans value={given} {name} /></span>
			{/each}
		</span>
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
