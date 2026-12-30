<script lang="ts">
	import { t } from '#lib/i18n.svelte.ts';

	/** Ten beans, one for each point. Pressing the last filled one again removes the rating. */
	let {
		value,
		name,
		onrate
	}: { value: number | null; name: string; onrate: (value: number | null) => void } = $props();

	let pointed = $state<number | null>(null);
	const shown = $derived(pointed ?? value ?? 0);
</script>

<div role="group" aria-label={name} onpointerleave={() => (pointed = null)}>
	{#each { length: 10 }, i}
		{const points = $derived(i + 1)}
		<button
			class={{ on: points <= shown }}
			aria-label={t('rate', name, points)}
			aria-pressed={value === points}
			onpointerenter={(e) => {
				if (e.pointerType === 'mouse') pointed = points;
			}}
			onclick={() => {
				pointed = null;
				onrate(value === points ? null : points);
			}}
		>
			<svg viewBox="0 0 40 52" aria-hidden="true">
				<path d="M21 2.5C8 2.5 2.5 14 2.5 26S8 49.5 18 49.5c5-8-4-15 0-23.5 3-7 6-14 3-23.5Z" />
				<path d="M25.5 3C35 6 37.5 16 37.5 26S33 48 22.5 49.5c4-9-4-15 0-23 3.5-7 6-14 3-23.5Z" />
			</svg>
		</button>
	{/each}
</div>

<style>
	div {
		display: grid;
		grid-template-columns: repeat(10, minmax(0, 1fr));
		/* The space around the beans can be pressed too. */
		margin-inline: -3px;
	}
	button {
		display: grid;
		place-items: center;
		height: 56px;
		border: 0;
		border-radius: 10px;
		padding: 0 3px;
		background: none !important;
		color: inherit !important;
	}
	svg {
		width: 100%;
		max-width: 32px;
		transform: rotate(8deg);
	}
	path {
		fill: transparent;
		stroke: currentColor;
		stroke-width: 2.5;
		stroke-opacity: 0.45;
		transition: fill 0.15s;
	}
	.on path {
		fill: var(--bean);
		stroke: var(--bean);
		stroke-opacity: 1;
	}
	@media (prefers-reduced-motion: reduce) {
		path {
			transition: none;
		}
	}
</style>
