import { api, type BrewSetup, type Coffee, type Grinder, type Suggestion, type Taster } from './api.ts';
import { flavoursOf } from './flavours.ts';
import { flavourName, methodName, originName, t } from './i18n.svelte.ts';

const GRINDER = 'beanbrain-grinder';
const SETUP = 'beanbrain-brew-setup';

class Store {
	coffees = $state.raw<Coffee[]>([]);
	tasters = $state.raw<Taster[]>([]);
	grinders = $state.raw<Grinder[]>([]);
	setups = $state.raw<BrewSetup[]>([]);
	suggestions = $state.raw<Suggestion[]>([]);
	status = $state<'loading' | 'ready' | 'failed'>('loading');
	#grinderId = $state(Number(localStorage.getItem(GRINDER)));
	#setupId = $state(Number(localStorage.getItem(SETUP)));

	// Without a choice: the grinder and setup that have the most settings.
	grinder = $derived(this.#pick(this.grinders, this.#grinderId, 'grinder_id'));
	setup = $derived(this.#pick(this.setups, this.#setupId, 'brew_setup_id'));
	open = $derived(this.coffees.find((c) => c.opened_at !== null));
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
			[this.coffees, this.tasters, this.grinders, this.setups, this.suggestions] = await Promise.all([
				api.coffees.list(),
				api.tasters.list(),
				api.grinders.list(),
				api.setups.list(),
				api.suggestions.list()
			]);
			this.tasters = [...this.tasters].sort((a, b) => a.id - b.id);
			this.status = 'ready';
		} catch {
			// Old data on the screen is better than none.
			if (this.status !== 'ready') this.status = 'failed';
		}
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
	`${methodName(setup.method_type)}, ${equipmentName(setup)}`;

export const rating = (coffee: Coffee, taster: number, setup = store.setup?.id) =>
	coffee.reviews.find((r) => r.taster_id === taster && r.brew_setup_id === setup);

/** "Ethiopia, peach, orange" */
export const summary = (coffee: Coffee) =>
	[coffee.origin_ref && originName(coffee.origin_ref), ...flavoursOf(coffee).map(flavourName)]
		.filter(Boolean)
		.join(', ');

export type Ratings = Record<number, { rating: number | null; comment: string }>;

/** Saves what changed. With `finish` the bag is also no longer at home. Offers to undo all of it. */
export function saveRatings(coffee: Coffee, ratings: Ratings, finish: boolean): Promise<boolean> {
	const setup = store.setup?.id;
	const undo: (() => Promise<unknown>)[] = [];

	const save = async () => {
		for (const [key, { rating: value, comment }] of Object.entries(ratings)) {
			const taster_id = Number(key);
			const old = rating(coffee, taster_id, setup);
			const text = comment.trim() || null;
			if ((old?.rating ?? null) === value && (value === null || (old?.comment ?? null) === text)) continue;
			if (value === null) {
				if (old) await api.coffees.removeReview(coffee.id, old.id);
			} else {
				const saved = await api.coffees.rate(coffee.id, {
					taster_id,
					brew_setup_id: setup,
					rating: value,
					comment: text
				});
				if (!old) undo.push(() => api.coffees.removeReview(coffee.id, saved.id));
			}
			if (old) {
				undo.push(() =>
					api.coffees.rate(coffee.id, {
						taster_id,
						brew_setup_id: setup,
						rating: old.rating,
						comment: old.comment
					})
				);
			}
		}
		if (finish) {
			await api.coffees.finish(coffee.id);
			undo.push(() => api.coffees.open(coffee.id));
		}
	};
	return change(save, finish ? t('saidDone', coffee.name) : t('saidSaved'), async () => {
		for (const step of undo) await step();
	});
}

export function openBag(coffee: Coffee): Promise<boolean> {
	const before = store.open;
	return change(
		() => api.coffees.open(coffee.id),
		t('saidOpen', coffee.name),
		async () => {
			await api.coffees.update(coffee.id, { in_stock: false });
			if (coffee.in_stock) await api.coffees.update(coffee.id, { in_stock: true });
			if (before) await api.coffees.open(before.id);
		}
	);
}
