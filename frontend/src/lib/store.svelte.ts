import { api, type BrewSetup, type Coffee, type Grinder, type Taster } from './api.ts';
import { flavoursOf } from './flavours.ts';
import { brews, ownGrind, shiftAt, suggestGrind, usualGrams, type Gear, type OwnGrind, type Suggestion } from './grind.ts';
import { flavourName, methodName, originName, t } from './i18n.svelte.ts';
import { verdict, type Opinion, type Verdict } from './verdict.ts';

const GRINDER = 'beanbrain-grinder';
const SETUP = 'beanbrain-brew-setup';

export interface Next {
	value: number;
	state: 'tuning' | 'tuned' | 'untried' | 'shifted' | 'stale' | null;
	/** From its own brews, or else from similar coffees. */
	own?: OwnGrind;
	similar?: Suggestion;
}

/** When a bag was last used: opened or brewed. */
const lastUsed = (coffee: Coffee) =>
	[coffee.opened_at ?? '', ...coffee.grinder_settings.map((s) => s.created_at ?? '')].sort().at(-1)!;

class Store {
	coffees = $state.raw<Coffee[]>([]);
	tasters = $state.raw<Taster[]>([]);
	grinders = $state.raw<Grinder[]>([]);
	setups = $state.raw<BrewSetup[]>([]);
	status = $state<'loading' | 'ready' | 'failed'>('loading');
	#grinderId = $state(Number(localStorage.getItem(GRINDER)));
	#setupId = $state(Number(localStorage.getItem(SETUP)));

