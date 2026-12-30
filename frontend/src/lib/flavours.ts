import type { Coffee, Descriptor } from './api.ts';

// The first match wins, so "dark chocolate" stands before "chocolate".
const COLOURS: [RegExp, string][] = [
	[/strawberr|goji|dogwood/, '#d92b45'],
	[/raspberr|cherry|pomegranate|red currant|cranberr|arcade|hibiscus|rose/, '#b3174f'],
	[/pineapple|lemon|mango|passion|banana|quince/, '#f7c51e'],
	[/grapefruit|sangria/, '#f77a63'],
	[/orange|kumquat|buckthorn|citrus|tangerine/, '#f58a1f'],
	[/peach|apricot|melon|papaya|stone fruit|tropical/, '#ffb184'],
	[/plum|grape|currant|blackberr|blueberr|mulberr|wine|winey|fig|berry/, '#6b2f63'],
	[/lychee|litchi/, '#e58fa8'],
	[/lime|apple|pear|feijoa|mint|green|lemongrass|kiwi|gooseberr/, '#7f9f3b'],
	[/jasmine|floral|lavender|bergamot|white tea|chamomile/, '#b9a3d0'],
	[/dark chocolate/, '#3c1d15'],
	[/chocolate|cocoa|tobacco/, '#6b3a26'],
	[/tea|rum|cola|dates|raisin|molasses/, '#8a4a22'],
	[/caramel|honey|sugar|toffee|butterscotch|cookie|vanilla|syrup|nut|almond|cashew/, '#d9a866']
];
const PLAIN = '#a08679';

export function flavourColour(descriptor?: Descriptor): string {
	const name = descriptor?.name.toLowerCase() ?? '';
	return COLOURS.find(([words]) => words.test(name))?.[1] ?? PLAIN;
}

/** Fruit tells coffees apart better than chocolate, which most of them have. */
export function flavoursOf(coffee: Coffee): Descriptor[] {
	const common = /chocolate|cocoa|cookie|caramel|tea|nut/i;
	return [...coffee.roastery_descriptors].sort(
		(a, b) => Number(common.test(a.name)) - Number(common.test(b.name))
	);
}

/** The colour of the main flavour, for the stripe in lists. */
export const coffeeStyle = (coffee: Coffee) => `--f:${flavourColour(flavoursOf(coffee)[0])}`;
