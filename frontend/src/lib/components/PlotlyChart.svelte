<script>
	import { onMount } from 'svelte';

	let { title, description, chart } = $props();
	let chartNode = $state();
	let chartError = $state('');
	let plotly;

	function renderChart(specification) {
		if (!plotly || !chartNode || !specification) return;
		plotly
			.react(chartNode, specification.data, specification.layout, {
				responsive: true,
				displaylogo: false,
				modeBarButtonsToRemove: ['select2d', 'lasso2d']
			})
			.catch((cause) => {
				chartError = cause instanceof Error ? cause.message : 'Chart could not be rendered.';
			});
	}

	onMount(() => {
		let active = true;
		import('plotly.js-basic-dist-min')
			.then((module) => {
				if (!active) return;
				plotly = module.default;
				renderChart(chart);
			})
			.catch((cause) => {
				chartError = cause instanceof Error ? cause.message : 'Plotly.js could not be loaded.';
			});

		return () => {
			active = false;
			if (plotly && chartNode) plotly.purge(chartNode);
		};
	});

	$effect(() => {
		const specification = chart;
		if (plotly) renderChart(specification);
	});
</script>

<section class="chart-panel" aria-label={title}>
	<div class="chart-heading">
		<div>
			<h2>{title}</h2>
			<p>{description}</p>
		</div>
	</div>
	<div class="chart-body">
		{#if chartError}
			<p class="chart-error" role="alert">Chart unavailable: {chartError}</p>
		{:else}
			<div class="plot" bind:this={chartNode} role="img" aria-label={title}></div>
		{/if}
	</div>
</section>

<style>
	.chart-panel {
		min-width: 0;
		padding: 1.2rem 1.35rem 0.8rem;
		border: 1px solid #263244;
		border-radius: 1rem;
		background: #101722;
	}

	.chart-heading h2 {
		margin: 0;
		color: #eef2f7;
		font-size: 1rem;
		font-weight: 680;
	}

	.chart-heading p {
		margin: 0.38rem 0 0;
		color: #94a3b6;
		font-size: 0.8rem;
		line-height: 1.5;
	}

	.chart-body {
		min-height: 18rem;
	}

	.plot {
		width: 100%;
		height: 18rem;
	}

	.chart-error {
		margin: 3rem 0;
		color: #ffb6a8;
	}
</style>
