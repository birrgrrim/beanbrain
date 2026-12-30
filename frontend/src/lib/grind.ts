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

/** Where to start with a new coffee: the middle setting of the most similar ones. */
export function suggestGrind(
	coffee: Coffee,
	all: Coffee[],
	grinder?: number,
	setup?: number
): { value: number; origin: boolean } | null {
	const known = all.filter((c) => c.id !== coffee.id && currentGrind(c, grinder, setup) !== null);
	const sameOrigin = known.filter((c) => coffee.origin_id !== null && c.origin_id === coffee.origin_id);
	const similar = sameOrigin.length ? sameOrigin : known;
	if (!similar.length) return null;
	const values = similar.map((c) => currentGrind(c, grinder, setup)!).sort((a, b) => a - b);
	return { value: values[Math.floor((values.length - 1) / 2)], origin: sameOrigin.length > 0 };
}
