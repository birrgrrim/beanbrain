<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '#lib/api.ts';
	import Bag from '#lib/components/Bag.svelte';
	import { num, originName, roastName, t } from '#lib/i18n.svelte.ts';
	import { change, openBag, store, summary } from '#lib/store.svelte.ts';

	let { children } = $props();
	const coffee = $derived(store.coffees.find((c) => c.id === Number(page.params.id)));
	let removing = $state(false);
	let busy = $state(false);

	const facts = $derived.by(() => {
		if (!coffee) return [];
		return (
			[
				[t('country'), coffee.origin_ref && originName(coffee.origin_ref)],
				[t('process'), coffee.process],
				[t('roast'), coffee.roast_level && roastName(coffee.roast_level)],
				[t('score'), coffee.score !== null && num(coffee.score)],
				[t('roastery'), coffee.roastery_ref.name],
				[t('price'), coffee.price !== null && `${coffee.price} ₴`],
				[t('notes'), coffee.notes]
			] as [string, string | false | null][]
		).filter((fact): fact is [string, string] => Boolean(fact[1]));
	});

	const scales = $derived(
		(['sweetness', 'acidity', 'bitterness'] as const).flatMap((key) => {
			const value = coffee?.[key] ?? null;
			return value === null ? [] : [{ key, value }];
		})
	);

	const path = $derived(`/coffees/${page.params.id}`);
	const tasting = $derived(page.url.pathname.endsWith('/taste'));

	async function finish() {
		if (!coffee) return;
		const { id, name } = coffee;
		const ask = store.tasters.some((person) => !coffee.reviews.some((r) => r.taster_id === person.id));
		const done = await change(
			() => api.coffees.finish(id),
			t(ask ? 'saidDoneAsk' : 'saidDone', name),
			() => api.coffees.open(id)
		);
		if (done && ask) goto(`${path}/taste`, { replaceState: true });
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
	<div class="whole">
		<div class="parts">
			<div class="dark">
				<div class="w">
					<a class="back" href={store.list}>← {t(store.list === '/' ? 'brewing' : 'buying')}</a>
					<div class="page">
						<div class="info">
							<div>
								<h1>{coffee.name}</h1>
								<p>{summary(coffee)}</p>
							</div>
							<div class="bag"><Bag {coffee} /></div>
							<div class="state">
								<b>{t(coffee.opened_at ? 'isOpen' : coffee.in_stock ? 'isClosed' : 'isGone')}</b>
								{#if coffee.opened_at}
									<button onclick={finish}>{t('finished')}</button>
								{:else if coffee.in_stock}
									<button class="fill" onclick={() => openBag(coffee)}>{t('openBag')}</button>
								{:else}
									<button class="fill" onclick={buyAgain}>{t('buyAgain')}</button>
								{/if}
							</div>
						</div>
						<div class="panel">
							<!-- Back leads to the list, not through these two. -->
							<nav class="seg" aria-label={coffee.name} data-sveltekit-replacestate data-sveltekit-noscroll>
								<a href={path} aria-current={tasting ? undefined : 'page'}>{t('brew')}</a>
								<a href="{path}/taste" aria-current={tasting ? 'page' : undefined}>{t('taste')}</a>
							</nav>
							{@render children()}
						</div>
					</div>
				</div>
			</div>

			<div class="w side">
				<section>
					<h2>{t('about')}</h2>
					<div class="about">
						{#if scales.length}
							<div class="scales">
								{#each scales as { key, value } (key)}
									<span>{t(key)}</span>
									<span class="bar" role="img" aria-label={t('of10', value)}><i style="width:{value * 10}%"></i></span>
									<b class="n" aria-hidden="true">{value}</b>
								{/each}
							</div>
						{/if}
						<dl>
							{#each facts as [name, value] (name)}<dt>{name}</dt><dd>{value}</dd>{/each}
						</dl>
					</div>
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
		</div>
	</div>
{:else}
	<div class="w"><section><h1>{t('notFound')}</h1></section></div>
{/if}

<style>
	.back {
		display: inline-flex;
		align-items: center;
		min-height: 44px;
		margin-top: 10px;
	}
	.page {
		display: grid;
		gap: 20px 40px;
		padding-block: 6px 30px;
	}
	.info {
		display: grid;
		grid-template-columns: minmax(0, 1fr) 96px;
		gap: 14px;
		align-content: start;
	}
	h1 {
		font-size: clamp(32px, 4vw, 46px);
	}
	.bag {
		border-radius: 12px;
	}
	.state {
		grid-column: 1/-1;
		display: flex;
		flex-wrap: wrap;
		gap: 8px 12px;
		align-items: center;
	}
	.panel .seg {
		display: flex;
	}
	.panel .seg a {
		flex: 1;
	}
	@media (min-width: 760px) {
		.page {
			grid-template-columns: minmax(220px, 4fr) minmax(0, 7fr);
			padding-block: 14px 44px;
		}
		.info {
			grid-template-columns: minmax(0, 1fr);
		}
		.bag {
			order: -1;
			max-width: 340px;
		}
		.panel .seg {
			display: inline-flex;
		}
		.panel .seg a {
			padding-inline: 32px;
		}
	}
	.about {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr));
		gap: 20px 56px;
		align-items: start;
		margin-top: 14px;
	}
	.scales {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr) 1.2em;
		gap: 10px 14px;
		align-items: center;
	}
	.scales .n {
		font-size: 22px;
		text-align: right;
	}
	.bar {
		height: 12px;
		border-radius: 6px;
		background: var(--line);
		overflow: hidden;
	}
	.bar i {
		display: block;
		height: 100%;
		border-radius: 6px;
		background: var(--bean);
	}
	dl {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr);
		gap: 4px 18px;
		margin: 0;
	}
	dt {
		color: var(--mute);
	}
	dd {
		margin: 0;
		font-weight: 600;
		overflow-wrap: anywhere;
	}
	/* Three columns on a wide screen. The ground of the outer two goes on to the edges of the window. */
	@media (min-width: 1100px) {
		.whole {
			--gap: clamp(32px, 3.4vw, 48px);
			overflow: clip;
			background: var(--ground);
		}
		.parts {
			display: grid;
			grid-template-columns: minmax(0, 1fr) clamp(320px, 30vw, 390px);
			max-width: 1320px;
			margin: auto;
			padding-inline: 40px;
		}
		.parts .w {
			margin: 0;
			padding-inline: 0;
			width: 100%;
		}
		.dark,
		.side {
			position: relative;
			isolation: isolate;
		}
		.page {
			grid-template-columns: minmax(0, 5fr) minmax(0, 8fr);
			gap: calc(2 * var(--gap));
			padding-right: var(--gap);
		}
		.info {
			position: relative;
		}
		.info::before,
		.side::before {
			content: '';
			position: absolute;
			z-index: -1;
		}
		.info::before {
			inset: -100vh calc(-1 * var(--gap)) -300vh -100vw;
			background: var(--ground-deep);
		}
		.side::before {
			inset: 0 -100vw 0 0;
			background: var(--bg);
		}
		.parts .side {
			padding: 0 0 44px var(--gap);
		}
		.side section {
			padding-top: 72px;
		}
	}
	.ask {
		margin-top: 20px;
	}
	.remove {
		margin-top: 12px;
		color: var(--mute);
	}
</style>
