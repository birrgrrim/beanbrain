import type { Coffee, Grinder } from './api.ts';

/** What was set for this grinder and brew setup, oldest first. The last one is current. */
export const grindHistory = (coffee: Coffee, grinder?: number, setup?: number) =>
	coffee.grinder_settings.filter((s) => s.grinder_id === grinder && s.brew_setup_id === setup);

export const currentGrind = (coffee: Coffee, grinder?: number, setup?: number): number | null =>
	grindHistory(coffee, grinder, setup).at(-1)?.setting ?? null;

/** How far one press moves the setting. Very fine scales would need too many presses. */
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
	grinder?: number,
	setup?: number
): Suggestion | null {
	const known = all.flatMap((other) => {
		const setting = currentGrind(other, grinder, setup);
		return other.id === coffee.id || setting === null ? [] : [{ coffee: other, setting }];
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
