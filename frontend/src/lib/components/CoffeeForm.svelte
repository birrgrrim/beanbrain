<script lang="ts">
	import { untrack } from 'svelte';
	import { api, type Coffee, type CoffeeInput, type Origin, type Roastery } from '#lib/api.ts';
	import { flavourName, i18n, originName, t } from '#lib/i18n.svelte.ts';

	let {
		coffee,
		submitText,
		onsave
	}: { coffee?: Coffee; submitText: string; onsave: (data: CoffeeInput) => Promise<unknown> } = $props();

	const form = $state(
		untrack(() => ({
			name: coffee?.name ?? '',
			roastery: coffee?.roastery_ref.name ?? '',
			origin_id: coffee?.origin_id ?? null,
			process: coffee?.process ?? '',
			roast_level: coffee?.roast_level ?? '',
			flavours: coffee?.roastery_descriptors.map(flavourName).join(', ') ?? '',
			roastery_url: coffee?.roastery_url ?? '',
			image_url: coffee?.image_url ?? '',
			notes: coffee?.notes ?? ''
		}))
	);
	let roasteries = $state.raw<Roastery[]>([]);
	let origins = $state.raw<Origin[]>([]);
	let saving = $state(false);
	let problem = $state('');

	const failed = (error: Error) => (problem = t('failed', error.message));
	Promise.all([api.roasteries.list(), api.origins.list()])
		.then(([r, o]) => ([roasteries, origins] = [r, o]))
		.catch(failed);
	const countries = $derived(
		[...origins].sort((a, b) => originName(a).localeCompare(originName(b), i18n.language))
	);

	async function submit(event: SubmitEvent) {
		event.preventDefault();
		saving = true;
		problem = '';
		try {
			const wanted = form.roastery.trim();
			const known = roasteries.find((r) => r.name.toLowerCase() === wanted.toLowerCase());
			const roastery = known ?? (await api.roasteries.create({ name: wanted }));
			await onsave({
				name: form.name.trim(),
				roastery_id: roastery.id,
				origin_id: form.origin_id,
				process: form.process.trim() || null,
				roast_level: form.roast_level.trim() || null,
				roastery_url: form.roastery_url.trim() || null,
				image_url: form.image_url.trim() || null,
				notes: form.notes.trim() || null,
				flavors: form.flavours.split(',').map((f) => f.trim()).filter(Boolean)
			});
		} catch (error) {
			failed(error as Error);
		}
		saving = false;
	}
</script>

<form class="fields" onsubmit={submit}>
	<label>{t('name')}<input bind:value={form.name} required /></label>
	<div class="two">
		<label>
			{t('roastery')}
			<input bind:value={form.roastery} required list="roasteries" />
			<datalist id="roasteries">
				{#each roasteries as { id, name } (id)}<option value={name}></option>{/each}
			</datalist>
		</label>
		<label>
			{t('country')}
			<select bind:value={form.origin_id}>
				<option value={null}></option>
				{#each countries as origin (origin.id)}<option value={origin.id}>{originName(origin)}</option>{/each}
			</select>
		</label>
		<label>{t('process')}<input bind:value={form.process} /></label>
		<label>{t('roast')}<input bind:value={form.roast_level} /></label>
	</div>
	<label>{t('flavoursHint')}<input bind:value={form.flavours} /></label>
	<label>{t('link')}<input type="url" bind:value={form.roastery_url} /></label>
	<label>{t('photo')}<input type="url" bind:value={form.image_url} /></label>
	<label>{t('notes')}<textarea bind:value={form.notes}></textarea></label>
	{#if problem}<p role="alert">{problem}</p>{/if}
	<div><button class="fill" disabled={saving}>{submitText}</button></div>
</form>
