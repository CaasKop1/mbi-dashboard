import { error } from '@sveltejs/kit';

export async function load({ fetch, url }) {
	const selectedYear = url.searchParams.get('year') ?? '2026';
	const year = Number(selectedYear);
	if (!Number.isInteger(year) || year < 2000 || year > 2100) {
		error(400, 'Choose a valid reporting year.');
	}

	const apiUrl = process.env.API_INTERNAL_URL ?? 'http://api:8000';
	const response = await fetch(`${apiUrl}/api/dashboard?year=${year}`);
	const result = await response.json();

	if (!response.ok) {
		error(response.status, result.detail ?? 'The dashboard API could not provide data.');
	}

	return { dashboard: result };
}
