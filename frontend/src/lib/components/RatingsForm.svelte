<script lang="ts">
	import { untrack } from 'svelte';
	import type { Coffee } from '#lib/api.ts';
	import { t } from '#lib/i18n.svelte.ts';
	import { rating, saveRatings, store, type Ratings } from '#lib/store.svelte.ts';
	import Rate from './Rate.svelte';

	let {
		coffee,
		done,
		cancel,
		finish = false,
		onclose
	}: { coffee: Coffee; done: string; cancel: string; finish?: boolean; onclose: () => void } = $props();

	const ratings: Ratings = $state(
		untrack(() =>
			Object.fromEntries(
				store.tasters.map(({ id }) => {
					const old = rating(coffee, id);
					return [id, { rating: old?.rating ?? null, comment: old?.comment ?? '' }];
				})
			)
		)
	);
	let saving = $state(false);

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		saving = true;
		if (await saveRatings(coffee, ratings, finish)) onclose();
		saving = false;
	}
</script>

<form onsubmit={submit}>
	{#if store.setup}
		{#each store.tasters as { id, name } (id)}
			<p class="who">{name}</p>
			<Rate {name} bind:value={ratings[id].rating} />
			{#if ratings[id].rating !== null}
				<input
					bind:value={ratings[id].comment}
					aria-label={t('commentOf', name)}
					placeholder={t('comment')}
				/>
			{/if}
		{:else}
			<p class="who">{t('needPeople')} <a href="/settings">{t('settings')}</a></p>
		{/each}
	{/if}
	<div class="acts">
		<button class="fill" disabled={saving}>{done}</button>
		<button type="button" onclick={onclose}>{cancel}</button>
	</div>
</form>

<style>
	.who {
		margin-top: 16px;
		font-weight: 700;
	}
	input {
		margin-top: 8px;
	}
</style>
