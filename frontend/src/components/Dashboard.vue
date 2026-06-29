<script setup>
import { ref, onMounted, inject, watch, computed } from 'vue';
import { api, fmtINR } from '../api.js';
import {
  PhTrendUp,
  PhTrendDown,
  PhWallet,
  PhPiggyBank,
  PhSparkle,
  PhArrowUpRight,
  PhArrowDownRight,
} from '@phosphor-icons/vue';
import TrendChart from './charts/TrendChart.vue';
import CategoryChart from './charts/CategoryChart.vue';

const data = ref(null);
const prediction = ref(null);
const loading = ref(true);
const currentMonthTransactionCount = ref(0);
const refreshKey = inject('refreshKey');

const load = async () => {
  loading.value = true;
  const [d, p] = await Promise.all([api.dashboard(), api.predict()]);
  data.value = d;
  prediction.value = p;

  const currentMonth = d?.monthly_trend?.length
    ? d.monthly_trend[d.monthly_trend.length - 1].month
    : null;
  if (currentMonth) {
    const monthTransactions = await api.listTransactions({
      month: currentMonth,
    });
    currentMonthTransactionCount.value = monthTransactions.length;
  } else {
    currentMonthTransactionCount.value = 0;
  }

  loading.value = false;
};
onMounted(load);
watch(refreshKey, load);

const lastMonth = computed(() => {
  if (!data.value?.monthly_trend?.length) return null;
  const m = data.value.monthly_trend;
  return m[m.length - 1];
});
const prevMonth = computed(() => {
  if (!data.value?.monthly_trend?.length || data.value.monthly_trend.length < 2)
    return null;
  const m = data.value.monthly_trend;
  return m[m.length - 2];
});
const expenseDelta = computed(() => {
  if (!lastMonth.value || !prevMonth.value) return null;
  const diff = lastMonth.value.expense - prevMonth.value.expense;
  const pct = prevMonth.value.expense
    ? (diff / prevMonth.value.expense) * 100
    : 0;
  return { diff, pct };
});

const currentMonthLabel = computed(() => {
  if (!lastMonth.value?.month) return 'Current month';
  const [year, month] = lastMonth.value.month.split('-').map(Number);
  return new Date(year, month - 1, 1).toLocaleString('en-IN', {
    month: 'short',
    year: 'numeric',
  });
});

const currentMonthIncome = computed(() => lastMonth.value?.income ?? 0);
const currentMonthExpense = computed(() => lastMonth.value?.expense ?? 0);

const trendForecast = computed(() => {
  if (
    !prediction.value ||
    prediction.value.prediction == null ||
    !prediction.value.next_month
  )
    return null;
  return {
    month: prediction.value.next_month,
    amount: Number(prediction.value.prediction),
  };
});
</script>

