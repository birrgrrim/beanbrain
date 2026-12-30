<script lang="ts">
	import { api, type Coffee } from '#lib/api.ts';
	import { brews, clamp, cleaningsBefore, GOAL, TOLERANCE } from '#lib/grind.ts';
	import { dayOf, num, t } from '#lib/i18n.svelte.ts';
	import { change, needsGrind, store } from '#lib/store.svelte.ts';
	import Collar from './Collar.svelte';
	import Gear from './Gear.svelte';
	import Num from './Num.svelte';
	import ShotForm from './ShotForm.svelte';

	let { coffee }: { coffee: Coffee } = $props();

	const FROM = { country: 'sameCountry', region: 'sameRegion', all: 'otherCoffee' } as const;
	// The part of the scale that the track shows, in seconds.
	const [SHORT, LONG] = [10, 40];
	const place = (seconds: number) =>
		Math.min(97, Math.max(3, ((seconds - SHORT) / (LONG - SHORT)) * 100));

	const gear = $derived(store.gear);
	const next = $derived(store.next(coffee));
	const history = $derived(gear ? brews(coffee, gear).toReversed() : []);
	const espresso = $derived(gear?.setup.method_type === 'espresso');

	let tried = $state<number | null>(null);
	let typing = $state(false);
	let recording = $state(false);
	const value = $derived(tried ?? next?.value ?? null);
	const changed = $derived(tried !== null && tried !== next?.value);

	function move(direction: 1 | -1) {
		if (gear) tried = clamp((value ?? 0) + direction * gear.grinder.step, gear.grinder);
	}
	function typed(text: string) {
		typing = false;
		const entered = Number(text.replace(',', '.'));
		if (gear && text.trim() && Number.isFinite(entered)) tried = clamp(entered, gear.grinder);
	}
	function reset() {
		tried = null;
		recording = false;
	}
	const add = (row: Parameters<typeof api.coffees.addGrind>[1]) => api.coffees.addGrind(coffee.id, row);

	async function keep() {
		if (!gear || value === null) return;
		const row = {
			grinder_id: gear.grinder.id,
			brew_setup_id: gear.setup.id,
			setting: value,
			seconds: null,
			grams: null,
			notes: null
		};
		let made = 0;
		const kept = await change(
			async () => (made = (await add(row)).id),
			t('saidNext', num(value)),
			() => api.coffees.removeGrind(coffee.id, made)
		);
		if (kept) tried = null;
	}

	function focus(input: HTMLInputElement) {
		input.focus();
		input.select();
	}
</script>

