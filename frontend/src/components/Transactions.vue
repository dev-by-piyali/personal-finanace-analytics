<script setup>
import { ref, onMounted, inject, watch, computed } from 'vue';
import { api, fmtINR } from '../api.js';
import {
  PhPlus,
  PhTrash,
  PhPencilSimple,
  PhMagnifyingGlass,
  PhArrowUp,
  PhArrowDown,
} from '@phosphor-icons/vue';
import TransactionForm from './TransactionForm.vue';
import CategoryChart from './charts/CategoryChart.vue';

const items = ref([]);
const filterType = ref('');
const filterCategory = ref('');
const currentMonth = new Date().toISOString().slice(0, 7);
const filterMonth = ref(currentMonth);
const search = ref('');
const showForm = ref(false);
const editing = ref(null);
const loading = ref(true);
const monthOptions = ref([]);
const refresh = inject('refresh');

const monthLabel = (month) => {
  const [year, m] = month.split('-').map(Number);
  return new Date(year, m - 1, 1).toLocaleString('en-IN', {
    month: 'long',
    year: 'numeric',
  });
};

const formatDate = (isoDate) => {
  if (!isoDate) return '';
  const [year, month, day] = isoDate.split('-');
  if (!year || !month || !day) return isoDate;
  return `${day}/${month}/${year}`;
};

const categoryBreakdown = computed(() => {
  const totals = {};
  for (const tx of items.value) {
    totals[tx.category] = (totals[tx.category] || 0) + Number(tx.amount || 0);
  }
  return Object.entries(totals)
    .map(([category, amount]) => ({ category, amount }))
    .sort((a, b) => b.amount - a.amount);
});

const donutCategoryBreakdown = computed(() => categoryBreakdown.value);

const loadMonthOptions = async () => {
  const all = await api.listTransactions();
  const unique = [
    ...new Set([
      currentMonth,
      ...all.map((tx) => tx.transaction_date?.slice(0, 7)).filter(Boolean),
    ]),
  ];
  monthOptions.value = unique.sort((a, b) => b.localeCompare(a));
};

const load = async () => {
  loading.value = true;
  try {
    items.value = await api.listTransactions({
      type: filterType.value,
      category: filterCategory.value,
      search: search.value,
      month: filterMonth.value,
    });
  } finally {
    loading.value = false;
  }
};
onMounted(async () => {
  await Promise.all([load(), loadMonthOptions()]);
});
watch([filterType, filterCategory, filterMonth, search], load);

const onSaved = async () => {
  showForm.value = false;
  editing.value = null;
  await Promise.all([load(), loadMonthOptions()]);
  refresh?.();
};
const onEdit = (tx) => {
  editing.value = tx;
  showForm.value = true;
};
const onDelete = async (tx) => {
  if (!confirm('Delete this transaction?')) return;
  await api.deleteTransaction(tx.id);
  await Promise.all([load(), loadMonthOptions()]);
  refresh?.();
};
const onAdd = () => {
  editing.value = null;
  showForm.value = true;
};
</script>

