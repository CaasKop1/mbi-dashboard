<script>
	let { label, value, detail, accent = false } = $props();
</script>

<article class:accent class="metric-card">
	<p class="metric-label">{label}</p>
	<p class="metric-value">{value}</p>
	<p class="metric-detail">{detail}</p>
</article>

<style>
	.metric-card {
		min-width: 0;
		padding: 1.15rem 1.25rem;
		border: 1px solid #263244;
		border-radius: 0.9rem;
		background: linear-gradient(145deg, #121c2a, #101722);
	}

	.metric-card.accent {
		border-color: #506b35;
		background: linear-gradient(145deg, #1d2b1d, #121c1d);
	}

	.metric-label,
	.metric-detail {
		margin: 0;
		color: #9eacbd;
		font-size: 0.77rem;
	}

	.metric-label {
		font-weight: 650;
		letter-spacing: 0.06em;
		text-transform: uppercase;
	}

	.metric-value {
		margin: 0.62rem 0 0.4rem;
		color: #f5f7fa;
		font-size: clamp(1.45rem, 2.2vw, 2rem);
		font-weight: 720;
		letter-spacing: -0.045em;
		font-variant-numeric: tabular-nums;
	}
</style>
