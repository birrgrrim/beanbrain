<script lang="ts">
	import { api, type Suggestion } from '#lib/api.ts';
	import { i18n, roastName, t } from '#lib/i18n.svelte.ts';
	import { change, store } from '#lib/store.svelte.ts';
	import Bag from './Bag.svelte';

	const details = ({ coffee }: Suggestion) =>
		[
			coffee.roast_level && roastName(coffee.roast_level),
			...(coffee.flavor_descriptors[i18n.language] ?? []).map((f) => f.toLowerCase())
		]
			.filter(Boolean)
			.join(', ');
</script>

{#if store.suggestions.length}
	<section>
		<h2>{t('suggests')}</h2>
		<div class="row">
			{#each store.suggestions as suggestion (suggestion.id)}
				{@render card(suggestion)}
			{/each}
		</div>
	</section>
{/if}

{#snippet card(suggestion: Suggestion)}
	<article>
		<div class="photo">
			<Bag from="suggestions" coffee={{ id: suggestion.id, image_url: suggestion.coffee.image_url }} />
		</div>
		<div>
			<h3>{suggestion.coffee.name}</h3>
			<p>{details(suggestion)}{suggestion.coffee.price ? `. ${suggestion.coffee.price} ₴` : ''}</p>
		</div>
		<div class="wide">
			<p>{suggestion.reason}</p>
			<div class="acts">
				<button
					class="fill"
					onclick={() =>
						change(() => api.suggestions.bought(suggestion.id), t('saidHome', suggestion.coffee.name))}
					>{t('bought')}</button
				>
				<button onclick={() => change(() => api.suggestions.dismiss(suggestion.id), t('saidDismissed'))}>
					{t('dismiss')}
				</button>
				<a href={suggestion.coffee.roastery_url} target="_blank" rel="noreferrer">{t('inShop')}</a>
			</div>
		</div>
	</article>
{/snippet}

<style>
	.row {
		display: grid;
		gap: 16px;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));
		margin-top: 16px;
	}
	article {
		display: grid;
		grid-template-columns: 84px minmax(0, 1fr);
		grid-template-rows: auto 1fr;
		gap: 12px 16px;
		align-items: center;
		background: var(--soft);
		border-radius: 18px;
		padding: 16px;
	}
	.photo {
		border-radius: 8px;
	}
	.wide {
		grid-column: 1/-1;
		align-self: start;
	}
	.acts {
		margin-top: 12px;
	}
</style>
