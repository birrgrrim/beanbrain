import { expect, test } from 'vitest';
import type { BrewSetup, Coffee, Grinder } from './api.ts';
import { clamp, nudge, ownGrind, suggestGrind, usualGrams, type Gear } from './grind.ts';

const grinder = (step: number, range_max: number | null): Grinder => ({
	id: 1,
	manufacturer: 'Test',
	model: null,
	range_min: 0,
	range_max,
	step,
	cleanings: []
});
const gear = (method_type: BrewSetup['method_type'] = 'espresso', id = 1): Gear => ({
	grinder: { ...grinder(0.1, 90), id },
	setup: { id: 1, method_type, manufacturer: 'Test', model: null, basket_grams: 18 }
});
const COUNTRIES = ['', 'Colombia', 'Kenya', 'Ethiopia', 'Hawaii'];
const coffee = (id: number, origin_id: number | null, ...brews: (number | [number, number, number?])[]) =>
	({
		id,
		origin_id,
		origin_ref: origin_id && { id: origin_id, name_en: COUNTRIES[origin_id], name_uk: '' },
		grinder_settings: brews.map((brew, i) => {
			const [setting, seconds = null, grams = null] = typeof brew === 'number' ? [brew] : brew;
			return { id: i, grinder_id: 1, brew_setup_id: 1, setting, seconds, grams, notes: null, created_at: null };
		})
	}) as Coffee;

test('a fine scale needs five steps for a change', () => {
	expect(nudge(grinder(0.1, 90))).toBe(0.5);
	expect(nudge(grinder(1, 300))).toBe(1);
	expect(nudge(grinder(0.1, null))).toBe(0.1);
});

test('stays on the scale', () => {
	expect(clamp(-1, grinder(1, 90))).toBe(0);
	expect(clamp(90.5, grinder(1, 90))).toBe(90);
	expect(clamp(17.1 + 0.2, grinder(0.1, null))).toBe(17.3);
});

const next = (...brews: (number | [number, number, number?])[]) => {
	const c = coffee(1, null, ...brews);
	const found = ownGrind(c, gear(), usualGrams([c], gear()));
	return found && [found.value, found.reason];
};

test('a brew near 25 seconds is found, a setting without seconds is kept', () => {
	expect(next()).toBeNull();
	expect(next(18, 17.5)).toEqual([17.5, 'kept']);
	expect(next([17, 23])).toEqual([17, 'found']);
	expect(next([17, 40], [18, 27])).toEqual([18, 'found']);
});

test('slow needs a coarser grind, fast a finer one', () => {
	expect(next([17, 31])).toEqual([17.5, 'slow']);
	expect(next([17, 40])).toEqual([18, 'slow']);
	expect(next([17, 19])).toEqual([16.5, 'fast']);
	expect(next([0.2, 5])).toEqual([0, 'fast']);
});

test('two brews tell how much to move', () => {
	expect(next([17, 33], [17.5, 29])).toEqual([18, 'slow']);
	expect(next([17, 35], [18, 15])).toEqual([17.5, 'fast']);
	// A tiny difference would send it far away.
	expect(next([17, 40], [17.5, 39])).toEqual([19, 'slow']);
	// The coarser one was slower: something else went wrong, so it is not used.
	expect(next([17, 30], [18, 33])).toEqual([18.5, 'slow']);
});

test('a longer drink is not a slower one', () => {
	expect(next([17, 25, 36], [17, 25, 36], [17, 35, 50])).toEqual([17, 'found']);
});

test('only espresso has a goal', () => {
	expect(ownGrind(coffee(1, null, [24, 180]), gear('pourover'), null)?.reason).toBe('kept');
	expect(ownGrind(coffee(1, null, 18), gear('espresso', 2), null)).toBeNull();
});

test('suggests from the same country, then from its neighbours, then from everything', () => {
	const all = [coffee(1, 1, 21), coffee(2, 1, 20), coffee(3, 2, 15), coffee(4, 2, 16), coffee(5, 3)];
	const suggest = (c: Coffee, grinder = 1) => {
		const found = suggestGrind(c, all, gear('espresso', grinder));
		return found && [found.from, found.value, found.coffees.map((k) => k.coffee.id)];
	};
	expect(suggest(coffee(9, 1))).toEqual(['country', 20, [2, 1]]);
	expect(suggest(all[4])).toEqual(['region', 15, [3, 4]]);
	expect(suggest(coffee(9, 4))).toEqual(['all', 16, [3, 4, 2, 1]]);
	expect(suggest(coffee(9, null))).toEqual(['all', 16, [3, 4, 2, 1]]);
	expect(suggest(all[0])).toEqual(['country', 20, [2]]);
	expect(suggest(coffee(9, 1), 7)).toBeNull();
});

test('after a cleaning the old settings move with the scale', () => {
	const cleaned = (...shifts: (number | null)[]): Gear => ({
		...gear(),
		grinder: {
			...gear().grinder,
			cleanings: shifts.map((shift, id) => ({ id, cleaned_at: `2026-0${id + 2}-01T00:00:00`, shift }))
		}
	});
	const dated = (c: Coffee, ...dates: (string | null)[]) => ({
		...c,
		grinder_settings: c.grinder_settings.map((s, i) => ({ ...s, created_at: dates[i] }))
	});
	const old = dated(coffee(1, 1, 17), null);
	const own = (c: Coffee, gear: Gear, all = [c]) => {
		const { value, reason } = ownGrind(c, gear, null, all)!;
		return [value, reason];
	};
	expect(own(old, cleaned(-3))).toEqual([14, 'shifted']);
	expect(own(old, cleaned(-3, 0.5))).toEqual([14.5, 'shifted']);
	expect(own(dated(coffee(1, 1, 17), '2026-02-20T08:00:00'), cleaned(-3, 0.5))).toEqual([17.5, 'shifted']);
	expect(own(old, cleaned(null))).toEqual([17, 'stale']);
	// Without a number it is seen on a coffee that was brewed on both sides. Old brews do not count as tries.
	const both = dated(coffee(2, 2, [18, 25], [15, 31]), '2026-01-05T08:00:00', '2026-02-05T08:00:00');
	expect(own(both, cleaned(null))).toEqual([15.5, 'slow']);
	expect(own(old, cleaned(null), [old, both])).toEqual([14.5, 'shifted']);
	// A new coffee starts from settings that still fit, even if they are from another country.
	const fresh = dated(coffee(3, 3, 14), '2026-02-05T08:00:00');
	expect(suggestGrind(coffee(9, 1), [old, fresh], cleaned(null))?.value).toBe(14);
	expect(suggestGrind(coffee(9, 1), [old, fresh], cleaned(-2))?.value).toBe(15);
});
