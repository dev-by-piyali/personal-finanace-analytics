<script setup>
import { Doughnut } from 'vue-chartjs';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';
import { computed } from 'vue';

ChartJS.register(ArcElement, Tooltip, Legend);

const props = defineProps({ data: Array });
const palette = [
  '#4A7C59',
  '#D95D39',
  '#E2A03F',
  '#2A3B32',
  '#8A9A90',
  '#5C996D',
  '#F0B863',
  '#E57555',
];

const chartData = computed(() => ({
  labels: props.data.map((c) => c.category),
  datasets: [
    {
      data: props.data.map((c) => c.amount),
      backgroundColor: props.data.map((_, i) => palette[i % palette.length]),
      hoverOffset: 10,
    },
  ],
}));

const options = {
  responsive: true,
  maintainAspectRatio: false,
  cutout: '62%',
  plugins: {
    legend: {
      position: 'bottom',
      labels: {
        color: 'var(--c-text-secondary)',
        font: { family: 'Plus Jakarta Sans', size: 11 },
        padding: 12,
        boxWidth: 10,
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
        label: (ctx) => `${ctx.label}: ₹${ctx.parsed.toLocaleString('en-IN')}`,
      },
    },
  },
};
</script>

<template>
  <Doughnut :data="chartData" :options="options" />
</template>
