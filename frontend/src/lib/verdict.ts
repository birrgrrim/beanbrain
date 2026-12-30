export interface Opinion {
	name: string;
	rating: number | null;
}
export type Verdict =
	| { kind: 'none' | 'all' | 'fine' | 'no' }
	| { kind: 'some'; likes: string[]; dislikes: string[] };

export const GOOD = 8;
const BAD = 6;

/** Whether to buy a coffee again. */
export function verdict(opinions: Opinion[]): Verdict {
	const rated = opinions.filter((o) => o.rating !== null);
	const likes = rated.filter((o) => o.rating! >= GOOD).map((o) => o.name);
	const dislikes = rated.filter((o) => o.rating! <= BAD).map((o) => o.name);
	if (!rated.length) return { kind: 'none' };
	if (likes.length === opinions.length) return { kind: 'all' };
	if (likes.length) return { kind: 'some', likes, dislikes };
	return { kind: dislikes.length ? 'no' : 'fine' };
}
