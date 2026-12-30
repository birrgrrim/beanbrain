<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
	import Card from '#lib/components/Card.svelte';
	import { i18n, t } from '#lib/i18n.svelte.ts';
	import { judged, likedByAll, store, summary } from '#lib/store.svelte.ts';
	import { GOOD } from '#lib/verdict.ts';

	let query = $state('');
	/** A number is a person who likes it. */
	let filter = $state<'' | 'all' | 'no' | number>('');

	const best = (c: Coffee) => Math.max(0, ...judged(c).flatMap((j) => j.opinions.map((o) => o.rating ?? 0)));
	const fits = (c: Coffee) =>
		filter === '' ||
		(typeof filter === 'number'
			? c.reviews.some((r) => r.taster_id === filter && r.rating >= GOOD)
			: // Good in one way is worth buying, so all ways must be bad.
				judged(c)[filter === 'no' ? 'every' : 'some']((j) => j.verdict.kind === filter));
	const shown = $derived.by(() => {
		const wanted = query.trim().toLowerCase();
		return store.coffees
			.filter((c) => fits(c) && `${c.name} ${c.roastery_ref.name} ${summary(c)}`.toLowerCase().includes(wanted))
			.sort((a, b) => best(b) - best(a) || a.name.localeCompare(b.name, i18n.language));
	});
</script>

<svelte:head><title>{t('buying')} · BeanBrain</title></svelte:head>

<div class="w">
	<section>
		<div class="head">
			<h1>{t('hadBefore')}</h1>
			<a class="button fill" href="/new">{t('addBought')}</a>
		</div>
		{#if store.coffees.length}
			<div class="bar">
				<input type="search" bind:value={query} placeholder={t('searchHint')} aria-label={t('search')} />
				{@render choice('', t('everything'))}
				{#if store.tasters.length > 1}
					{@render choice('all', likedByAll())}
					{#each store.tasters as { id, name } (id)}{@render choice(id, name)}{/each}
				{/if}
				{@render choice('no', t('dontBuy'))}
			</div>
			<div class="grid">
				{#each shown as coffee (coffee.id)}
					<Card {coffee} mode="buy" />
				{:else}
					<p class="mute">{t('noMatch')}</p>
				{/each}
			</div>
		{:else}
			<p class="mute">{t('noCoffee')}</p>
		{/if}
	</section>
</div>

{#snippet choice(value: typeof filter, text: string)}
	<button aria-pressed={filter === value} onclick={() => (filter = value)}>{text}</button>
{/snippet}

<style>
	.bar {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		margin-top: 14px;
	}
	input {
		flex: 1 1 260px;
		width: auto;
	}
	@media (max-width: 520px) {
		input {
			flex-basis: 100%;
		}
	}
</style>
