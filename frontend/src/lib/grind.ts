import type { BrewSetup, Coffee, Grinder, GrindSetting } from './api.ts';

export interface Gear {
	grinder: Grinder;
	setup: BrewSetup;
}

/** An espresso should take this many seconds from the first drop, give or take. */
export const GOAL = 25;
export const TOLERANCE = 2;

/** All brews with this grinder and setup, oldest first. */
export const brews = (coffee: Coffee, { grinder, setup }: Gear) =>
	coffee.grinder_settings.filter((s) => s.grinder_id === grinder.id && s.brew_setup_id === setup.id);

/** What usually ends up in the cup, so that a longer drink does not look like a finer grind. */
export function usualGrams(all: Coffee[], gear: Gear): number | null {
	const grams = all.flatMap((c) => brews(c, gear)).flatMap((s) => s.grams ?? []);
	return grams.sort((a, b) => a - b)[Math.floor(grams.length / 2)] ?? null;
}

export interface OwnGrind {
	value: number;
	/** `kept`: only the setting is known, not how it went. */
	reason: 'found' | 'slow' | 'fast' | 'kept';
	last: GrindSetting;
}

/** What to set next, judged by the brews of this coffee. A larger number is a coarser grind. */
export function ownGrind(coffee: Coffee, gear: Gear, usual: number | null): OwnGrind | null {
	const history = brews(coffee, gear);
	const last = history.at(-1);
	if (!last) return null;
	const time = (s: GrindSetting) =>
		s.seconds === null ? null : s.seconds * (usual && s.grams ? usual / s.grams : 1);
	const took = time(last);
	if (took === null || gear.setup.method_type !== 'espresso') {
		return { value: last.setting, reason: 'kept', last };
	}
	const off = took - GOAL;
	if (Math.abs(off) <= TOLERANCE) return { value: last.setting, reason: 'found', last };

	// Two different settings tell how much this coffee reacts, unless they contradict each other.
	const slope = history
		.slice(0, -1)
		.reverse()
		.map((s) => ((time(s) ?? NaN) - took) / (s.setting - last.setting))
		.find((s) => Number.isFinite(s) && s < 0);
	const press = nudge(gear.grinder);
	let move = slope ? -off / slope : Math.sign(off) * press * (Math.abs(off) > 8 ? 2 : 1);
	move = Math.min(3 * press, Math.max(-3 * press, move));
	if (Math.abs(move) < gear.grinder.step) move = Math.sign(off) * gear.grinder.step;
	const value = Math.round((last.setting + move) / gear.grinder.step) * gear.grinder.step;
	return { value: clamp(value, gear.grinder), reason: off > 0 ? 'slow' : 'fast', last };
}

/** A change that can be tasted. Very fine scales need several steps for it. */
export function nudge({ step, range_min, range_max }: Grinder): number {
	const steps = range_max === null ? 0 : (range_max - range_min) / step;
	return round(steps > 500 ? step * 5 : step);
}

export const round = (value: number) => Math.round(value * 100) / 100;

export function clamp(value: number, { range_min, range_max }: Grinder): number {
	return round(Math.min(range_max ?? Infinity, Math.max(range_min, value)));
}

// Neighbours grow similar coffee. Other countries are compared only with themselves.
const REGIONS = [
	['Ethiopia', 'Kenya', 'Tanzania', 'Rwanda', 'Burundi', 'Uganda', 'DR Congo', 'Yemen'],
	['Costa Rica', 'Guatemala', 'Honduras', 'El Salvador', 'Nicaragua', 'Panama', 'Mexico', 'Jamaica'],
	['Colombia', 'Brazil', 'Peru', 'Bolivia', 'Ecuador'],
	['Indonesia', 'Bali', 'Sumatra', 'Java', 'Sulawesi', 'Papua New Guinea', 'Philippines'],
	['Vietnam', 'India', 'Myanmar', 'Thailand', 'China', 'Yunnan']
];
const regionOf = (coffee: Coffee) =>
	REGIONS.find((countries) => countries.includes(coffee.origin_ref?.name_en ?? ''));

export interface Suggestion {
	value: number;
	from: 'country' | 'region' | 'all';
	coffees: { coffee: Coffee; setting: number }[];
}

/** Where to start with a new coffee: the middle setting of the closest ones, and which they are. */
export function suggestGrind(
	coffee: Coffee,
	all: Coffee[],
	gear: Gear,
	usual: number | null = null
): Suggestion | null {
	const known = all.flatMap((other) => {
		const setting = ownGrind(other, gear, usual)?.value;
		return other.id === coffee.id || setting === undefined ? [] : [{ coffee: other, setting }];
	});
	const region = regionOf(coffee);
	const groups: [Suggestion['from'], typeof known][] = [
		['country', known.filter((k) => coffee.origin_id !== null && k.coffee.origin_id === coffee.origin_id)],
		['region', known.filter((k) => region && regionOf(k.coffee) === region)],
		['all', known]
	];
	const found = groups.find(([, group]) => group.length);
	if (!found) return null;
	const coffees = [...found[1]].sort((a, b) => a.setting - b.setting);
	return { value: coffees[Math.floor((coffees.length - 1) / 2)].setting, from: found[0], coffees };
}
