<script lang="ts">
	import type { Coffee } from '#lib/api.ts';
	import Beans from './Beans.svelte';
	import Gear from './Gear.svelte';
	import { t } from '#lib/i18n.svelte.ts';
	import { rating, saveRating, store } from '#lib/store.svelte.ts';

	let { coffee }: { coffee: Coffee } = $props();
</script>

{#if !store.setup || !store.tasters.length}
	<p class="who">{t(store.setup ? 'needPeople' : 'needGear')} <a href="/settings">{t('settings')}</a></p>
{:else}
	<div class="gear"><Gear only="method" /></div>
	{#each store.tasters as { id, name } (id)}
		{const given = $derived(rating(coffee, id))}
		<div class="person">
			<p class="who">{name}</p>
			<b class="n">{given?.rating ?? '–'}</b>
		</div>
		<Beans value={given?.rating ?? null} {name} onrate={(value) => saveRating(coffee, id, value)} />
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
	.gear:not(:empty) {
		margin-top: 14px;
	}
	.who {
		margin-top: 20px;
		font-weight: 700;
	}
	.person {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		margin-top: 22px;
	}
	.person .who {
		margin: 0;
	}
	.person .n {
		font-size: 44px;
		line-height: 1;
	}
	.person,
	.person + :global(div),
	input {
		max-width: 480px;
	}
	input {
		margin-top: 4px;
	}
</style>