<template>
  <div class="space-y-6" data-testid="transactions-page">
    <div
      class="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 fade-up"
    >
      <div>
        <p class="text-xs uppercase tracking-[0.2em] text-muted mb-2">
          All Activity
        </p>
        <h1
          class="text-4xl sm:text-5xl font-heading font-semibold tracking-tight"
        >
          Transactions
        </h1>
      </div>
      <button
        class="btn-primary"
        @click="onAdd"
        data-testid="transaction-add-button"
      >
        <PhPlus size="18" weight="bold" class="mr-2" /> Add Transaction
      </button>
    </div>

    <!-- Filters -->
    <div
      class="card flex flex-col md:flex-row gap-3 items-stretch md:items-center fade-up"
      style="animation-delay: 50ms"
    >
      <div class="flex-1 relative">
        <PhMagnifyingGlass
          size="16"
          class="absolute left-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none"
        />
        <input
          v-model="search"
          class="input pl-9"
          placeholder="Search by description or category…"
          data-testid="transaction-search"
        />
      </div>
      <select
        v-model="filterType"
        class="input md:w-40"
        data-testid="transaction-filter-type"
      >
        <option value="">All types</option>
        <option value="income">Income</option>
        <option value="expense">Expense</option>
      </select>
      <select
        v-model="filterCategory"
        class="input md:w-48"
        data-testid="transaction-filter-category"
      >
        <option value="">All categories</option>
        <option
          v-for="c in [
            'Food',
            'Transport',
            'Shopping',
            'Bills',
            'Entertainment',
            'Healthcare',
            'Education',
            'Other',
            'Salary',
            'Investment',
            'Gift',
          ]"
          :key="c"
          :value="c"
        >
          {{ c }}
        </option>
      </select>
      <select
        v-model="filterMonth"
        class="input md:w-52"
        data-testid="transaction-filter-month"
      >
        <option value="">All months</option>
        <option v-for="m in monthOptions" :key="m" :value="m">
          {{ monthLabel(m) }}
        </option>
      </select>
    </div>

    <!-- Month-wise Category Summary -->
    <div class="card fade-up" style="animation-delay: 80ms">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-lg font-heading font-medium tracking-tight">
          Category Split
        </h2>
        <span class="text-xs uppercase tracking-[0.2em] text-muted">
          {{ filterMonth ? monthLabel(filterMonth) : 'All Months' }}
        </span>
      </div>
      <div v-if="!categoryBreakdown.length" class="text-sm text-muted">
        No category data for this selection.
      </div>
      <div
        v-else
        class="grid grid-cols-1 lg:grid-cols-3 gap-5"
        data-testid="transaction-category-breakdown"
      >
        <div class="lg:col-span-1 h-72">
          <CategoryChart :data="donutCategoryBreakdown" />
        </div>
        <div
          class="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-3 content-start"
        >
          <div
            v-for="c in categoryBreakdown"
            :key="c.category"
            class="rounded-xl border border-border bg-surface-hover/40 px-4 py-3"
          >
            <p class="text-xs uppercase tracking-wider text-muted mb-1">
              {{ c.category }}
            </p>
            <p class="font-mono-data text-base">{{ fmtINR(c.amount) }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- List -->
    <div
      class="card p-0 overflow-hidden fade-up"
      style="animation-delay: 100ms"
    >
      <div
        v-if="loading"
        class="p-12 flex items-center justify-center text-muted"
      >
        <div class="spinner mr-3"></div>
        Loading…
      </div>
      <div v-else-if="!items.length" class="p-16 text-center">
        <p class="text-muted">No transactions yet.</p>
        <button class="btn-primary mt-4" @click="onAdd">
          Add your first transaction
        </button>
      </div>
      <table v-else class="w-full text-left" data-testid="transactions-table">
        <thead class="hidden md:table-header-group">
          <tr class="text-xs uppercase tracking-wider text-muted">
            <th class="px-6 py-4">Date</th>
            <th class="px-6 py-4">Description</th>
            <th class="px-6 py-4">Category</th>
            <th class="px-6 py-4 text-right">Amount</th>
            <th class="px-6 py-4"></th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="tx in items"
            :key="tx.id"
            class="border-t border-border hover:bg-surface-hover/40 transition-colors"
            :data-testid="`tx-row-${tx.id}`"
          >
            <td
              class="px-6 py-4 text-sm whitespace-nowrap font-mono-data text-secondary"
            >
              {{ formatDate(tx.transaction_date) }}
            </td>
            <td class="px-6 py-4 text-sm">
              <div class="flex items-center gap-2">
                <PhArrowUp
                  v-if="tx.type === 'income'"
                  size="14"
                  weight="bold"
                  class="text-positive"
                />
                <PhArrowDown
                  v-else
                  size="14"
                  weight="bold"
                  class="text-negative"
                />
                <span>{{ tx.description || tx.category }}</span>
              </div>
            </td>
            <td class="px-6 py-4 text-sm">
              <span class="badge badge-neutral">{{ tx.category }}</span>
            </td>
            <td
              class="px-6 py-4 text-sm font-mono-data text-right"
              :class="tx.type === 'expense' ? 'text-negative' : 'text-positive'"
            >
              {{ tx.type === 'expense' ? '-' : '+' }} {{ fmtINR(tx.amount) }}
            </td>
            <td class="px-6 py-4 text-right whitespace-nowrap">
              <button
                class="text-muted hover:text-primary transition-colors p-1"
                @click="onEdit(tx)"
                :data-testid="`tx-edit-${tx.id}`"
              >
                <PhPencilSimple size="16" />
              </button>
              <button
                class="text-muted hover:text-negative transition-colors p-1 ml-1"
                @click="onDelete(tx)"
                :data-testid="`tx-delete-${tx.id}`"
              >
                <PhTrash size="16" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <TransactionForm
      v-if="showForm"
      :editing="editing"
      @close="showForm = false"
      @saved="onSaved"
    />
  </div>
</template>
