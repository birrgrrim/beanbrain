<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api, type CoffeeInput } from '#lib/api.ts';
	import CoffeeForm from '#lib/components/CoffeeForm.svelte';
	import { t } from '#lib/i18n.svelte.ts';
	import { store, toast } from '#lib/store.svelte.ts';

	const coffee = $derived(store.coffees.find((c) => c.id === Number(page.params.id)));

	async function save(data: CoffeeInput) {
		if (!coffee) return;
		const { id } = coffee;
		await api.coffees.update(id, data);
		await store.load();
		toast.say(t('saidSaved'));
		await goto(`/coffees/${id}`);
	}
</script>

<div class="w narrow">
	<section>
		{#if coffee}
			<h1>{coffee.name}</h1>
			<CoffeeForm {coffee} submitText={t('save')} onsave={save} />
		{:else}
			<h1>{t('notFound')}</h1>
		{/if}
	</section>
</div>
