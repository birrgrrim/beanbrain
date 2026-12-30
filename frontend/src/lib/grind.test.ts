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
const coffee = (id: number, origin_id: number | null, ...settings: number[]) =>
	({
		id,
		origin_id,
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

test('suggests from the same country, then from everything', () => {
	const all = [coffee(1, 1, 20), coffee(2, 1, 21), coffee(3, 2, 15), coffee(4, 2, 16), coffee(5, 3)];
	expect(suggestGrind(coffee(9, 1), all, 1, 1)).toEqual({ value: 20, origin: true });
	expect(suggestGrind(all[4], all, 1, 1)).toEqual({ value: 16, origin: false });
	expect(suggestGrind(coffee(9, 1), all, 7, 1)).toBeNull();
});
