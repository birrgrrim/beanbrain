<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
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
		<div class="rate" role="group" aria-label={name}>
			{#each { length: 10 }, i}
				<button
					aria-label={t('rate', name, i + 1)}
					aria-pressed={given?.rating === i + 1}
					onclick={() => saveRating(coffee, id, given?.rating === i + 1 ? null : i + 1)}>{i + 1}</button
				>
			{/each}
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
		display: grid;
		grid-template-columns: repeat(10, minmax(0, 1fr));
		gap: 6px;
		margin-block: 8px;
		max-width: 640px;
	}
	.rate button {
		padding: 0;
		border-radius: 12px;
	}
	input {
		max-width: 640px;
	}
	@media (max-width: 520px) {
		.rate {
			grid-template-columns: repeat(5, 1fr);
		}
	}
</style>
