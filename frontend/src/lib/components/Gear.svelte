<script lang="ts">
	import { t } from '#lib/i18n.svelte.ts';
	import { equipmentName, setupName, store } from '#lib/store.svelte.ts';

	let { onchange }: { onchange?: () => void } = $props();
</script>

<!-- With one grinder and one way to brew there is nothing to choose. -->
{#if store.gear && (store.grinders.length > 1 || store.setups.length > 1)}
	{const { grinder, setup } = $derived(store.gear)}
	<div>
		{#if store.grinders.length > 1}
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