<template>
  <div v-if="loading" class="flex items-center justify-center py-32 text-muted">
    <div class="spinner mr-3"></div>
    Loading your dashboard…
  </div>

  <div v-else-if="data" class="space-y-8" data-testid="dashboard">
    <!-- Header -->
    <div
      class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 fade-up"
    >
      <div>
        <p class="text-xs uppercase tracking-[0.2em] text-muted mb-2">
          Financial Overview
        </p>
        <h1
          class="text-4xl sm:text-5xl font-heading font-semibold tracking-tight"
        >
          Hello there
          <span class="text-secondary font-light"
            >— here's your financial reality.</span
          >
        </h1>
      </div>
      <div class="text-right">
        <p class="text-xs uppercase tracking-[0.2em] text-muted mb-1">
          Net Savings
        </p>
        <p
          class="text-3xl font-mono-data font-medium"
          :class="data.savings >= 0 ? 'text-positive' : 'text-negative'"
          data-testid="kpi-savings"
        >
          {{ fmtINR(data.savings) }}
        </p>
        <p class="text-xs text-muted mt-1">
          {{ data.savings_rate }}% of income saved
        </p>
      </div>
    </div>

    <!-- KPI grid -->
    <div
      class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 fade-up"
      style="animation-delay: 60ms"
    >
      <div class="card card-hover" data-testid="kpi-card-income">
        <div class="flex items-center justify-between mb-4">
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Income</span
          >
          <PhArrowUpRight size="20" weight="bold" class="text-positive" />
        </div>
        <p class="text-3xl font-mono-data font-medium" data-testid="kpi-income">
          {{ fmtINR(currentMonthIncome) }}
        </p>
        <p class="text-xs text-muted mt-2">{{ currentMonthLabel }}</p>
      </div>

      <div class="card card-hover" data-testid="kpi-card-expense">
        <div class="flex items-center justify-between mb-4">
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Expenses</span
          >
          <PhArrowDownRight size="20" weight="bold" class="text-negative" />
        </div>
        <p
          class="text-3xl font-mono-data font-medium"
          data-testid="kpi-expense"
        >
          {{ fmtINR(currentMonthExpense) }}
        </p>
        <div
          v-if="expenseDelta"
          class="text-xs mt-2 flex items-center gap-1"
          :class="expenseDelta.diff > 0 ? 'text-negative' : 'text-positive'"
        >
          <PhTrendUp v-if="expenseDelta.diff > 0" size="12" />
          <PhTrendDown v-else size="12" />
          <span>{{ expenseDelta.pct.toFixed(1) }}% vs prior month</span>
        </div>
        <p class="text-xs text-muted mt-2">{{ currentMonthLabel }}</p>
      </div>

      <div class="card card-hover" data-testid="kpi-card-transactions">
        <div class="flex items-center justify-between mb-4">
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Transactions</span
          >
          <PhWallet size="20" weight="regular" />
        </div>
        <p class="text-3xl font-mono-data font-medium">
          {{ currentMonthTransactionCount }}
        </p>
        <p class="text-xs text-muted mt-2">{{ currentMonthLabel }}</p>
      </div>

      <!-- ML Prediction card with glow -->
      <div class="card card-hover ml-glow" data-testid="ml-prediction-card">
        <div class="flex items-center justify-between mb-4">
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Next Month Forecast</span
          >
          <PhSparkle size="20" weight="fill" class="text-warning" />
        </div>
        <p
          class="text-3xl font-mono-data font-medium"
          data-testid="ml-prediction-amount"
        >
          {{ prediction ? fmtINR(prediction.prediction) : '—' }}
        </p>
        <p
          v-if="prediction"
          class="text-xs text-muted mt-2 flex items-center gap-1"
        >
          ML ·
          {{
            prediction.method === 'linear_regression'
              ? 'Linear regression'
              : 'Avg fallback'
          }}
          <span
            v-if="prediction.trend"
            class="badge ml-2"
            :class="
              prediction.trend === 'increasing'
                ? 'badge-negative'
                : prediction.trend === 'decreasing'
                ? 'badge-positive'
                : 'badge-neutral'
            "
          >
            {{ prediction.trend }}
          </span>
        </p>
      </div>
    </div>

    <!-- Charts -->
    <div
      class="grid grid-cols-1 lg:grid-cols-3 gap-5 fade-up"
      style="animation-delay: 120ms"
    >
      <div class="card lg:col-span-2">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-lg font-heading font-medium tracking-tight">
            Monthly Trend + Forecast
          </h2>
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Last 6 months</span
          >
        </div>
        <div class="h-72">
          <TrendChart
            v-if="data.monthly_trend.length"
            :trend="data.monthly_trend"
            :forecast="trendForecast"
          />
          <p v-else class="text-muted text-sm">Not enough data yet.</p>
        </div>
      </div>

      <div class="card">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-lg font-heading font-medium tracking-tight">
            By Category
          </h2>
        </div>
        <div class="h-72">
          <CategoryChart
            v-if="data.by_category.length"
            :data="data.by_category"
          />
          <p v-else class="text-muted text-sm">Not enough data yet.</p>
        </div>
      </div>
    </div>

    <!-- Total metrics -->
    <div
      class="grid grid-cols-1 sm:grid-cols-2 gap-5 fade-up"
      style="animation-delay: 150ms"
      data-testid="totals-metrics"
    >
      <div class="card card-hover" data-testid="total-income-card">
        <div class="flex items-center justify-between mb-4">
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Total Income</span
          >
          <PhArrowUpRight size="20" weight="bold" class="text-positive" />
        </div>
        <p class="text-3xl font-mono-data font-medium text-positive">
          {{ fmtINR(data.total_income) }}
        </p>
      </div>

      <div class="card card-hover" data-testid="total-expense-card">
        <div class="flex items-center justify-between mb-4">
          <span class="text-xs uppercase tracking-[0.2em] text-muted"
            >Total Expenses</span
          >
          <PhArrowDownRight size="20" weight="bold" class="text-negative" />
        </div>
        <p class="text-3xl font-mono-data font-medium text-negative">
          {{ fmtINR(data.total_expense) }}
        </p>
      </div>
    </div>

    <!-- Top categories list -->
    <div
      class="card fade-up"
      style="animation-delay: 180ms"
      data-testid="top-categories"
    >
      <div class="flex items-center justify-between mb-5">
        <h2 class="text-lg font-heading font-medium tracking-tight">
          Where Your Money Goes
        </h2>
        <PhPiggyBank size="22" />
      </div>
      <ul class="space-y-3">
        <li
          v-for="(c, i) in data.top_categories"
          :key="c.category"
          class="flex items-center gap-4"
        >
          <span class="w-6 text-xs text-muted font-mono-data">{{
            String(i + 1).padStart(2, '0')
          }}</span>
          <span class="flex-1 text-sm">{{ c.category }}</span>
          <div
            class="flex-1 max-w-xs h-2 rounded-full bg-surface-hover overflow-hidden"
          >
            <div
              class="h-full"
              :style="{
                width: (c.amount / data.top_categories[0].amount) * 100 + '%',
                background: 'var(--c-brand)',
              }"
            ></div>
          </div>
          <span class="text-sm font-mono-data tabular-nums w-28 text-right">{{
            fmtINR(c.amount)
          }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
