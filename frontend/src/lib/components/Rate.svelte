<script lang="ts">
	import { t } from '#lib/i18n.svelte.ts';

	let { name, value = $bindable() }: { name: string; value: number | null } = $props();
</script>

<div role="group" aria-label={name}>
	{#each { length: 10 }, i}
		<button
			type="button"
			aria-label={t('rate', name, i + 1)}
			aria-pressed={value === i + 1}
			onclick={() => (value = value === i + 1 ? null : i + 1)}>{i + 1}</button
		>
	{/each}
</div>

<style>
	div {
		display: grid;
		grid-template-columns: repeat(10, minmax(0, 1fr));
		gap: 5px;
		margin-top: 8px;
	}
	button {
		padding: 0;
		border-radius: 12px;
	}
	:global(.dark) button[aria-pressed='true'] {
		background: var(--on-ground);
		border-color: var(--on-ground);
		color: var(--ground);
	}
	@media (max-width: 700px) {
		div {
			grid-template-columns: repeat(5, 1fr);
		}
	}
</style>
