<script lang="ts">
	import { prefersReducedMotion, Spring } from 'svelte/motion';
	import { untrack, type Snippet } from 'svelte';
	import { GOAL, TOLERANCE } from '#lib/grind.ts';

	/** The face of a stopwatch around the seconds. An espresso has its goal marked on it. */
	let {
		seconds,
		espresso,
		children
	}: { seconds: number | null; espresso: boolean; children: Snippet } = $props();

	const R = 88;
	// One turn: 50 seconds puts the goal at the bottom. Slow brews need whole minutes.
	const turn = $derived(espresso ? 50 : Math.max(60, Math.ceil((seconds ?? 0) / 60) * 60));
	const hand = new Spring(untrack(() => seconds ?? 0), { stiffness: 0.12, damping: 0.6 });
	$effect(() => {
		hand.set(seconds ?? 0, { instant: prefersReducedMotion.current });
	});
	const share = $derived(Math.min(1, Math.max(0, hand.current / turn)));
	const found = $derived(espresso && seconds !== null && Math.abs(seconds - GOAL) <= TOLERANCE);
</script>

<div class={['timer', found && 'found']}>
	<svg viewBox="-100 -100 200 200" aria-hidden="true">
		<g transform="rotate(-90)">
			<circle r={R} class="track" />
			{#if espresso}
				<circle
					r={R}
					class="goal"
					pathLength={turn}
					stroke-dasharray="{TOLERANCE * 2} {turn}"
					stroke-dashoffset={-(GOAL - TOLERANCE)}
				/>
			{/if}
			<circle r={R} class="ran" pathLength="1" stroke-dasharray="{share} 2" />
			<circle r="9" class="hand" cx={R * Math.cos(share * 2 * Math.PI)} cy={R * Math.sin(share * 2 * Math.PI)} />
		</g>
	</svg>
	{@render children()}
</div>

<style>
	.timer {
		position: relative;
		display: grid;
		place-content: center;
		justify-items: center;
		width: 190px;
		aspect-ratio: 1;
	}
	svg {
		position: absolute;
		inset: 0;
	}
	circle {
		fill: none;
		stroke-width: 7;
	}
	.track {
		stroke: #f9ede126;
	}
	.goal {
		stroke: color-mix(in srgb, var(--crema) 45%, transparent);
		stroke-width: 18;
	}
	.ran {
		stroke: var(--on-ground);
	}
	.hand {
		fill: var(--on-ground);
	}
	.found .ran {
		stroke: var(--crema);
	}
	.found .hand {
		fill: var(--crema);
	}
</style>
