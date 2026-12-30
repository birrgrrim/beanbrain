<script lang="ts">
	import { api, METHODS, type Backups, type BrewSetup, type Grinder, type Taster } from '#lib/api.ts';
	import Records from '#lib/components/Records.svelte';
	import { i18n, methodName, t } from '#lib/i18n.svelte.ts';
	import { equipmentName, setupName, store, toast } from '#lib/store.svelte.ts';

	let version = $state('');
	api.version().then(
		(answer) => (version = answer.version),
		() => {}
	);

	let backups = $state.raw<Backups>();
	api.backups().then(
		(answer) => (backups = answer),
		() => {}
	);
	const when = (moment: string | null) =>
		moment
			? new Intl.DateTimeFormat(i18n.language, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(moment))
			: t('never');

	const command = `claude mcp add --scope user --transport http beanbrain ${location.origin}/mcp`;
	let commandLine = $state<HTMLElement>();
	async function copy() {
		try {
			await navigator.clipboard.writeText(command);
			toast.say(t('copied'));
		} catch {
			// Not allowed without HTTPS. Select it, so that it can be copied by hand.
			if (commandLine) getSelection()?.selectAllChildren(commandLine);
		}
	}

	/** Creates or updates, depending on whether there is an id. */
	const saver =
		<T,>(to: {
			create: (data: Partial<T>) => Promise<T>;
			update: (id: number, data: Partial<T>) => Promise<T>;
		}) =>
		(id: number | null, data: Omit<T, 'id'>) =>
			id === null ? to.create(data as Partial<T>) : to.update(id, data as Partial<T>);
</script>

<svelte:head><title>{t('settings')} · BeanBrain</title></svelte:head>

<div class="w narrow">
	<section>
		<h1>{t('settings')}</h1>
		<div class="acts" role="group" aria-label={t('language')}>
			<button aria-pressed={i18n.language === 'uk'} onclick={() => (i18n.language = 'uk')}>Українська</button>
			<button aria-pressed={i18n.language === 'en'} onclick={() => (i18n.language = 'en')}>English</button>
		</div>
	</section>

	<Records
		title={t('people')}
		items={store.tasters}
		label={(taster: Taster) => taster.name}
		blank={() => ({ name: '', avatar: null })}
		save={saver(api.tasters)}
		remove={api.tasters.remove}
	>
		{#snippet fields(draft)}
			<label>{t('person')}<input bind:value={draft.name} required /></label>
		{/snippet}
	</Records>

	<Records
		title={t('grinders')}
		items={store.grinders}
		label={equipmentName}
		blank={(): Omit<Grinder, 'id'> => ({
			manufacturer: '',
			model: null,
			range_min: 0,
			range_max: null,
			step: 1
		})}
		save={saver(api.grinders)}
		remove={api.grinders.remove}
	>
		{#snippet fields(draft)}
			<div class="two">
				<label>{t('manufacturer')}<input bind:value={draft.manufacturer} required /></label>
				<label>{t('model')}<input bind:value={draft.model} /></label>
				<label>{t('max')}<input type="number" min="0" step="any" bind:value={draft.range_max} /></label>
				<label>{t('step')}<input type="number" min="0.01" step="any" required bind:value={draft.step} /></label>
			</div>
		{/snippet}
	</Records>

	<Records
		title={t('setups')}
		items={store.setups}
		label={setupName}
		blank={(): Omit<BrewSetup, 'id'> => ({
			method_type: 'espresso',
			manufacturer: '',
			model: null,
			basket_grams: null
		})}
		save={saver(api.setups)}
		remove={api.setups.remove}
	>
		{#snippet fields(draft)}
			<div class="two">
				<label>
					{t('method')}
					<select bind:value={draft.method_type}>
						{#each METHODS as method (method)}<option value={method}>{methodName(method)}</option>{/each}
					</select>
				</label>
				<label>{t('manufacturer')}<input bind:value={draft.manufacturer} required /></label>
				<label>{t('model')}<input bind:value={draft.model} /></label>
				{#if draft.method_type === 'espresso'}
					<label>{t('basket')}<input type="number" min="1" bind:value={draft.basket_grams} /></label>
				{/if}
			</div>
		{/snippet}
	</Records>

	<section>
		<h2>{t('claude')}</h2>
		<p class="hint">{t('claudeHint')}</p>
		<pre bind:this={commandLine}>{command}</pre>
		<p class="mute">{t('claudeHome')}</p>
		<div class="acts"><button onclick={copy}>{t('copy')}</button></div>
	</section>

	{#if backups}
		<section>
			<h2>{t('backups')}</h2>
			<p class="hint">{t('lastBackup', when(backups.last))}</p>
			{#if backups.offsite_expected}<p>{t('lastOffsite', when(backups.last_offsite))}</p>{/if}
		</section>
	{/if}

	{#if version}<section class="mute">BeanBrain {version}</section>{/if}
</div>

<style>
	.hint {
		margin-top: 8px;
	}
	pre {
		background: var(--soft);
		border-radius: 12px;
		padding: 12px 16px;
		margin: 12px 0;
		white-space: pre-wrap;
		overflow-wrap: anywhere;
		font-size: 15px;
	}
</style>
