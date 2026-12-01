<script>
	import MetricCard from '#lib/components/MetricCard.svelte';
	import PlotlyChart from '#lib/components/PlotlyChart.svelte';

	let { data } = $props();
	const money = (value) =>
		new Intl.NumberFormat('en-GB', {
			style: 'currency',
			currency: 'EUR',
			maximumFractionDigits: 0
		}).format(value ?? 0);
	const preciseMoney = (value) =>
		new Intl.NumberFormat('en-GB', {
			style: 'currency',
			currency: 'EUR',
			maximumFractionDigits: 2
		}).format(value ?? 0);
	const count = (value) =>
		new Intl.NumberFormat('en-GB', { maximumFractionDigits: 0 }).format(value ?? 0);
	const countWithDecimals = (value) =>
		new Intl.NumberFormat('en-GB', { maximumFractionDigits: 1 }).format(value ?? 0);
	const updatedAt = (value) =>
		value
			? new Intl.DateTimeFormat('en-GB', {
					dateStyle: 'medium',
					timeStyle: 'short',
					timeZone: 'UTC'
				}).format(new Date(value)) + ' UTC'
			: 'Not available';
</script>

<svelte:head>
	<title>PlayRena | Business intelligence</title>
	<meta
		name="description"
		content="A clear monthly view of PlayRena activity bookings, marketing spend and the 2027 revenue goal."
	/>
</svelte:head>

