<script lang="ts">
	import { prefersReducedMotion, Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import { untrack } from 'svelte';
	import type { Grinder } from '#lib/api.ts';
	import { num } from '#lib/i18n.svelte.ts';

	/** The scale of the grinder. It turns under a fixed mark when the setting changes. */
	let { value, grinder }: { value: number; grinder: Grinder } = $props();

	const RADIUS = 210;
	const TURN = 4; // degrees between two ticks
	const SIDE = 11; // ticks on each side of the mark
	const tick = $derived(grinder.step);
	const at = new Tween(untrack(() => value), { easing: cubicOut });
	$effect(() => {
		const far = Math.abs(value - untrack(() => at.target)) / untrack(() => tick);
		at.set(value, { duration: prefersReducedMotion.current ? 0 : Math.min(900, 240 + far * 60) });
	});

	const ticks = $derived.by(() => {
		const middle = Math.round(at.current / tick);
		return Array.from({ length: SIDE * 2 + 1 }, (_, i) => middle - SIDE + i)
			.map((n) => ({ n, setting: Math.round(n * tick * 100) / 100, angle: (n - at.current / tick) * TURN }))
			.filter((k) => k.setting >= grinder.range_min && k.setting <= (grinder.range_max ?? Infinity));
	});
</script>

<svg viewBox="-150 -222 300 86" aria-hidden="true">
	{#each ticks as { n, setting, angle } (n)}
		{const main = $derived(n % 5 === 0)}
		<g transform="rotate({angle})" opacity={Math.max(0, 1 - (Math.abs(angle) / 36) ** 2)}>
			<line y1={-RADIUS} y2={-RADIUS + (main ? 18 : 10)} class={{ main }} />
			{#if main}<text y={-RADIUS + 36}>{num(setting)}</text>{/if}
		</g>
	{/each}
	<path d="M-7 -221h14l-7 13Z" />
</svg>

<style>
	svg {
		display: block;
		width: 100%;
		margin-top: 6px;
	}
	line {
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
	}
	line.main {
		stroke-width: 3;
	}
	text {
		fill: currentColor;
		font: 600 15px 'Sofia Sans', sans-serif;
		text-anchor: middle;
	}
	path {
		fill: var(--crema);
	}
</style>
