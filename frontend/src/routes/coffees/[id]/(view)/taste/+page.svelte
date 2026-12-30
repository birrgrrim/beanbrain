<script lang="ts">
	import { page } from '$app/state';
	import Taste from '#lib/components/Taste.svelte';
	import { store } from '#lib/store.svelte.ts';

	const coffee = $derived(store.coffees.find((c) => c.id === Number(page.params.id)));
</script>

{#if coffee}
	{#key coffee.id}<Taste {coffee} />{/key}
{/if}
