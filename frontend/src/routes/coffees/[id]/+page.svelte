<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api, type Review } from '#lib/api.ts';
	import Bag from '#lib/components/Bag.svelte';
	import Num from '#lib/components/Num.svelte';
	import RatingsForm from '#lib/components/RatingsForm.svelte';
	import { coffeeStyle } from '#lib/flavours.ts';
	import { currentGrind, grindHistory } from '#lib/grind.ts';
	import { num, originName, roastName, t } from '#lib/i18n.svelte.ts';
	import { change, equipmentName, openBag, rating, store, summary } from '#lib/store.svelte.ts';

	const coffee = $derived(store.coffees.find((c) => c.id === Number(page.params.id)));
	const grinder = $derived(store.grinder);
	const setup = $derived(store.setup);
	let editingRatings = $state(false);
	let removing = $state(false);
	let busy = $state(false);

	const history = $derived(coffee ? grindHistory(coffee, grinder?.id, setup?.id) : []);

	const facts = $derived.by(() => {
		if (!coffee) return [];
		const of10 = (value: number | null) => value !== null && t('of10', value);
		return (
			[
				[t('country'), coffee.origin_ref && originName(coffee.origin_ref)],
				[t('process'), coffee.process],
				[t('roast'), coffee.roast_level && roastName(coffee.roast_level)],
				[t('sweetness'), of10(coffee.sweetness)],
				[t('acidity'), of10(coffee.acidity)],
				[t('bitterness'), of10(coffee.bitterness)],
				[t('score'), coffee.score !== null && num(coffee.score)],
				[t('roastery'), coffee.roastery_ref.name],
				[t('price'), coffee.price !== null && `${coffee.price} ₴`],
				[t('notes'), coffee.notes]
			] as [string, string | false | null][]
		).filter((fact): fact is [string, string] => Boolean(fact[1]));
	});

	async function open() {
		if (coffee && (await openBag(coffee))) goto('/');
	}
	async function buyAgain() {
		if (!coffee) return;
		const { id, name } = coffee;
		await change(
			() => api.coffees.update(id, { in_stock: true }),
			t('saidHome', name),
			() => api.coffees.update(id, { in_stock: false })
		);
	}
	async function refresh() {
		if (!coffee) return;
		const { id } = coffee;
		busy = true;
		await change(() => api.coffees.refresh(id), t('refreshed'));
		busy = false;
	}
	async function remove() {
		if (!coffee) return;
		const { id, name } = coffee;
		if (await change(() => api.coffees.remove(id), t('saidRemoved', name))) goto('/all');
	}
</script>

<svelte:head><title>{coffee?.name ?? t('notFound')} · BeanBrain</title></svelte:head>

{#if coffee}
	<div class="dark" style={coffeeStyle(coffee)}>
		<div class="w top">
			<div>
				<h1>{coffee.name}</h1>
				<p>{summary(coffee)}</p>
				<p class="n grind"><Num value={currentGrind(coffee, grinder?.id, setup?.id)} /></p>
				{#if grinder}<p class="small">{equipmentName(grinder)}</p>{/if}
				{#if history.length > 1}
					<p class="small">{t('was')}: {history.slice(-6).map((s) => num(s.setting)).join(' → ')}</p>
				{/if}
			</div>
			<div class="bag"><Bag {coffee} /></div>
			<div class="acts">
				{#if coffee.opened_at}
					<a class="button" href="/">{t('isOpen')}</a>
				{:else if coffee.in_stock}
					<button class="fill" onclick={open}>{t('openBag')}</button>
				{:else}
					<button class="fill" onclick={buyAgain}>{t('buyAgain')}</button>
				{/if}
			</div>
		</div>
	</div>

	<div class="w cols">
		<section>
			<h2>{t('ratings')}</h2>
			{#if editingRatings}
				<RatingsForm
					{coffee}
					done={t('save')}
					cancel={t('cancel')}
					onclose={() => (editingRatings = false)}
				/>
			{:else}
				<dl>
					{#each store.tasters as { id, name } (id)}
						{@render given(name, rating(coffee, id))}
					{/each}
				</dl>
				{#if store.tasters.length && setup}
					<div class="acts"><button onclick={() => (editingRatings = true)}>{t('edit')}</button></div>
				{:else}
					<p class="mute">{t(setup ? 'needPeople' : 'needGear')} <a href="/settings">{t('settings')}</a></p>
				{/if}
			{/if}
		</section>

		<section>
			<h2>{t('about')}</h2>
			<dl>
				{#each facts as [name, value] (name)}<dt>{name}</dt><dd>{value}</dd>{/each}
			</dl>
			<div class="acts">
				<a class="button" href="/coffees/{coffee.id}/edit">{t('edit')}</a>
				{#if coffee.roastery_url}
					<button onclick={refresh} disabled={busy}>{t('refresh')}</button>
					<a href={coffee.roastery_url} target="_blank" rel="noreferrer">{t('onSite')}</a>
				{/if}
			</div>
			{#if removing}
				<p class="ask">{t('removeAsk', coffee.name)}</p>
				<div class="acts">
					<button class="fill" onclick={remove}>{t('removeYes')}</button>
					<button onclick={() => (removing = false)}>{t('cancel')}</button>
				</div>
			{:else}
				<button class="quiet remove" onclick={() => (removing = true)}>{t('remove')}</button>
			{/if}
		</section>
	</div>
{:else}
	<div class="w"><section><h1>{t('notFound')}</h1></section></div>
{/if}

{#snippet given(name: string, review?: Review)}
	<dt>{name}</dt>
	<dd>
		{review ? t('of10', review.rating) : t('notRated')}
		{#if review?.comment}<p class="comment">{review.comment}</p>{/if}
	</dd>
{/snippet}

<style>
	.top {
		display: grid;
		grid-template-columns: minmax(0, 1fr) clamp(116px, 25vw, 240px);
		gap: 0 20px;
		padding-block: 24px;
	}
	h1 {
		font-size: clamp(32px, 5vw, 52px);
	}
	.bag {
		border-radius: 12px;
		align-self: start;
	}
	.grind {
		font-size: 92px;
		white-space: nowrap;
		margin-top: 12px;
	}
	.small {
		font-size: 15px;
	}
	.top .acts {
		grid-column: 1/-1;
	}
	.cols {
		display: grid;
		gap: 0 48px;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr));
	}
	dl {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr);
		gap: 4px 18px;
		margin: 14px 0 0;
	}
	dt {
		color: var(--mute);
	}
	dd {
		margin: 0;
		font-weight: 600;
		overflow-wrap: anywhere;
	}
	.comment {
		font-weight: 400;
	}
	.ask {
		margin-top: 20px;
	}
	.remove {
		margin-top: 12px;
		color: var(--mute);
	}
</style>
