import { expect, test } from 'vitest';
import type { Coffee, Grinder } from './api.ts';
import { clamp, currentGrind, nudge, suggestGrind } from './grind.ts';

const grinder = (step: number, range_max: number | null): Grinder => ({
	id: 1,
	manufacturer: 'Test',
	model: null,
	range_min: 0,
	range_max,
	step
});
const COUNTRIES = ['', 'Colombia', 'Kenya', 'Ethiopia', 'Hawaii'];
const coffee = (id: number, origin_id: number | null, ...settings: number[]) =>
	({
		id,
		origin_id,
		origin_ref: origin_id && { id: origin_id, name_en: COUNTRIES[origin_id], name_uk: '' },
		grinder_settings: settings.map((setting, i) => ({ id: i, grinder_id: 1, brew_setup_id: 1, setting }))
	}) as Coffee;

test('one press moves a fine scale by five steps', () => {
	expect(nudge(grinder(0.1, 90))).toBe(0.5);
	expect(nudge(grinder(1, 300))).toBe(1);
	expect(nudge(grinder(0.1, null))).toBe(0.1);
});

test('stays on the scale', () => {
	expect(clamp(-1, grinder(1, 90))).toBe(0);
	expect(clamp(90.5, grinder(1, 90))).toBe(90);
	expect(clamp(17.1 + 0.2, grinder(0.1, null))).toBe(17.3);
});

test('the last setting is current', () => {
	expect(currentGrind(coffee(1, null, 18, 17.5), 1, 1)).toBe(17.5);
	expect(currentGrind(coffee(1, null, 18), 2, 1)).toBeNull();
});

test('suggests from the same country, then from its neighbours, then from everything', () => {
	const all = [coffee(1, 1, 21), coffee(2, 1, 20), coffee(3, 2, 15), coffee(4, 2, 16), coffee(5, 3)];
	const suggest = (c: Coffee, grinder = 1) => {
		const found = suggestGrind(c, all, grinder, 1);
		return found && [found.from, found.value, found.coffees.map((k) => k.coffee.id)];
	};
	expect(suggest(coffee(9, 1))).toEqual(['country', 20, [2, 1]]);
	expect(suggest(all[4])).toEqual(['region', 15, [3, 4]]);
	expect(suggest(coffee(9, 4))).toEqual(['all', 16, [3, 4, 2, 1]]);
	expect(suggest(coffee(9, null))).toEqual(['all', 16, [3, 4, 2, 1]]);
	expect(suggest(all[0])).toEqual(['country', 20, [2]]);
	expect(suggest(coffee(9, 1), 7)).toBeNull();
});
