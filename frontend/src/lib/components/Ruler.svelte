<script lang="ts">
	import { num } from '#lib/i18n.svelte.ts';
	import { round } from '#lib/grind.ts';

	let { value, saved, step, max }: { value: number; saved: number; step: number; max: number | null } =
		$props();
	const WIDTH = 1200;
	const scale = $derived(46 / (step * 2));
	const x = (mark: number) => WIDTH / 2 + (mark - value) * scale;
	const marks = $derived.by(() => {
		const first = Math.max(0, Math.round(value / step) - 26);
		return Array.from({ length: 53 }, (_, i) => ({ index: first + i, at: round((first + i) * step) })).filter(
			({ at }) => max === null || at <= max
		);
	});
</script>

<div aria-hidden="true">
	<svg width={WIDTH} height="74">
		{#each marks as { index, at } (index)}
			<path
				d="M{x(at)} 0v{index % 2 ? 14 : 26}"
				stroke="currentColor"
				stroke-width={index % 2 ? 1.5 : 2.5}
			/>
			{#if index % 2 === 0}
				<text x={x(at)} y="46" text-anchor="middle" fill="currentColor">{num(at)}</text>
			{/if}
		{/each}
		<path d="M{WIDTH / 2} 0v34" stroke="currentColor" stroke-width="7" />
		{#if saved !== value}<circle cx={x(saved)} cy="62" r="6" fill="currentColor" />{/if}
	</svg>
</div>

<style>
	div {
		position: relative;
		height: 74px;
		overflow: hidden;
		margin-top: 14px;
	}
	svg {
		position: absolute;
		left: 50%;
		transform: translateX(-50%);
	}
	text {
		font-size: 16px;
		font-weight: 600;
	}
	@media (max-width: 700px) {
		div {
			height: 68px;
		}
	}
</style>
