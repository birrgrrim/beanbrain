<script lang="ts">
	import { api } from '#lib/api.ts';
	import { dayOf, num, t } from '#lib/i18n.svelte.ts';
	import { change, equipmentName, store } from '#lib/store.svelte.ts';
	import { round } from '#lib/grind.ts';

	const pad = (n: number) => String(n).padStart(2, '0');
	const now = new Date();
	const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;

	let open = $state(false);
	let day = $state(today);
	let before = $state<number | null>(null);
	let after = $state<number | null>(null);

	const grinder = $derived(store.grinder);
	const last = $derived(grinder?.cleanings.at(-1));

	async function save(event: SubmitEvent) {
		event.preventDefault();
		if (!grinder) return;
		const { id } = grinder;
		const data = {
			// Today means now: what was brewed earlier today was before it.
			...(day === today ? {} : { cleaned_at: new Date(`${day}T00:00`).toISOString() }),
			shift: typeof before === 'number' && typeof after === 'number' ? round(after - before) : null
		};
		let made = 0;
		const saved = await change(
			async () => (made = (await api.grinders.clean(id, data)).id),
			t('saidCleaned'),
			() => api.grinders.removeCleaning(id, made)
		);
		if (saved) {
			open = false;
			before = after = null;
			day = today;
		}
	}
	function remove() {
		if (!grinder || !last) return;
		const { id } = grinder;
		const { cleaned_at, shift } = last;
		change(
			() => api.grinders.removeCleaning(id, last.id),
			t('saidCleaningRemoved'),
			() => api.grinders.clean(id, { cleaned_at: `${cleaned_at}Z`, shift })
		);
	}
</script>

{#if grinder}
	<section>
		<h2>{equipmentName(grinder)}</h2>
		{#if open}
			<form class="fields" onsubmit={save}>
				<label>{t('cleaningDay')}<input type="date" max={today} required bind:value={day} /></label>
				<div class="pair">
					<label>
						{t('wasBefore')}
						<input type="number" inputmode="decimal" step="any" min="0" required={after !== null} bind:value={before} />
					</label>
					<label>
						{t('isAfter')}
						<input type="number" inputmode="decimal" step="any" min="0" required={before !== null} bind:value={after} />
					</label>
				</div>
				<p class="mute">{t('shiftHint')}</p>
				<div class="acts">
					<button class="fill">{t('save')}</button>
					<button type="button" onclick={() => (open = false)}>{t('cancel')}</button>
				</div>
			</form>
		{:else}
			{#if last}
				{const shift = $derived(store.lastShift)}
				<p class="mute">
					{t('cleanedOn', dayOf(last.cleaned_at))} ·
					{shift === null ? t('shiftUnknown') : t('shiftIs', (shift > 0 ? '+' : '') + num(shift).replace('-', '−'))}
				</p>
			{/if}
			<div class="acts">
				<button onclick={() => (open = true)}>{t('cleaned')}</button>
				{#if last}<button class="quiet" onclick={remove}>{t('removeCleaning')}</button>{/if}
			</div>
		{/if}
	</section>
{/if}

<style>
	form {
		max-width: 420px;
	}
	.pair {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 14px;
	}
	.acts {
		margin-top: 12px;
	}
</style>
