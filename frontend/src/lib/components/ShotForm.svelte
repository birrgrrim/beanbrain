<script lang="ts">
	import { untrack } from 'svelte';
	import { api, type Coffee } from '#lib/api.ts';
	import { brews, GOAL, ownGrind, usualGrams, type Gear } from '#lib/grind.ts';
	import Timer from './Timer.svelte';
	import { num, t } from '#lib/i18n.svelte.ts';
	import { change, store } from '#lib/store.svelte.ts';

	let { coffee, gear, value, onclose }: { coffee: Coffee; gear: Gear; value: number; onclose: () => void } =
		$props();

	const espresso = untrack(() => gear.setup.method_type === 'espresso');
	let seconds = $state<number | null>(
		untrack(() => (espresso ? GOAL : (brews(coffee, gear).at(-1)?.seconds ?? null)))
	);
	// An espresso is usually twice as heavy as the coffee in the basket.
	let grams = $state<number | null>(
		untrack(
			() =>
				usualGrams(store.coffees, gear) ??
				(espresso && gear.setup.basket_grams ? gear.setup.basket_grams * 2 : null)
		)
	);
	let note = $state('');
	let saving = $state(false);

	async function save(event: SubmitEvent) {
		event.preventDefault();
		saving = true;
		const data = {
			grinder_id: gear.grinder.id,
			brew_setup_id: gear.setup.id,
			setting: value,
			seconds,
			grams,
			notes: note.trim() || null
		};
		// What the toast will say, worked out before the brew is saved.
		const row = { ...data, id: 0, created_at: new Date().toISOString().slice(0, -1) };
		const after = { ...coffee, grinder_settings: [...coffee.grinder_settings, row] };
		const all = store.coffees.map((c) => (c.id === coffee.id ? after : c));
		const next = ownGrind(after, gear, usualGrams(all, gear), all)!;
		let made = 0;
		const saved = await change(
			async () => (made = (await api.coffees.addGrind(coffee.id, data)).id),
			next.reason === 'found'
				? t('saidFound', num(value))
				: next.reason === 'kept'
					? t('saidSaved')
					: t('saidNext', num(next.value)),
			() => api.coffees.removeGrind(coffee.id, made)
		);
		saving = false;
		if (saved) onclose();
	}
	const move = (by: number) => (seconds = Math.max(1, (seconds ?? 0) + by));
</script>

<form onsubmit={save}>
	<p class="lead">{t('grindIs', num(value))}. {t('howLong')}</p>
	<div class="seconds">
		<button type="button" aria-label={t('less')} onclick={() => move(-1)}>−</button>
		<Timer {seconds} {espresso}>
			<input
				class="n"
				type="number"
				inputmode="decimal"
				min="1"
				max="3600"
				step="any"
				required
				aria-label={t('seconds')}
				bind:value={seconds}
				onfocus={(e) => e.currentTarget.select()}
			/>
			<span>{t('secondsUnit')}</span>
		</Timer>
		<button type="button" aria-label={t('more')} onclick={() => move(1)}>+</button>
	</div>
	<div class="two">
		<label>
			<span class="cup">
				<svg viewBox="0 0 24 20" width="22" aria-hidden="true"><path d="M3 3h14v7a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6ZM17 5h2a2.5 2.5 0 0 1 0 6h-2M2 19h16" /></svg>
				{t('grams')}
			</span>
			<input type="number" inputmode="decimal" min="1" max="5000" step="any" bind:value={grams} />
		</label>
		<label>{t('note')}<input bind:value={note} placeholder={t('optional')} /></label>
	</div>
	<div class="acts">
		<button class="fill" disabled={saving}>{t('save')}</button>
		<button type="button" onclick={onclose}>{t('cancel')}</button>
	</div>
</form>

<style>
	form {
		max-width: 480px;
	}
	.lead {
		margin-top: 18px;
		font-weight: 700;
	}
	.seconds {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 14px;
		margin-top: 8px;
	}
	.seconds button {
		width: 56px;
		height: 56px;
		flex: none;
		border-radius: 50%;
		padding: 0;
		font-size: 28px;
		line-height: 1;
	}
	.seconds input {
		outline: 0;
		width: 130px;
		height: 72px;
		min-height: 0;
		border: 0;
		padding: 0;
		font: 800 76px/1 var(--display);
		text-align: center;
		appearance: textfield;
	}
	.seconds input::-webkit-inner-spin-button {
		appearance: none;
	}
	.two {
		display: grid;
		grid-template-columns: 130px minmax(0, 1fr);
		gap: 12px;
		margin-top: 12px;
	}
	/* The ring of the timer is close, so the focus is a line under the number. */
	.seconds input:focus-visible {
		text-decoration: underline 3px;
		text-underline-offset: 6px;
	}
	.seconds span {
		font-size: 15px;
		line-height: 1;
	}
	.cup {
		display: flex;
		align-items: center;
		gap: 6px;
	}
	.cup path {
		fill: none;
		stroke: var(--crema);
		stroke-width: 2;
		stroke-linecap: round;
	}
	label {
		display: grid;
		gap: 4px;
		font-weight: 600;
	}
</style>
