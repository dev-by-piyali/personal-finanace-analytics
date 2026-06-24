<script setup>
import { ref, computed, onMounted } from 'vue';
import { api } from '../api.js';
import { PhX } from '@phosphor-icons/vue';

const props = defineProps({ editing: Object });
const emit = defineEmits(['close', 'saved']);

const form = ref({
  type: props.editing?.type || 'expense',
  amount: props.editing?.amount || '',
  category: props.editing?.category || 'Food',
  description: props.editing?.description || '',
  transaction_date:
    props.editing?.transaction_date || new Date().toISOString().slice(0, 10),
});
const submitting = ref(false);
const error = ref('');

const cats = computed(() =>
  form.value.type === 'expense'
    ? [
        'Food',
        'Transport',
        'Shopping',
        'Bills',
        'Entertainment',
        'Healthcare',
        'Education',
        'Other',
      ]
    : ['Salary', 'Investment', 'Gift', 'Other'],
);

const onTypeChange = () => {
  if (!cats.value.includes(form.value.category))
    form.value.category = cats.value[0];
};

const submit = async () => {
  error.value = '';
  if (!form.value.amount || form.value.amount <= 0) {
    error.value = 'Enter a positive amount';
    return;
  }
  submitting.value = true;
  try {
    const payload = { ...form.value, amount: parseFloat(form.value.amount) };
    if (props.editing) await api.updateTransaction(props.editing.id, payload);
    else await api.createTransaction(payload);
    emit('saved');
  } catch (e) {
    error.value = e.message || 'Failed to save';
  } finally {
    submitting.value = false;
  }
};
</script>

<template>
  <div
    class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm fade-up"
    @click.self="emit('close')"
    data-testid="transaction-form-modal"
  >
    <div class="card w-full max-w-lg space-y-5" @click.stop>
      <div class="flex items-center justify-between">
        <h2 class="text-xl font-heading font-medium">
          {{ editing ? 'Edit' : 'New' }} Transaction
        </h2>
        <button
          class="text-muted hover:text-primary p-1"
          @click="emit('close')"
          data-testid="form-close"
        >
          <PhX size="18" />
        </button>
      </div>

      <div class="grid grid-cols-2 gap-2">
        <button
          type="button"
          @click="
            form.type = 'expense';
            onTypeChange();
          "
          :class="form.type === 'expense' ? 'btn-primary' : 'btn-secondary'"
          data-testid="form-type-expense"
        >
          Expense
        </button>
        <button
          type="button"
          @click="
            form.type = 'income';
            onTypeChange();
          "
          :class="form.type === 'income' ? 'btn-primary' : 'btn-secondary'"
          data-testid="form-type-income"
        >
          Income
        </button>
      </div>

      <div>
        <label
          class="text-xs uppercase tracking-[0.2em] text-muted mb-1.5 block"
          >Amount (₹)</label
        >
        <input
          v-model.number="form.amount"
          type="number"
          step="0.01"
          min="0"
          class="input font-mono-data text-2xl"
          placeholder="0.00"
          data-testid="form-amount"
        />
      </div>

      <div class="grid grid-cols-2 gap-3">
        <div>
          <label
            class="text-xs uppercase tracking-[0.2em] text-muted mb-1.5 block"
            >Category</label
          >
          <select
            v-model="form.category"
            class="input"
            data-testid="form-category"
          >
            <option v-for="c in cats" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
        <div>
          <label
            class="text-xs uppercase tracking-[0.2em] text-muted mb-1.5 block"
            >Date</label
          >
          <input
            v-model="form.transaction_date"
            type="date"
            class="input"
            data-testid="form-date"
          />
        </div>
      </div>

      <div>
        <label
          class="text-xs uppercase tracking-[0.2em] text-muted mb-1.5 block"
          >Description</label
        >
        <input
          v-model="form.description"
          class="input"
          placeholder="Optional note"
          data-testid="form-description"
        />
      </div>

      <p v-if="error" class="text-sm text-negative" data-testid="form-error">
        {{ error }}
      </p>

      <div class="flex gap-3 justify-end pt-2">
        <button class="btn-secondary" @click="emit('close')">Cancel</button>
        <button
          class="btn-primary"
          :disabled="submitting"
          @click="submit"
          data-testid="form-submit"
        >
          <div v-if="submitting" class="spinner mr-2"></div>
          {{ editing ? 'Save changes' : 'Add transaction' }}
        </button>
      </div>
    </div>
  </div>
</template>