	// Without a choice: the grinder and setup that have the most settings.
	grinder = $derived(this.#pick(this.grinders, this.#grinderId, 'grinder_id'));
	setup = $derived(this.#pick(this.setups, this.#setupId, 'brew_setup_id'));
	gear = $derived<Gear | null>(
		this.grinder && this.setup ? { grinder: this.grinder, setup: this.setup } : null
	);
	#usual = $derived(this.gear && usualGrams(this.coffees, this.gear));
	opened = $derived(
		this.coffees.filter((c) => c.opened_at).sort((a, b) => lastUsed(b).localeCompare(lastUsed(a)))
	);
	/** The list that was open last, for the way back from a coffee. */
	list = $state<'/' | '/all'>('/');
	home = $derived(this.coffees.filter((c) => c.in_stock));

	#pick<T extends { id: number }>(
		items: T[],
		chosen: number,
		field: 'grinder_id' | 'brew_setup_id'
	): T | undefined {
		const uses = (id: number) =>
			this.coffees.flatMap((c) => c.grinder_settings).filter((s) => s[field] === id).length;
		return (
			items.find((item) => item.id === chosen) ??
			[...items].sort((a, b) => uses(b.id) - uses(a.id) || a.id - b.id)[0]
		);
	}

	async load() {
		try {
			[this.coffees, this.tasters, this.grinders, this.setups] = await Promise.all([
				api.coffees.list(),
				api.tasters.list(),
				api.grinders.list(),
				api.setups.list()
			]);
			this.tasters = [...this.tasters].sort((a, b) => a.id - b.id);
			this.status = 'ready';
		} catch {
			// Old data on the screen is better than none.
			if (this.status !== 'ready') this.status = 'failed';
		}
	}

	/** What to set on the grinder for this coffee. */
	next(coffee: Coffee): Next | null {
		if (!this.gear || !needsGrind(this.gear.setup)) return null;
		const own = ownGrind(coffee, this.gear, this.#usual, this.coffees);
		if (own?.reason === 'shifted' || own?.reason === 'stale') {
			return { value: own.value, state: own.reason, own };
		}
		if (own) {
			const measured = brews(coffee, this.gear).some((s) => s.seconds !== null);
			const espresso = this.gear.setup.method_type === 'espresso';
			const state = own.reason === 'found' ? 'tuned' : measured && espresso ? 'tuning' : null;
			return { value: own.value, state, own };
		}
		const similar = suggestGrind(coffee, this.coffees, this.gear, this.#usual);
		return similar && { value: similar.value, state: 'untried', similar };
	}

	/** How the scale moved at the last cleaning. */
	get lastShift() {
		const last = (this.gear?.grinder.cleanings.length ?? 0) - 1;
		return this.gear && last >= 0 ? shiftAt(last, this.coffees, this.gear, this.#usual) : null;
	}

	nextGrinder() {
		this.#grinderId = after(this.grinders, this.grinder);
		localStorage.setItem(GRINDER, String(this.#grinderId));
	}
	nextSetup() {
		this.#setupId = after(this.setups, this.setup);
		localStorage.setItem(SETUP, String(this.#setupId));
	}
}

function after<T extends { id: number }>(items: T[], item?: T): number {
	return items[(items.findIndex((i) => i.id === item?.id) + 1) % items.length].id;
}

export const store = new Store();

class Toast {
	text = $state('');
	undo = $state.raw<(() => Promise<unknown>) | null>(null);
	#timer: ReturnType<typeof setTimeout> | undefined;

	say(text: string, undo: (() => Promise<unknown>) | null = null) {
		this.text = text;
		this.undo = undo;
		clearTimeout(this.#timer);
		this.#timer = setTimeout(() => this.hide(), 6000);
	}
	hide() {
		this.text = '';
		this.undo = null;
	}
}
export const toast = new Toast();

/** Runs a change, shows its result and offers to undo it. Returns whether it worked. */
export async function change(
	action: () => Promise<unknown>,
	done: string,
	undo?: () => Promise<unknown>
): Promise<boolean> {
	try {
		await action();
	} catch (error) {
		toast.say(t('failed', (error as Error).message));
		await store.load();
		return false;
	}
	await store.load();
	toast.say(done, undo ?? null);
	return true;
}

export const equipmentName = (item: { manufacturer: string; model: string | null }) =>
	[item.manufacturer, item.model].filter(Boolean).join(' ');
export const setupName = (setup: BrewSetup) =>
	[methodName(setup.method_type), equipmentName(setup)].filter(Boolean).join(', ');

/** Drip bags are ground by the roastery. */
export const needsGrind = (setup: BrewSetup) => setup.method_type !== 'dripbag';

export const rating = (coffee: Coffee, taster: number, setup = store.setup?.id) =>
	coffee.reviews.find((r) => r.taster_id === taster && r.brew_setup_id === setup);

/** "Ethiopia, peach, orange" */
export const summary = (coffee: Coffee) =>
	[coffee.origin_ref && originName(coffee.origin_ref), ...flavoursOf(coffee).map(flavourName)]
		.filter(Boolean)
		.join(', ');

export interface Judged {
	/** The way to brew, if ratings were given for several. */
	way: string | null;
	opinions: Opinion[];
	verdict: Verdict;
}

/** What people think of a coffee, for each way to brew. It may be bad as an espresso and good in a drip bag. */
export function judged(coffee: Coffee): Judged[] {
	const rated = (setup: BrewSetup) => (c: Coffee) => c.reviews.some((r) => r.brew_setup_id === setup.id);
	const used = store.setups.filter((setup) => store.coffees.some(rated(setup)));
	const same = (setup: BrewSetup) => used.filter((s) => s.method_type === setup.method_type).length > 1;
	const here = used.filter((setup) => rated(setup)(coffee));
	return (here.length ? here : [null]).map((setup) => {
		const opinions = store.tasters.map(({ id, name }) => ({
			name,
			rating: setup ? (rating(coffee, id, setup.id)?.rating ?? null) : null
		}));
		const way = !setup || used.length < 2 ? null : same(setup) ? setupName(setup) : methodName(setup.method_type);
		return { way, opinions, verdict: verdict(opinions) };
	});
}

export function verdictText({ way, verdict: given }: Judged): string {
	let text: string;
	if (given.kind === 'some') {
		text = t('likedBy', given.likes.join(', '));
		if (given.dislikes.length) text += `, ${t('butNot', given.dislikes.join(', '))}`;
	} else {
		text = given.kind === 'all' ? likedByAll() : t(VERDICTS[given.kind]);
	}
	if (!way) return text;
	// A name keeps its capital letter.
	return `${way}: ${given.kind === 'some' ? text : text[0].toLowerCase() + text.slice(1)}`;
}
/** One person, two or a whole family. */
export const likedByAll = () => t((['liked', 'likedByBoth'] as const)[store.tasters.length - 1] ?? 'likedByAll');
const VERDICTS = { none: 'notRated', fine: 'fine', no: 'dontBuy' } as const;

/** Saves what one person thinks. Without a value the rating is removed. */
export function saveRating(
	coffee: Coffee,
	taster_id: number,
	value: number | null,
	comment?: string
): Promise<boolean> {
	const old = rating(coffee, taster_id);
	const put = (rating: number, text: string | null) =>
		api.coffees.rate(coffee.id, { taster_id, brew_setup_id: store.setup?.id, rating, comment: text });
	let made = 0;
	return change(
		async () => {
			if (value !== null) {
				made = (await put(value, comment === undefined ? (old?.comment ?? null) : comment.trim() || null)).id;
			} else if (old) await api.coffees.removeReview(coffee.id, old.id);
		},
		t('saidSaved'),
		async () => {
			if (old) await put(old.rating, old.comment);
			else await api.coffees.removeReview(coffee.id, made);
		}
	);
}

export function openBag(coffee: Coffee): Promise<boolean> {
	return change(
		() => api.coffees.open(coffee.id),
		t('saidOpen', coffee.name),
		async () => {
			// A bag that leaves home is no longer open. Then it comes back closed.
			await api.coffees.update(coffee.id, { in_stock: false });
			await api.coffees.update(coffee.id, { in_stock: true });
		}
	);
}
