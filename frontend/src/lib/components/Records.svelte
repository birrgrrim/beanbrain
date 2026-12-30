<script lang="ts" generics="T extends { id: number }">
	import type { Snippet } from 'svelte';
	import { t } from '#lib/i18n.svelte.ts';
	import { change } from '#lib/store.svelte.ts';

	let {
		title,
		items,
		label,
		blank,
		save,
		remove,
		fields
	}: {
		title: string;
		items: T[];
		label: (item: T) => string;
		blank: () => Omit<T, 'id'>;
		save: (id: number | null, data: Omit<T, 'id'>) => Promise<unknown>;
		remove: (id: number) => Promise<unknown>;
		fields: Snippet<[Omit<T, 'id'>]>;
	} = $props();

	let editing = $state<number | 'new' | null>(null);
	let draft = $state<Omit<T, 'id'>>();

	function edit(item: T | null) {
		editing = item?.id ?? 'new';
		draft = item ? { ...item } : blank();
	}
	async function submit(event: SubmitEvent) {
		event.preventDefault();
		const id = editing === 'new' ? null : (editing as number);
		const data = $state.snapshot(draft) as Omit<T, 'id'>;
		if (await change(() => save(id, data), t('saidSaved'))) editing = null;
	}
	async function drop() {
		const id = editing as number;
		const name = label(items.find((i) => i.id === id)!);
		if (await change(() => remove(id), t('saidRemoved', name))) editing = null;
	}
</script>

<section>
	<h2>{title}</h2>
	<ul>
		{#each items as item (item.id)}
			<li>
				{#if editing === item.id}{@render form()}{:else}
					<span>{label(item)}</span>
					<button class="quiet" aria-label="{t('edit')}: {label(item)}" onclick={() => edit(item)}>
						{t('edit')}
					</button>
				{/if}
			</li>
		{/each}
	</ul>
	{#if editing === 'new'}{@render form()}{:else}
		<div class="acts"><button onclick={() => edit(null)}>{t('add')}</button></div>
	{/if}
</section>

{#snippet form()}
	{#if draft}
		<form class="fields" onsubmit={submit}>
			{@render fields(draft)}
			<div class="acts">
				<button class="fill">{t('save')}</button>
				<button type="button" onclick={() => (editing = null)}>{t('cancel')}</button>
				{#if editing !== 'new'}
					<button type="button" class="quiet" onclick={drop}>{t('remove')}</button>
				{/if}
			</div>
		</form>
	{/if}
{/snippet}

<style>
	ul {
		list-style: none;
		margin: 10px 0 0;
		padding: 0;
	}
	li {
		display: flex;
		justify-content: space-between;
		align-items: center;
		border-bottom: 1px solid var(--line);
		padding-block: 6px;
	}
	form {
		flex: 1;
		padding-bottom: 12px;
	}
	.acts {
		margin-top: 12px;
	}
</style>
