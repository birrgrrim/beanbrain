<script lang="ts">
	import type { Coffee } from '#lib/api.ts';

	let { coffee }: { coffee: Coffee } = $props();
	let failed = $state<string | null>(null);
	const src = $derived(coffee.image_url && `/api/coffees/${coffee.id}/image`);
</script>

<!-- The name is always beside the photo. -->
{#if src && failed !== src}
	<img {src} alt="" onerror={() => (failed = src)} />
{:else}
	<span></span>
{/if}

<style>
	img,
	span {
		display: block;
		width: 100%;
		border-radius: inherit;
	}
	/* Keeps the place until the photo is loaded. */
	img {
		aspect-ratio: auto 1;
	}
	span {
		aspect-ratio: 0.85;
		background: var(--f, var(--line));
		opacity: 0.6;
	}
</style>
