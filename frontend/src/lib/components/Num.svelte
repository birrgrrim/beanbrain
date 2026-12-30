<script lang="ts">
	import { num } from '#lib/i18n.svelte.ts';

	let { value }: { value: number | null } = $props();
	const parts = $derived(value === null ? null : num(value).split(/(?=[.,])/));
</script>

{#if parts}{parts[0]}{#if parts[1]}<small>{parts[1]}</small>{/if}{:else}?{/if}

<style>
	small {
		font-size: 0.5em;
	}
</style>
