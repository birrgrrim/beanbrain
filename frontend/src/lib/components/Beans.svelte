<script lang="ts">
	import { t } from '#lib/i18n.svelte.ts';

	/** Five beans, each half is one point of ten. With `onrate` a press on a half sets the rating. */
	let {
		value,
		name,
		onrate
	}: { value: number | null; name: string; onrate?: (value: number | null) => void } = $props();

	let pointed = $state<number | null>(null);
	const shown = $derived(pointed ?? value ?? 0);
</script>

{#snippet bean(i: number)}
	<svg viewBox="0 0 40 52" aria-hidden="true">
		<path class={{ on: shown > i * 2 }} d="M21 2.5C8 2.5 2.5 14 2.5 26S8 49.5 18 49.5c5-8-4-15 0-23.5 3-7 6-14 3-23.5Z" />
		<path class={{ on: shown > i * 2 + 1 }} d="M25.5 3C35 6 37.5 16 37.5 26S33 48 22.5 49.5c4-9-4-15 0-23 3.5-7 6-14 3-23.5Z" />
	</svg>
{/snippet}

{#if onrate}
	<div class="big" role="group" aria-label={name} onpointerleave={() => (pointed = null)}>
		{#each { length: 5 }, i}
			<span class="bean">
				{@render bean(i)}
				{#each [i * 2 + 1, i * 2 + 2] as points (points)}
					<button
						aria-label={t('rate', name, points)}
						aria-pressed={value === points}
						onpointerenter={(e) => {
							if (e.pointerType === 'mouse') pointed = points;
						}}
						onclick={() => {
							pointed = null;
							onrate(value === points ? null : points);
						}}
					></button>
				{/each}
			</span>
		{/each}
	</div>
{:else}
	<span class="small" role="img" aria-label={value === null ? t('notRated') : t('rate', name, value)}>
		{#each { length: 5 }, i}{@render bean(i)}{/each}
	</span>
{/if}

<style>
	path {
		fill: transparent;
		stroke: currentColor;
		stroke-width: 2;
		stroke-opacity: 0.45;
		transition: fill 0.15s;
	}
	path.on {
		fill: var(--bean);
		stroke: var(--bean);
		stroke-opacity: 1;
	}
	.big {
		display: flex;
		gap: 4px;
	}
	.bean {
		position: relative;
		display: grid;
		grid-template-columns: 1fr 1fr;
		width: 56px;
		height: 72px;
	}
	.bean svg {
		position: absolute;
		inset: 3px 4px;
		width: calc(100% - 8px);
		height: calc(100% - 6px);
		transform: rotate(8deg);
	}
	button {
		position: relative;
		height: 100%;
		border: 0;
		border-radius: 12px;
		padding: 0;
		background: none !important;
	}
	.small {
		display: inline-flex;
		gap: 2px;
		vertical-align: -3px;
	}
	.small svg {
		width: 13px;
		height: 17px;
	}
	.small path {
		stroke-width: 3;
	}
	@media (prefers-reduced-motion: reduce) {
		path {
			transition: none;
		}
	}
</style>
