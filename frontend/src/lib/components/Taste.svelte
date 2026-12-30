<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
	import Beans from './Beans.svelte';
	import { t } from '#lib/i18n.svelte.ts';
	import { rating, saveRating, store } from '#lib/store.svelte.ts';

	let { coffee }: { coffee: Coffee } = $props();
</script>

{#if !store.setup || !store.tasters.length}
	<p class="who">{t(store.setup ? 'needPeople' : 'needGear')} <a href="/settings">{t('settings')}</a></p>
{:else}
	{#each store.tasters as { id, name } (id)}
		{const given = $derived(rating(coffee, id))}
		<p class="who">{name}</p>
		<div class="rate">
			<Beans value={given?.rating ?? null} {name} onrate={(value) => saveRating(coffee, id, value)} />
			<b class="n">{given?.rating ?? '–'}</b>
		</div>
		{#if given}
			<input
				value={given.comment ?? ''}
				aria-label={t('commentOf', name)}
				placeholder={t('comment')}
				onchange={(e) => saveRating(coffee, id, given.rating, e.currentTarget.value)}
				onkeydown={(e) => {
					if (e.key === 'Enter') e.currentTarget.blur();
				}}
			/>
		{/if}
	{/each}
{/if}

<style>
	.who {
		margin-top: 20px;
		font-weight: 700;
	}
	.rate {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		margin-block: 6px 10px;
		max-width: 400px;
	}
	.rate .n {
		min-width: 1.1em;
		font-size: 44px;
		text-align: right;
	}
	input {
		max-width: 400px;
	}
</style>
