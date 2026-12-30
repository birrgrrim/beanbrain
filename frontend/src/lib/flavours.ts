import type { Coffee, Descriptor } from './api.ts';

// The first match wins, so "dark chocolate" stands before "chocolate".
// [words, stripe in lists, number on the dark ground]
const COLOURS: [RegExp, string, string][] = [
	[/strawberr|goji|dogwood/, '#d92b45', '#ff9a98'],
	[/raspberr|cherry|pomegranate|red currant|cranberr|arcade|hibiscus|rose/, '#b3174f', '#f59abb'],
	[/pineapple|lemon|mango|passion|banana|quince/, '#f7c51e', '#ffd35c'],
	[/grapefruit|sangria/, '#f77a63', '#ffa58f'],
	[/orange|kumquat|buckthorn|citrus|tangerine/, '#f58a1f', '#ffb056'],
	[/peach|apricot|melon|papaya|stone fruit|tropical/, '#ffb184', '#ffc9a6'],
	[/plum|grape|currant|blackberr|blueberr|mulberr|wine|winey|fig|berry/, '#6b2f63', '#d8aed5'],
	[/lychee|litchi/, '#e58fa8', '#ffc2d1'],
	[/lime|apple|pear|feijoa|mint|green|lemongrass|kiwi|gooseberr/, '#7f9f3b', '#cfe08a'],
	[/jasmine|floral|lavender|bergamot|white tea|chamomile/, '#b9a3d0', '#e0d0f2'],
	[/dark chocolate/, '#3c1d15', '#d9a585'],
	[/chocolate|cocoa|tobacco/, '#6b3a26', '#e0ab86'],
	[/tea|rum|cola|dates|raisin|molasses/, '#8a4a22', '#e5ad7a'],
	[/caramel|honey|sugar|toffee|butterscotch|cookie|vanilla|syrup|nut|almond|cashew/, '#d9a866', '#f0cd97']
];
const PLAIN: [string, string] = ['#a08679', '#ecd3bf'];

export function flavourColours(descriptor?: Descriptor): [string, string] {
	const name = descriptor?.name.toLowerCase() ?? '';
	const found = COLOURS.find(([words]) => words.test(name));
	return found ? [found[1], found[2]] : PLAIN;
}

/** Fruit tells coffees apart better than chocolate, which most of them have. */
export function flavoursOf(coffee: Coffee): Descriptor[] {
	const common = /chocolate|cocoa|cookie|caramel|tea|nut/i;
	return [...coffee.roastery_descriptors].sort(
		(a, b) => Number(common.test(a.name)) - Number(common.test(b.name))
	);
}

export function coffeeStyle(coffee: Coffee): string {
	const [stripe, number] = flavourColours(flavoursOf(coffee)[0]);
	return `--f:${stripe};--num:${number}`;
}