{#if gear}
	<div class="gear"><Gear onchange={reset} /></div>
	{#if !needsGrind(gear.setup)}
		<p class="lead">{t('noGrindNeeded')}</p>
	{:else if recording && value !== null}
		<ShotForm {coffee} {gear} {value} onclose={reset} />
	{:else}
		<div class="brew">
			<div>
				<p class="lead">
					{t('setTo')}
					{#if next?.state}<span>{t(next.state)}</span>{/if}
				</p>
				{#if value !== null}<Collar {value} grinder={gear.grinder} />{/if}
				<div class="dial">
					<button class="step" aria-label={t('finer')} onclick={() => move(-1)}>−</button>
					{#if typing}
						<input
							class="n"
							inputmode="decimal"
							aria-label={t('typeGrind')}
							value={value === null ? '' : num(value)}
							{@attach focus}
							onblur={(e) => typed(e.currentTarget.value)}
							onkeydown={(e) => {
								if (e.key === 'Enter') e.currentTarget.blur();
							}}
						/>
					{:else}
						<button
							class="n number"
							aria-label={value === null ? t('typeGrind') : t('grindIs', num(value))}
							title={t('typeGrind')}
							onclick={() => (typing = true)}><Num {value} /></button
						>
					{/if}
					<button class="step" aria-label={t('coarser')} onclick={() => move(1)}>+</button>
				</div>
				<p>
					{#if changed && next}
						{t('byHand', num(next.value))}
					{:else if next?.similar}
						{t(FROM[next.similar.from])}:
						{#each next.similar.coffees.slice(0, 5) as { coffee: other, setting }, i (other.id)}{i
								? ', '
								: ''}<a href="/coffees/{other.id}">{other.name}</a>&nbsp;<b>{num(setting)}</b>{/each}.
					{:else if next?.own}
						{const { last, reason } = $derived(next.own)}
						{#if reason === 'shifted'}
							{t('whyShifted', num(next.own.before!))}
						{:else if reason === 'stale'}
							{t('whyStale')}
						{:else if reason === 'kept'}
							{t(last.seconds === null ? 'whyKept' : 'whyLast')}
						{:else}
							{t('whyTook', num(last.setting), num(last.seconds ?? 0))}{last.grams
								? t('whyGrams', num(last.grams))
								: ''}: {t(reason === 'found' ? 'whyFound' : reason === 'slow' ? 'whySlow' : 'whyFast')}
						{/if}
					{:else}
						{t('noGrind')}
					{/if}
				</p>
				<div class="acts">
					<button class="fill" disabled={value === null} onclick={() => (recording = true)}>
						{t('record')}
					</button>
					{#if changed && value !== null}
						<button onclick={keep}>{t('keep', num(value))}</button>
						<button onclick={() => (tried = null)}>{t('back')}</button>
					{/if}
				</div>
			</div>
			{#if history.length}
				<div>
					<div class="head">
						<b>{t('brews')}</b>
						{#if espresso}<span>{t('goal', GOAL)}</span>{/if}
					</div>
					<ul>
						{#each history as brew, i (brew.id)}
							{const period = $derived(cleaningsBefore(brew, gear.grinder))}
							{const above = $derived(i ? cleaningsBefore(history[i - 1], gear.grinder) : gear.grinder.cleanings.length)}
							{#if above > period}
								<li class="cleaned">{t('cleanedOn', dayOf(gear.grinder.cleanings[above - 1].cleaned_at))}</li>
							{/if}
							{const about = $derived([
								brew.created_at && dayOf(brew.created_at),
								brew.grams !== null && t('inCup', num(brew.grams)),
								brew.notes
							].filter(Boolean))}
							<li>
								<span class="n">{num(brew.setting)}</span>
								{#if espresso && brew.seconds !== null}
									<span class="track" aria-hidden="true">
										<i
											style="left:{place(GOAL - TOLERANCE)}%;right:{100 - place(GOAL + TOLERANCE)}%"
										></i>
										<u style="left:{place(brew.seconds)}%"></u>
									</span>
								{:else}<span></span>{/if}
								<b>{brew.seconds === null ? '–' : t('sec', num(brew.seconds))}</b>
								<button
									aria-label={t('removeBrew', num(brew.setting))}
									onclick={() =>
										change(
											() => api.coffees.removeGrind(coffee.id, brew.id),
											t('saidBrewRemoved'),
											// Older brews would end up last, so only the newest can come back.
											brew === history[0] ? () => add(brew) : undefined
										)}>×</button
								>
								{#if about.length}<p>{about.join(' · ')}</p>{/if}
							</li>
						{/each}
					</ul>
				</div>
			{/if}
		</div>
	{/if}
{:else}
	<p class="lead">{t('needGear')} <a href="/settings">{t('settings')}</a></p>
{/if}

<style>
	.gear:not(:empty) {
		margin-top: 14px;
	}
	.brew {
		max-width: 480px;
	}
	.lead {
		margin-top: 18px;
		font-weight: 700;
	}
	.lead span {
		margin-left: 6px;
		padding: 1px 10px;
		border: 1.5px solid var(--crema);
		border-radius: 14px;
		color: var(--crema);
		font-size: 15px;
	}
	.dial {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 10px;
		margin-block: -6px 10px;
	}
	.number,
	.dial input {
		border: 0;
		border-radius: 12px;
		padding: 0;
		font-family: var(--display);
		font-weight: 800;
		font-size: clamp(108px, 32vw, 140px);
		line-height: 0.88;
		letter-spacing: -0.02em;
		text-align: center;
	}
	.dial input {
		width: 2.4ch;
	}
	.step {
		flex: none;
		width: 56px;
		height: 56px;
		border-radius: 50%;
		padding: 0;
		font-size: 28px;
		line-height: 1;
	}
	.head {
		display: flex;
		justify-content: space-between;
		margin-top: 18px;
		font-size: 15px;
	}
	ul {
		list-style: none;
		margin: 6px 0 0;
		padding: 0;
	}
	li {
		display: grid;
		grid-template-columns: 54px minmax(0, 1fr) auto 44px;
		gap: 0 10px;
		align-items: center;
		padding-block: 4px;
		border-top: 1px solid #f9ede133;
	}
	.cleaned {
		display: block;
		padding-block: 8px;
		color: var(--crema);
		font-size: 15px;
	}
	li .n {
		font-size: 28px;
	}
	li button {
		border: 0;
		padding: 0;
		font-size: 20px;
	}
	li p {
		grid-column: 2/-1;
		padding-bottom: 6px;
		font-size: 15px;
		overflow-wrap: anywhere;
	}
	.track {
		position: relative;
		height: 18px;
		border-radius: 9px;
		background: #f9ede11f;
	}
	.track i {
		position: absolute;
		inset-block: 0;
		background: color-mix(in srgb, var(--crema) 35%, transparent);
	}
	.track u {
		position: absolute;
		top: 2px;
		width: 14px;
		height: 14px;
		margin-left: -7px;
		border-radius: 50%;
		background: var(--on-ground);
	}
</style>
