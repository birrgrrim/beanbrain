import { expect, test } from 'vitest';
import { verdict } from './verdict.ts';

const of = (...ratings: (number | null)[]) =>
	verdict(ratings.map((rating, i) => ({ name: 'AB'[i], rating })));

test('tells whether to buy again', () => {
	expect(of(null, null)).toEqual({ kind: 'none' });
	expect(of(8, 10)).toEqual({ kind: 'all' });
	expect(of(7, 7)).toEqual({ kind: 'fine' });
	expect(of(4, null)).toEqual({ kind: 'no' });
	expect(of(7, 6)).toEqual({ kind: 'no' });
	expect(of(9, null)).toEqual({ kind: 'some', likes: ['A'], dislikes: [] });
	expect(of(5, 9)).toEqual({ kind: 'some', likes: ['B'], dislikes: ['A'] });
});
