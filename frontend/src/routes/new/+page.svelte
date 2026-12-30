<script lang="ts">
	import { goto } from '$app/navigation';
	import { api, type CoffeeInput } from '#lib/api.ts';
	import CoffeeForm from '#lib/components/CoffeeForm.svelte';
	import { t } from '#lib/i18n.svelte.ts';
	import { store, toast } from '#lib/store.svelte.ts';

	let url = $state('');
	let searching = $state(false);
	let problem = $state('');

	async function added(coffee: { id: number; name: string }) {
		await store.load();
		toast.say(t('saidHome', coffee.name));
		await goto(`/coffees/${coffee.id}`);
	}

	async function find(event: SubmitEvent) {
		event.preventDefault();
		searching = true;
		problem = '';
		try {
			await added(await api.coffees.fromUrl(url.trim()));
		} catch (error) {
			problem = t('failed', (error as Error).message);
		}
		searching = false;
	}
	const create = async (data: CoffeeInput) =>
		added(await api.coffees.create({ ...data, in_stock: true }));
</script>

<svelte:head><title>{t('newBag')} · BeanBrain</title></svelte:head>

<div class="w narrow">
	<section>
		<h1>{t('newBag')}</h1>
		<p class="hint">{t('linkHint')}</p>
		<form class="link" onsubmit={find}>
			<input
				type="url"
				required
				bind:value={url}
				aria-label={t('link')}
				placeholder="https://madheadscoffee.com/p/…"
			/>
			<button class="fill" disabled={searching}>{searching ? t('searching') : t('add')}</button>
		</form>
		{#if problem}<p role="alert" class="hint">{problem}</p>{/if}
		<details>
			<summary>{t('orManual')}</summary>
			<CoffeeForm submitText={t('add')} onsave={create} />
		</details>
	</section>
</div>

<style>
	.hint {
		margin-top: 8px;
	}
	.link {
		display: flex;
		flex-wrap: wrap;
		gap: 10px;
		margin-top: 16px;
	}
	.link input {
		flex: 1 1 260px;
	}
	details {
		margin-top: 24px;
	}
	summary {
		padding-block: 10px;
		cursor: pointer;
	}
</style>
