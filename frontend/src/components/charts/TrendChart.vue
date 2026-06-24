<script setup>
import { Line } from 'vue-chartjs';
import {
  Chart as ChartJS,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Tooltip,
  Filler,
} from 'chart.js';
import { computed } from 'vue';

ChartJS.register(
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Tooltip,
  Filler,
);

const props = defineProps({
  trend: { type: Array, default: () => [] },
  forecast: { type: Object, default: null },
});

const monthLabel = (ym) => {
  if (!ym) return '';
  const [y, m] = ym.split('-').map(Number);
  return new Date(y, m - 1, 1).toLocaleString('en', { month: 'short' });
};

const chartData = computed(() => {
  const baseLabels = props.trend.map((t) => monthLabel(t.month));
  const hasForecastMonth = Boolean(props.forecast?.month);
  const forecastIsNewMonth =
    hasForecastMonth &&
    !props.trend.some((t) => t.month === props.forecast.month);
  const labels = forecastIsNewMonth
    ? [...baseLabels, monthLabel(props.forecast.month)]
    : baseLabels;

  const incomeData = props.trend.map((t) => t.income);
  const expenseData = props.trend.map((t) => t.expense);

  if (forecastIsNewMonth) {
    incomeData.push(null);
    expenseData.push(null);
  }

  const forecastData = new Array(labels.length).fill(null);
  if (props.forecast?.amount != null && props.trend.length) {
    const lastActualIdx = props.trend.length - 1;
    const forecastIdx = forecastIsNewMonth ? labels.length - 1 : lastActualIdx;
    forecastData[lastActualIdx] = props.trend[lastActualIdx].expense;
    forecastData[forecastIdx] = props.forecast.amount;
  }

  return {
    labels,
    datasets: [
      {
        label: 'Income',
        data: incomeData,
        borderColor: '#4A7C59',
        backgroundColor: 'rgba(74,124,89,0.10)',
        tension: 0.4,
        fill: true,
        pointBackgroundColor: '#4A7C59',
        pointRadius: 3,
      },
      {
        label: 'Expense',
        data: expenseData,
        borderColor: '#D95D39',
        backgroundColor: 'rgba(217,93,57,0.08)',
        tension: 0.4,
        fill: true,
        pointBackgroundColor: '#D95D39',
        pointRadius: 3,
      },
      {
        label: 'Expense Forecast',
        data: forecastData,
        borderColor: '#E2A03F',
        backgroundColor: 'rgba(226,160,63,0.16)',
        borderDash: [2, 6],
        borderCapStyle: 'round',
        tension: 0.4,
        fill: true,
        pointBackgroundColor: '#E2A03F',
        pointRadius: 3,
      },
    ],
  };
});

const options = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: true,
      position: 'top',
      labels: {
        color: 'var(--c-text-muted)',
        font: { family: 'Plus Jakarta Sans', size: 11 },
        usePointStyle: true,
      },
    },
    tooltip: {
      backgroundColor: 'rgba(20,22,21,0.9)',
      titleColor: '#EAE8E1',
      bodyColor: '#A3ABA6',
      borderColor: '#2C312E',
      borderWidth: 1,
      padding: 12,
      cornerRadius: 8,
      callbacks: {
        label: (ctx) =>
          `${ctx.dataset.label}: ₹${ctx.parsed.y.toLocaleString('en-IN')}`,
      },
    },
  },
  scales: {
    x: {
      grid: { display: false },
      ticks: {
        color: 'var(--c-text-muted)',
        font: { family: 'Plus Jakarta Sans' },
      },
      border: { display: false },
    },
    y: {
      grid: { color: 'rgba(138,154,144,0.15)', drawBorder: false },
      ticks: {
        color: 'var(--c-text-muted)',
        font: { family: 'Plus Jakarta Sans' },
        callback: (v) => '₹' + (v >= 1000 ? (v / 1000).toFixed(0) + 'k' : v),
      },
      border: { display: false },
    },
  },
};
</script>

<template>
  <Line :data="chartData" :options="options" />
</template>
