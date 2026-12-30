export interface Descriptor {
	id: number;
	name: string;
	name_uk: string | null;
	category: string;
}
export interface Taster {
	id: number;
	name: string;
	avatar: string | null;
}
export interface Origin {
	id: number;
	name_en: string;
	name_uk: string;
}
export interface Roastery {
	id: number;
	name: string;
}
export interface Cleaning {
	id: number;
	cleaned_at: string;
	shift: number | null;
}
export interface Grinder {
	id: number;
	manufacturer: string;
	model: string | null;
	range_min: number;
	range_max: number | null;
	step: number;
	cleanings: Cleaning[];
}
export const METHODS = ['espresso', 'pourover', 'aeropress', 'frenchpress', 'moka', 'cezve', 'dripbag'] as const;
export type Method = (typeof METHODS)[number];
export interface BrewSetup {
	id: number;
	method_type: Method;
	manufacturer: string;
	model: string | null;
	basket_grams: number | null;
}
export interface GrindSetting {
	id: number;
	grinder_id: number;
	brew_setup_id: number;
	setting: number;
	seconds: number | null;
	grams: number | null;
	notes: string | null;
	created_at: string | null;
}
export interface Review {
	id: number;
	taster_id: number;
	brew_setup_id: number;
	rating: number;
	comment: string | null;
}
export interface Coffee {
	id: number;
	name: string;
	roastery_id: number;
	roastery_ref: Roastery;
	origin_id: number | null;
	origin_ref: Origin | null;
	process: string | null;
	roast_level: string | null;
	roastery_url: string | null;
	image_url: string | null;
	score: number | null;
	sweetness: number | null;
	acidity: number | null;
	bitterness: number | null;
	notes: string | null;
	price: number | null;
	in_stock: boolean;
	opened_at: string | null;
	created_at: string;
	roastery_descriptors: Descriptor[];
	reviews: Review[];
	grinder_settings: GrindSetting[];
}
export interface Backups {
	last: string | null;
	last_offsite: string | null;
	offsite_expected: boolean;
	stale: boolean;
}

export type CoffeeInput = Partial<
	Pick<
		Coffee,
		| 'name'
		| 'roastery_id'
		| 'origin_id'
		| 'process'
		| 'roast_level'
		| 'roastery_url'
		| 'image_url'
		| 'notes'
		| 'in_stock'
	>
> & { flavors?: string[] };

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
	const response = await fetch(`/api${path}`, {
		method,
		headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
		body: body === undefined ? undefined : JSON.stringify(body)
	});
	if (!response.ok) {
		const detail = await response.json().then(
			(answer) => answer.detail,
			() => null
		);
		throw new Error(typeof detail === 'string' ? detail : `${response.status} ${response.statusText}`);
	}
	return response.status === 204 ? (undefined as T) : response.json();
}

const list =
	<T>(path: string) =>
	() =>
		request<T[]>('GET', path);
const records = <T>(path: string) => ({
	list: list<T>(path),
	create: (data: Partial<T>) => request<T>('POST', path, data),
	update: (id: number, data: Partial<T>) => request<T>('PUT', `${path}${id}`, data),
	remove: (id: number) => request<void>('DELETE', `${path}${id}`)
});

export const api = {
	coffees: {
		list: list<Coffee>('/coffees/'),
		create: (data: CoffeeInput) => request<Coffee>('POST', '/coffees/', data),
		fromUrl: (url: string) => request<Coffee>('POST', '/coffees/from-url', { url }),
		update: (id: number, data: CoffeeInput) => request<Coffee>('PUT', `/coffees/${id}`, data),
		remove: (id: number) => request<void>('DELETE', `/coffees/${id}`),
		refresh: (id: number) => request<Coffee>('POST', `/coffees/${id}/refresh`),
		open: (id: number) => request<Coffee>('POST', `/coffees/${id}/open`),
		finish: (id: number) => request<Coffee>('POST', `/coffees/${id}/finish`),
		addGrind: (id: number, data: Omit<GrindSetting, 'id' | 'created_at'> & Partial<GrindSetting>) =>
			request<GrindSetting>('POST', `/coffees/${id}/settings/`, data),
		removeGrind: (id: number, setting: number) =>
			request<void>('DELETE', `/coffees/${id}/settings/${setting}`),
		rate: (id: number, data: Partial<Omit<Review, 'id'>>) =>
			request<Review>('PUT', `/coffees/${id}/reviews/`, data),
		removeReview: (id: number, review: number) =>
			request<void>('DELETE', `/coffees/${id}/reviews/${review}`)
	},
	tasters: records<Taster>('/tasters/'),
	grinders: {
		...records<Grinder>('/grinders/'),
		clean: (id: number, data: Partial<Cleaning>) =>
			request<Cleaning>('POST', `/grinders/${id}/cleanings`, data),
		removeCleaning: (id: number, cleaning: number) =>
			request<void>('DELETE', `/grinders/${id}/cleanings/${cleaning}`)
	},
	setups: records<BrewSetup>('/brew-setups/'),
	roasteries: records<Roastery>('/roasteries/'),
	origins: { list: list<Origin>('/origins/') },
	backups: () => request<Backups>('GET', '/backups'),
	version: () => request<{ version: string }>('GET', '/health')
};
