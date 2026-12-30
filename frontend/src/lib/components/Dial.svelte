<script lang="ts">
	import { api, type Coffee } from '#lib/api.ts';
	import { clamp, currentGrind, grindHistory, nudge, suggestGrind } from '#lib/grind.ts';
	import { num, t } from '#lib/i18n.svelte.ts';
	import { change, equipmentName, setupName, store } from '#lib/store.svelte.ts';
	import Num from './Num.svelte';
	import Ruler from './Ruler.svelte';

	let { coffee, onfinish }: { coffee: Coffee; onfinish?: () => void } = $props();

	const FROM = { country: 'sameCountry', region: 'sameRegion', all: 'otherCoffee' } as const;

	const grinder = $derived(store.grinder);
	const setup = $derived(store.setup);
	const saved = $derived(currentGrind(coffee, grinder?.id, setup?.id));
	const history = $derived(grindHistory(coffee, grinder?.id, setup?.id));
	const suggested = $derived(suggestGrind(coffee, store.coffees, grinder?.id, setup?.id));

	let tried = $state<number | null>(null);
	let typing = $state(false);
	const start = $derived(
		saved ?? suggested?.value ?? (grinder ? clamp((grinder.range_max ?? 40) / 2, grinder) : 0)
	);
	const value = $derived(tried ?? start);
	const changed = $derived(tried !== null && tried !== saved);

	function move(direction: 1 | -1) {
		if (grinder) tried = clamp(value + direction * nudge(grinder), grinder);
	}

	function typed(text: string) {
		typing = false;
		const entered = Number(text.replace(',', '.'));
		if (grinder && text.trim() && Number.isFinite(entered)) tried = clamp(entered, grinder);
	}

	async function keep() {
		if (!grinder || !setup) return;
		const data = { grinder_id: grinder.id, brew_setup_id: setup.id, setting: value };
		let made = 0;
		const kept = await change(
			async () => (made = (await api.coffees.addGrind(coffee.id, data)).id),
			t('saidGrind', num(value)),
			() => api.coffees.removeGrind(coffee.id, made)
		);
		if (kept) tried = null;
	}

	function focus(input: HTMLInputElement) {
		input.focus();
		input.select();
	}
</script>

{#if grinder && setup}
	<div class="dial">
		{#if typing}
			<input
				class="n"
				inputmode="decimal"
				aria-label={t('typeGrind')}
				value={num(value)}
				{@attach focus}
				onblur={(e) => typed(e.currentTarget.value)}
				onkeydown={(e) => {
					if (e.key === 'Enter') e.currentTarget.blur();
					if (e.key === 'Escape') typing = false;
				}}
			/>
		{:else}
			<button
				class="n number"
				aria-label={saved === null && tried === null ? t('grindUnknown') : t('grindIs', num(value))}
				title={t('typeGrind')}
				onclick={() => (typing = true)}
			>
				<Num value={saved === null && tried === null ? null : value} />
			</button>
		{/if}
		<div class="step">
			<button aria-label={t('coarser')} onclick={() => move(1)}>+</button>
			<button aria-label={t('finer')} onclick={() => move(-1)}>−</button>
		</div>
	</div>
	<Ruler {value} saved={saved ?? value} step={nudge(grinder)} max={grinder.range_max} />
	<div class="ends">
		<span>{t('finerEnd')}</span>
		<span class="gear">
			{#if store.grinders.length > 1}
				<button
					class="quiet"
					aria-label={t('switchGrinder', equipmentName(grinder))}
					onclick={() => {
						tried = null;
						store.nextGrinder();
					}}>{equipmentName(grinder)}</button
				>
			{:else}{equipmentName(grinder)}{/if}
			{#if store.setups.length > 1}
				<button
					class="quiet"
					aria-label={t('switchSetup', setupName(setup))}
					onclick={() => {
						tried = null;
						store.nextSetup();
					}}>{setupName(setup)}</button
				>
			{/if}
		</span>
		<span>{t('coarserEnd')}</span>
	</div>
	{#if saved === null && tried === null}
		<p class="hint">
			{#if suggested}
				{t(FROM[suggested.from])}:
				{#each suggested.coffees.slice(0, 5) as { coffee: other, setting }, i (other.id)}{i ? ', ' : ''}<a
						href="/coffees/{other.id}">{other.name}</a
					>&nbsp;<b>{num(setting)}</b>{/each}.
				{t('startWith', num(suggested.value))}
			{:else}
				{t('noGrind')}
			{/if}
		</p>
	{/if}
	<div class="acts">
		{#if changed}
			<button class="fill" onclick={keep}>{t('keep', num(value))}</button>
			<button onclick={() => (tried = null)}>
				{saved === null ? t('dontKeep') : t('leave', num(saved))}
			</button>
		{:else}
			{#if saved === null}
				{#if suggested}
					<button class="fill" onclick={keep}>{t('keep', num(suggested.value))}</button>
				{/if}
			{:else}
				<span class="q">{t('tasteOff')}</span>
				<button onclick={() => move(-1)}>{t('sour')}</button>
				<button onclick={() => move(1)}>{t('bitter')}</button>
			{/if}
			{#if onfinish}<button class="finish" onclick={onfinish}>{t('finished')}</button>{/if}
		{/if}
	</div>
	{#if history.length > 1}
		<p class="hint">
			{t('was')}: {history
				.slice(-6)
				.map((s) => num(s.setting))
				.join(' → ')}
		</p>
	{/if}
{:else}
	<p class="hint">{t('needGear')} <a href="/settings">{t('settings')}</a></p>
	{#if onfinish}<div class="acts"><button onclick={onfinish}>{t('finished')}</button></div>{/if}
{/if}

<style>
	.dial {
		display: flex;
		align-items: center;
		gap: 20px;
		margin-top: 14px;
	}
	.number,
	input {
		font-size: clamp(120px, 21vw, 230px);
		line-height: 0.86;
		letter-spacing: -0.02em;
		font-family: var(--display);
		font-weight: 800;
		border: 0;
		border-radius: 12px;
		padding: 0;
	}
	input {
		background: none;
		width: 3.2ch;
	}
	.step {
		display: grid;
		gap: 10px;
	}
	.step button {
		width: 60px;
		height: 60px;
		border-radius: 50%;
		font-size: 30px;
		padding: 0;
		line-height: 1;
	}
	.ends {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 8px;
		font-size: 15px;
	}
	.gear {
		text-align: center;
	}
	.hint {
		margin-top: 12px;
	}
	.finish {
		margin-left: auto;
	}
	@media (max-width: 700px) {
		.dial {
			justify-content: space-between;
		}
		.number,
		input {
			font-size: min(44vw, 190px);
		}
		.step button {
			width: 56px;
			height: 56px;
		}
		.acts {
			margin-top: 12px;
			gap: 8px;
		}
		.acts button {
			padding: 0 15px;
		}
		.q {
			flex-basis: 100%;
			margin-bottom: -6px;
		}
	}
</style>
