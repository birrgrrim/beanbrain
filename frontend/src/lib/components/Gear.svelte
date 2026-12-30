<script lang="ts">
	import { t } from '#lib/i18n.svelte.ts';
	import { equipmentName, needsGrind, setupName, store } from '#lib/store.svelte.ts';

	/** `method` is for ratings, where the grinder does not matter. */
	let { onchange, only }: { onchange?: () => void; only?: 'method' } = $props();
	const grinders = $derived(
		only !== 'method' && store.setup && needsGrind(store.setup) && store.grinders.length > 1
	);
</script>

<!-- With one grinder and one way to brew there is nothing to choose. -->
{#if store.gear && (grinders || store.setups.length > 1)}
	{const { grinder, setup } = $derived(store.gear)}
	<div>
		{#if grinders}
			<button
				aria-label={t('switchGrinder', equipmentName(grinder))}
				onclick={() => {
					store.nextGrinder();
					onchange?.();
				}}>{equipmentName(grinder)}</button
			>
		{/if}
		{#if store.setups.length > 1}
			<button
				aria-label={t('switchSetup', setupName(setup))}
				onclick={() => {
					store.nextSetup();
					onchange?.();
				}}>{setupName(setup)}</button
			>
		{/if}
	</div>
{/if}

<style>
	div {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}
</style>
