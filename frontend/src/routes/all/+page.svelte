<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
	import Num from '#lib/components/Num.svelte';
	import { coffeeStyle } from '#lib/flavours.ts';
	import { currentGrind } from '#lib/grind.ts';
	import { i18n, t } from '#lib/i18n.svelte.ts';
	import { rating, store, summary } from '#lib/store.svelte.ts';

	let query = $state('');
	let sort = $state<'name' | 'grind' | number | null>(null);

	const people = $derived(store.tasters.slice(0, 3));
	const order = $derived(sort ?? people[0]?.id ?? 'name');
	const grind = (c: Coffee) => currentGrind(c, store.grinder?.id, store.setup?.id);
	const byName = (a: Coffee, b: Coffee) => a.name.localeCompare(b.name, i18n.language);

	const shown = $derived.by(() => {
		const wanted = query.trim().toLowerCase();
		return store.coffees
			.filter((c) => `${c.name} ${c.roastery_ref.name} ${summary(c)}`.toLowerCase().includes(wanted))
			.sort((a, b) => {
				if (order === 'name') return byName(a, b);
				if (order === 'grind') return (grind(a) ?? Infinity) - (grind(b) ?? Infinity) || byName(a, b);
				return (rating(b, order)?.rating ?? 0) - (rating(a, order)?.rating ?? 0) || byName(a, b);
			});
	});
</script>

<svelte:head><title>{t('all')} · BeanBrain</title></svelte:head>

<div class="w">
	<section>
		<div class="top">
			<h1>{t('all')}</h1>
			<a class="button" href="/new">{t('addCoffee')}</a>
		</div>
		{#if store.coffees.length}
			<div class="bar">
				<input type="search" bind:value={query} placeholder={t('searchHint')} aria-label={t('search')} />
				{#each people as { id, name } (id)}
					<button aria-pressed={order === id} onclick={() => (sort = id)}>{t('tasteOf', name)}</button>
				{/each}
				<button aria-pressed={order === 'grind'} onclick={() => (sort = 'grind')}>{t('grind')}</button>
				<button aria-pressed={order === 'name'} onclick={() => (sort = 'name')}>{t('name')}</button>
			</div>
			<div class="line head mute" aria-hidden="true" style="--people:{people.length}">
				<i></i><i></i><span>{t('grind').toLowerCase()}</span>
				{#each people as { id, name } (id)}<span>{name[0]}</span>{/each}
			</div>
			<ul>
				{#each shown as coffee (coffee.id)}
					<li>
						<a class="line" href="/coffees/{coffee.id}" style="{coffeeStyle(coffee)};--people:{people.length}">
							<i class="stripe"></i>
							<span>
								<b>{coffee.name}</b>
								<span class="mute">{summary(coffee)}{coffee.in_stock ? `. ${t('atHome')}` : ''}</span>
							</span>
							<span class="n"><Num value={grind(coffee)} /></span>
							{#each people as { id, name } (id)}
								<span class="r">
									<span class="hidden">{name}: </span>{rating(coffee, id)?.rating ?? '·'}
								</span>
							{/each}
						</a>
					</li>
				{:else}
					<li class="mute">{t('noMatch')}</li>
				{/each}
			</ul>
		{:else}
			<p class="mute">{t('noCoffee')}</p>
		{/if}
	</section>
</div>

<style>
	.top {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 12px;
	}
	.bar {
		display: flex;
		flex-wrap: wrap;
		gap: 10px;
		margin-top: 16px;
	}
	.bar input {
		flex: 1 1 220px;
	}
	ul {
		list-style: none;
		margin: 0;
		padding: 0;
	}
	.line {
		display: grid;
		grid-template-columns: 12px minmax(0, 1fr) 62px repeat(var(--people), 34px);
		gap: 10px;
		align-items: center;
		padding: 10px 0;
		border-bottom: 1px solid var(--line);
		text-decoration: none;
	}
	.head {
		margin-top: 18px;
		padding: 0;
		border: 0;
		font-size: 14px;
	}
	.head span,
	.line .n,
	.r {
		text-align: right;
	}
	.stripe {
		align-self: stretch;
		border-radius: 7px;
		background: var(--f);
	}
	b,
	b + .mute {
		display: block;
	}
	.line .n {
		font-size: 34px;
	}
	.r {
		font-weight: 700;
		font-size: 20px;
	}
	.hidden {
		position: absolute;
		clip-path: inset(50%);
		width: 1px;
		height: 1px;
		overflow: hidden;
	}
	li.mute {
		padding-block: 16px;
	}
</style>
