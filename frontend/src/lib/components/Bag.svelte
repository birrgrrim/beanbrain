<script lang="ts">
	let {
		coffee,
		from = 'coffees'
	}: { coffee: { id: number; image_url: string | null }; from?: 'coffees' | 'suggestions' } = $props();
	let failed = $state<string | null>(null);
	const src = $derived(coffee.image_url && `/api/${from}/${coffee.id}/image`);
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
