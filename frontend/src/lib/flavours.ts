import type { Coffee, Descriptor } from './api.ts';

/** Fruit tells coffees apart better than chocolate, which most of them have. */
export function flavoursOf(coffee: Coffee): Descriptor[] {
	const common = /chocolate|cocoa|cookie|caramel|tea|nut/i;
	return [...coffee.roastery_descriptors].sort(
		(a, b) => Number(common.test(a.name)) - Number(common.test(b.name))
	);
}
