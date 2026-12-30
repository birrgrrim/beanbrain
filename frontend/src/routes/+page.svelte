<script lang="ts">
	import Card from '#lib/components/Card.svelte';
	import Cleaning from '#lib/components/Cleaning.svelte';
	import Gear from '#lib/components/Gear.svelte';
	import { t } from '#lib/i18n.svelte.ts';
	import { store } from '#lib/store.svelte.ts';

	const closed = $derived(store.home.filter((c) => !c.opened_at));
</script>

<svelte:head><title>{t('brewing')} · BeanBrain</title></svelte:head>

<div class="w">
	<section>
		<div class="head"><h1>{t('opened')}</h1><Gear /></div>
		{#if store.opened.length}
			<div class="grid">
				{#each store.opened as coffee (coffee.id)}<Card {coffee} mode="brew" />{/each}
			</div>
		{:else}
			<p class="mute">{t(closed.length ? 'noOpenHint' : 'noOpenEmpty')}</p>
			{#if !closed.length}
				<div class="acts"><a class="button fill" href="/new">{t('addCoffee')}</a></div>
			{/if}
		{/if}
	</section>
	{#if closed.length}
		<section>
			<h2>{t('closed')}</h2>
			<div class="grid">
				{#each closed as coffee (coffee.id)}<Card {coffee} mode="brew" />{/each}
			</div>
		</section>
	{/if}
	<Cleaning />
</div>