<main class="dashboard-shell">
	<header class="topbar">
		<a class="brand" href="/" aria-label="PlayRena dashboard home">
			<span class="brand-mark">P</span>
			<span>PLAYRENA <small>BUSINESS INTELLIGENCE</small></span>
		</a>
		<form class="year-filter" method="GET">
			<label for="year">Activity year</label>
			<select id="year" name="year">
				{#each data.dashboard.availableYears as year}
					<option value={year} selected={year === data.dashboard.year}>{year}</option>
				{/each}
				{#if !data.dashboard.availableYears.includes(2027)}
					<option value="2027" selected={data.dashboard.year === 2027}>2027 (target year)</option>
				{/if}
			</select>
			<button type="submit">Update view</button>
		</form>
	</header>

	<section class="intro">
		<div>
			<p class="eyebrow">OWNER OVERVIEW · ROOSENDAAL</p>
			<h1>Make every session count.</h1>
			<p class="intro-copy">
				Booked activity value, customer volume and marketing investment in one monthly view.
			</p>
		</div>
		<div class="period-chip">
			<span class="status-dot"></span>
			<span>{data.dashboard.year} activity</span>
		</div>
	</section>

	<section class="metric-grid" aria-label="Key performance indicators">
		<MetricCard
			label="Booked activity value"
			value={data.dashboard.hasBookingData ? money(data.dashboard.kpis.bookedValue) : '—'}
			detail={data.dashboard.hasBookingData
				? 'Reservation value, not confirmed cash revenue'
				: 'No booking records in the supplied source'}
			accent={true}
		/>
		<MetricCard
			label="Bookings"
			value={data.dashboard.hasBookingData ? count(data.dashboard.kpis.bookings) : '—'}
			detail={data.dashboard.hasBookingData
				? 'Unique reservation IDs'
				: 'No booking records in the supplied source'}
		/>
		<MetricCard
			label="Guest places"
			value={data.dashboard.hasBookingData
				? countWithDecimals(data.dashboard.kpis.guestPlaces)
				: '—'}
			detail={data.dashboard.hasBookingData
				? 'Scheduled places; not deduplicated people'
				: 'No booking records in the supplied source'}
		/>
		<MetricCard
			label="Reported ad spend"
			value={data.dashboard.hasAdvertisingData
				? money(data.dashboard.kpis.marketingSpend)
				: '—'}
			detail={data.dashboard.hasAdvertisingData
				? 'Google + Meta · selected year'
				: 'No advertising reports for this year'}
		/>
		<MetricCard
			label="2027 revenue goal"
			value={money(data.dashboard.target.annualValue)}
			detail={data.dashboard.year === 2027
				? data.dashboard.hasBookingData
					? `${data.dashboard.target.progressPercent}% of goal recorded in the source`
					: 'No 2027 booking records in the supplied source'
				: `${preciseMoney(data.dashboard.target.monthlyPace)} required per month`}
		/>
	</section>

	<section class="target-strip" aria-label="Target interpretation">
		<div class="target-icon" aria-hidden="true">↗</div>
		<div>
			<strong>2027 management target</strong>
			<p>
				{#if data.dashboard.year === 2027}
					{#if data.dashboard.hasBookingData}
						The source includes {money(data.dashboard.kpis.bookedValue)} of booked activity
						value for 2027. This is not a cash-revenue or profit measure.
					{:else}
						No booking records for 2027 are present in the supplied files, so actual progress is
						unavailable. The target pace is {preciseMoney(data.dashboard.target.monthlyPace)} per
						month.
					{/if}
				{:else}
					The source has no 2027 activity yet. The €400,000 goal equals
					{preciseMoney(data.dashboard.target.monthlyPace)} in booked activity value per month;
					track 2027 progress when new bookings are loaded.
				{/if}
			</p>
		</div>
		<div class="target-status">
			<span>Annual target</span>
			<strong>{money(data.dashboard.target.annualValue)}</strong>
		</div>
	</section>

	<section class="chart-grid" aria-label="Dashboard charts">
		<PlotlyChart
			title="Booked activity value by month"
			description="Reservation value by activity date. Hover to inspect unique bookings and guest places."
			chart={data.dashboard.charts.monthlyActivity}
		/>
		<PlotlyChart
			title="Activity mix"
			description="Value and volume by broad activity area; bundles are grouped separately to avoid arbitrary allocation."
			chart={data.dashboard.charts.businessAreas}
		/>
		<div class="chart-wide">
			<PlotlyChart
				title="Marketing investment"
				description="Reported Google and Meta spend by report month. Missing Meta months are left blank, not treated as zero."
				chart={data.dashboard.charts.marketingSpend}
			/>
		</div>
	</section>

	<section class="campaign-panel">
		<div class="section-heading">
			<div>
				<p class="eyebrow">CHANNEL PERFORMANCE</p>
				<h2>Marketing needs attribution to prove return</h2>
			</div>
			<span class="quiet-label">{data.dashboard.year}</span>
		</div>
		<div class="table-wrap">
			<table>
				<thead>
					<tr>
						<th scope="col">Channel</th>
						<th scope="col">Spend</th>
						<th scope="col">Impressions</th>
						<th scope="col">Clicks</th>
						<th scope="col">Conversions reported</th>
						<th scope="col">ROAS</th>
					</tr>
				</thead>
				<tbody>
					{#if !data.dashboard.hasAdvertisingData}
						<tr>
							<td class="empty-row" colspan="6">No advertising reports were supplied for this year.</td>
						</tr>
					{:else}
						{#each data.dashboard.campaigns as campaign}
							<tr>
								<th scope="row">{campaign.channel}</th>
								<td>{preciseMoney(campaign.spend)}</td>
								<td>{count(campaign.impressions)}</td>
								<td>{count(campaign.clicks)}</td>
								<td>{countWithDecimals(campaign.conversionsReported)}</td>
								<td>
									<span class="unavailable" title={campaign.roasNote}>Unavailable</span>
								</td>
							</tr>
						{/each}
					{/if}
				</tbody>
			</table>
		</div>
		<p class="table-note">
			{#if data.dashboard.hasAdvertisingData}
				Meta purchase count is present on {data.dashboard.dataQuality.metaPurchaseCountRows} of
				{data.dashboard.dataQuality.metaAdsRowsForYear} rows; purchase value is reported on
				{data.dashboard.dataQuality.metaPurchaseValueRows} rows. Google clicks and Meta link clicks
				are different measures. Google has no conversion-value field, and neither source is
				reconciled to booking IDs, so ROAS is not calculated.
			{:else}
				Channel spend, conversions and ROAS are unavailable until advertising data is loaded for
				this year.
			{/if}
		</p>
	</section>

	<section class="limitations" aria-labelledby="limitations-title">
		<div class="section-heading">
			<div>
				<p class="eyebrow">DATA GAPS TO CLOSE</p>
				<h2 id="limitations-title">Do not mistake missing data for zero</h2>
			</div>
			<span class="quiet-label">Next source improvements</span>
		</div>
		<div class="gap-grid">
			<article>
				<span class="gap-icon">01</span>
				<h3>Profit &amp; cost view</h3>
				<p>
					Operating costs are not supplied. Only advertising spend is visible, so margin and
					break-even guest volume cannot be calculated.
				</p>
			</article>
			<article>
				<span class="gap-icon">02</span>
				<h3>Occupancy &amp; visit outcomes</h3>
				<p>
					Capacity by area, opening hours, completed visits, cancellations and no-shows are
					missing. Occupancy cannot be measured from reservations alone.
				</p>
			</article>
			<article>
				<span class="gap-icon">03</span>
				<h3>Acquisition &amp; ad return</h3>
				<p>
					Bookings have no acquisition source, and ad conversion value is incomplete. Link
					campaign, booking and payment IDs before using ROAS.
				</p>
			</article>
		</div>
	</section>

	<footer class="dashboard-footer">
		<div>
			<strong>Monthly decision rhythm</strong>
			<span>Review booked value and channel spend; agree actions for the next month.</span>
		</div>
		<div class="refresh-meta">
			<span>Last ETL refresh</span>
			<strong>{updatedAt(data.dashboard.dataQuality.refreshedAtUtc)}</strong>
		</div>
	</footer>
</main>

<style>
	:global(*) {
		box-sizing: border-box;
	}

	:global(body) {
		margin: 0;
		background:
			radial-gradient(ellipse at 80% -20%, rgba(120, 151, 92, 0.12), transparent 42%),
			#0b1119;
		color: #eef2f7;
		font-family:
			Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
		font-size: 15px;
	}

	:global(button),
	:global(select) {
		font: inherit;
	}

	.dashboard-shell {
		width: min(1440px, 100%);
		margin: 0 auto;
		padding: 0 2.4rem 2.4rem;
	}

	.topbar {
		display: flex;
		min-height: 5.2rem;
		align-items: center;
		justify-content: space-between;
		border-bottom: 1px solid #202b39;
	}

	.brand {
		display: inline-flex;
		align-items: center;
		gap: 0.7rem;
		color: #f3f5f8;
		font-size: 0.83rem;
		font-weight: 780;
		letter-spacing: 0.1em;
		text-decoration: none;
	}

	.brand small {
		display: block;
		margin-top: 0.22rem;
		color: #8290a1;
		font-size: 0.57rem;
		font-weight: 650;
		letter-spacing: 0.14em;
	}

	.brand-mark {
		display: grid;
		width: 2.25rem;
		height: 2.25rem;
		place-items: center;
		border-radius: 0.7rem;
		background: #b7e27a;
		color: #142012;
		font-size: 1.15rem;
		font-weight: 850;
		letter-spacing: 0;
	}

	.year-filter {
		display: flex;
		align-items: center;
		gap: 0.65rem;
	}

	.year-filter label {
		color: #a7b3c2;
		font-size: 0.78rem;
	}

	.year-filter select,
	.year-filter button {
		min-height: 2.35rem;
		border: 1px solid #2b394a;
		border-radius: 0.55rem;
		background: #121b27;
		color: #eaf0f6;
		padding: 0 0.72rem;
	}

	.year-filter button {
		border-color: #b7e27a;
		background: #b7e27a;
		color: #182312;
		font-size: 0.77rem;
		font-weight: 720;
		cursor: pointer;
	}

	.intro {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: 1rem;
		padding: 2.5rem 0 1.55rem;
	}

	.eyebrow {
		margin: 0 0 0.48rem;
		color: #a9d574;
		font-size: 0.68rem;
		font-weight: 750;
		letter-spacing: 0.14em;
	}

	h1,
	h2,
	h3,
	p {
		overflow-wrap: anywhere;
	}

	h1 {
		margin: 0;
		font-size: clamp(1.8rem, 3.2vw, 2.7rem);
		font-weight: 730;
		letter-spacing: -0.055em;
	}

	.intro-copy {
		margin: 0.6rem 0 0;
		color: #9eacbd;
		font-size: 0.93rem;
	}

	.period-chip {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.55rem 0.8rem;
		border: 1px solid #2c3948;
		border-radius: 999px;
		color: #c8d1dc;
		font-size: 0.76rem;
		white-space: nowrap;
	}

	.status-dot {
		width: 0.48rem;
		height: 0.48rem;
		border-radius: 50%;
		background: #b7e27a;
		box-shadow: 0 0 12px rgba(183, 226, 122, 0.65);
	}

	.metric-grid {
		display: grid;
		grid-template-columns: repeat(5, minmax(0, 1fr));
		gap: 0.85rem;
	}

	.target-strip {
		display: flex;
		align-items: center;
		gap: 1rem;
		margin: 1rem 0 1.2rem;
		padding: 1rem 1.15rem;
		border: 1px solid #35442d;
		border-radius: 0.85rem;
		background: linear-gradient(100deg, rgba(91, 123, 58, 0.17), rgba(16, 23, 34, 0.95));
	}

	.target-icon {
		display: grid;
		width: 2.3rem;
		height: 2.3rem;
		flex: 0 0 auto;
		place-items: center;
		border-radius: 0.7rem;
		background: rgba(183, 226, 122, 0.14);
		color: #c3ec8c;
		font-size: 1.25rem;
	}

	.target-strip > div:nth-child(2) {
		flex: 1;
	}

	.target-strip strong {
		font-size: 0.84rem;
	}

	.target-strip p {
		margin: 0.24rem 0 0;
		color: #acb7c5;
		font-size: 0.77rem;
		line-height: 1.5;
	}

	.target-status {
		display: grid;
		gap: 0.2rem;
		padding-left: 1rem;
		border-left: 1px solid #35442d;
		text-align: right;
	}

	.target-status span {
		color: #9eacbd;
		font-size: 0.69rem;
	}

	.target-status strong {
		color: #d7f0ae;
		font-size: 1rem;
		white-space: nowrap;
	}

	.chart-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 0.9rem;
	}

	.chart-wide {
		grid-column: 1 / -1;
	}

	.campaign-panel,
	.limitations {
		margin-top: 1rem;
		padding: 1.35rem;
		border: 1px solid #263244;
		border-radius: 1rem;
		background: #101722;
	}

	.section-heading {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		margin-bottom: 1.15rem;
	}

	.section-heading .eyebrow {
		margin-bottom: 0.35rem;
	}

	.section-heading h2 {
		margin: 0;
		font-size: 1.02rem;
		font-weight: 680;
		letter-spacing: -0.02em;
	}

	.quiet-label {
		color: #8d9aad;
		font-size: 0.76rem;
	}

	.table-wrap {
		overflow-x: auto;
	}

	table {
		width: 100%;
		border-collapse: collapse;
		text-align: left;
		white-space: nowrap;
	}

	th,
	td {
		padding: 0.8rem 0.72rem;
		border-bottom: 1px solid #202b39;
		font-size: 0.79rem;
	}

	thead th {
		color: #8796a9;
		font-size: 0.68rem;
		font-weight: 650;
		letter-spacing: 0.04em;
		text-transform: uppercase;
	}

	tbody th {
		color: #e8edf3;
		font-weight: 680;
	}

	tbody td {
		color: #bdc7d3;
		font-variant-numeric: tabular-nums;
	}

	.empty-row {
		color: #8d9bad;
		text-align: center;
	}

	.unavailable {
		padding: 0.28rem 0.5rem;
		border: 1px solid #51432f;
		border-radius: 999px;
		color: #ffc98a;
		font-size: 0.69rem;
	}

	.table-note {
		margin: 0.85rem 0 0;
		color: #8d9bad;
		font-size: 0.73rem;
		line-height: 1.55;
	}

	.gap-grid {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 0.85rem;
	}

	.gap-grid article {
		padding: 1rem;
		border: 1px solid #243141;
		border-radius: 0.75rem;
		background: #0e151f;
	}

	.gap-icon {
		color: #ffbd7d;
		font-size: 0.68rem;
		font-weight: 760;
		letter-spacing: 0.1em;
	}

	.gap-grid h3 {
		margin: 0.55rem 0 0.35rem;
		font-size: 0.85rem;
	}

	.gap-grid p {
		margin: 0;
		color: #98a6b8;
		font-size: 0.74rem;
		line-height: 1.55;
	}

	.dashboard-footer {
		display: flex;
		justify-content: space-between;
		gap: 1rem;
		margin-top: 1rem;
		padding: 1rem 0.2rem 0;
		color: #8290a1;
		font-size: 0.73rem;
	}

	.dashboard-footer > div,
	.refresh-meta {
		display: grid;
		gap: 0.25rem;
	}

	.dashboard-footer strong {
		color: #c7d0db;
		font-weight: 650;
	}

	.refresh-meta {
		text-align: right;
	}

	@media (max-width: 1050px) {
		.dashboard-shell {
			padding-right: 1.35rem;
			padding-left: 1.35rem;
		}

		.metric-grid {
			grid-template-columns: repeat(3, minmax(0, 1fr));
		}

		.gap-grid {
			grid-template-columns: 1fr;
		}
	}

	@media (max-width: 700px) {
		.dashboard-shell {
			padding: 0 1rem 1.5rem;
		}

		.topbar {
			align-items: flex-start;
			flex-direction: column;
			gap: 0.8rem;
			padding: 1rem 0;
		}

		.year-filter {
			width: 100%;
		}

		.year-filter label {
			margin-right: auto;
		}

		.intro {
			align-items: flex-start;
			flex-direction: column;
			padding-top: 1.8rem;
		}

		.metric-grid {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}

		.chart-grid {
			grid-template-columns: 1fr;
		}

		.chart-wide {
			grid-column: auto;
		}

		.target-strip {
			align-items: flex-start;
		}

		.target-status {
			display: none;
		}

		.dashboard-footer {
			flex-direction: column;
		}

		.refresh-meta {
			text-align: left;
		}
	}

	@media (max-width: 390px) {
		.metric-grid {
			grid-template-columns: 1fr;
		}

		.year-filter label {
			font-size: 0.7rem;
		}

		.year-filter select,
		.year-filter button {
			padding: 0 0.5rem;
		}
	}
</style>
