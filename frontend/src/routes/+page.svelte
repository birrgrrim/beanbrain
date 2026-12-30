<script lang="ts">
	import Bag from '#lib/components/Bag.svelte';
	import Dial from '#lib/components/Dial.svelte';
	import Num from '#lib/components/Num.svelte';
	import RatingsForm from '#lib/components/RatingsForm.svelte';
	import { coffeeStyle } from '#lib/flavours.ts';
	import { currentGrind } from '#lib/grind.ts';
	import { t } from '#lib/i18n.svelte.ts';
	import { openBag, rating as ratingOf, store, summary } from '#lib/store.svelte.ts';

	const open = $derived(store.open);
	const rest = $derived(store.home.filter((c) => c.id !== open?.id));
	let rating = $state<'now' | 'finish' | null>(null);
</script>

<svelte:head><title>{open ? `${open.name} · BeanBrain` : 'BeanBrain'}</title></svelte:head>

{#if open}
	<div class="dark hero" style={coffeeStyle(open)}>
		<div class="w">
			<div class="title">
				<p>{t('openNow')}</p>
				<h1><a href="/coffees/{open.id}">{open.name}</a></h1>
				<p>{summary(open)}</p>
			</div>
			<a class="bag" href="/coffees/{open.id}" tabindex="-1" aria-hidden="true"><Bag coffee={open} /></a>
			<div class="set">
				{#key open.id}
					{#if rating}
						<h2>{t('howWas')}</h2>
						<RatingsForm
							coffee={open}
							finish={rating === 'finish'}
							done={t(rating === 'finish' ? 'done' : 'save')}
							cancel={t(rating === 'finish' ? 'notYet' : 'cancel')}
							onclose={() => (rating = null)}
						/>
					{:else}
						<Dial coffee={open} onfinish={() => (rating = 'finish')} />
						<div class="given">
							<p>
								{#each store.tasters as { id, name } (id)}
									<span>{name} <b>{ratingOf(open, id)?.rating ?? '–'}</b></span>
								{/each}
							</p>
							<button onclick={() => (rating = 'now')}>{t('rateIt')}</button>
						</div>
					{/if}
				{/key}
			</div>
		</div>
	</div>
{/if}

<div class="w">
	<section>
		{#if open}
			<h2>{t('alsoHome')}</h2>
		{:else}
			<h1>{t('noOpen')}</h1>
			<p class="mute">{t(rest.length ? 'noOpenHint' : 'noOpenEmpty')}</p>
		{/if}
		{#if rest.length}
			<div class="row">
				{#each rest as coffee (coffee.id)}
					{#snippet inside()}
						<span class="photo"><Bag {coffee} /></span>
						<span><b class="n">{coffee.name}</b>{summary(coffee)}</span>
						<span class="n grind"><Num value={currentGrind(coffee, store.grinder?.id, store.setup?.id)} /></span>
					{/snippet}
					{#if open}
						<a class="dark tile" href="/coffees/{coffee.id}" style={coffeeStyle(coffee)}>{@render inside()}</a>
					{:else}
						<button class="dark tile" onclick={() => openBag(coffee)} style={coffeeStyle(coffee)}>
							{@render inside()}
						</button>
					{/if}
				{/each}
			</div>
		{:else if open}
			<p class="mute">{t('nothingElse')}</p>
		{:else}
			<div class="acts"><a class="button fill" href="/new">{t('addCoffee')}</a></div>
		{/if}
	</section>
</div>

<style>
	.hero {
		overflow: hidden;
	}
	.hero .w {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 380px);
		gap: 0 32px;
		padding-block: 32px 28px;
		align-items: center;
	}
	h1 {
		font-size: clamp(34px, 5vw, 52px);
	}
	h1 a {
		text-decoration: none;
	}
	.bag {
		grid-column: 2;
		grid-row: 1/4;
		border-radius: 16px;
		box-shadow: 0 18px 30px #0005;
	}
	.set h2 {
		margin-top: 20px;
	}
	.given {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 12px;
		margin-top: 16px;
		padding-top: 16px;
		border-top: 1px solid #f9ede140;
	}
	.given span {
		display: inline-block;
		margin-right: 14px;
	}
	.given b {
		font-size: 20px;
	}
	.row {
		display: grid;
		gap: 16px;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));
		margin-top: 16px;
	}
	.tile {
		display: grid;
		grid-template-columns: 84px minmax(0, 1fr) auto;
		gap: 6px 16px;
		align-items: center;
		text-align: left;
		text-decoration: none;
		border: 0;
		border-radius: 18px;
		padding: 16px;
		font-size: 17px;
		font-weight: 400;
	}
	.tile b {
		display: block;
		font-size: 23px;
		color: inherit;
	}
	.photo {
		border-radius: 8px;
	}
	.grind {
		font-size: 58px;
	}
	@media (max-width: 700px) {
		.hero .w {
			grid-template-columns: minmax(0, 1fr) 116px;
			padding-block: 14px 16px;
			gap: 0 12px;
		}
		.bag {
			grid-row: 1;
			align-self: start;
		}
		.set {
			grid-column: 1/-1;
		}
	}
</style>
