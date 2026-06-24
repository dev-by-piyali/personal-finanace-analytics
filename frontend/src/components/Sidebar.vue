<script setup>
import {
  PhChartPieSlice,
  PhListBullets,
  PhSparkle,
  PhSun,
  PhMoon,
  PhCurrencyInr,
} from '@phosphor-icons/vue';
defineProps({ current: String, isDark: Boolean });
const emit = defineEmits(['navigate', 'toggle-theme']);

const items = [
  { id: 'dashboard', label: 'Dashboard', icon: PhChartPieSlice },
  { id: 'transactions', label: 'Transactions', icon: PhListBullets },
  { id: 'assistant', label: 'AI Assistant', icon: PhSparkle },
];
</script>

<template>
  <aside
    class="md:w-75 md:min-h-screen md:border-r border-b md:border-b-0 border-border bg-surface/40 backdrop-blur-sm flex md:flex-col items-center md:items-stretch justify-between md:justify-start px-4 md:px-6 py-4 md:py-10 gap-2 md:gap-1"
    data-testid="sidebar"
  >
    <div class="flex items-center gap-2 md:mb-12">
      <div
        class="w-9 h-9 rounded-xl bg-brand flex items-center justify-center"
        style="background: var(--c-brand)"
      >
        <PhCurrencyInr
          size="20"
          weight="bold"
          :style="{ color: 'var(--c-background)' }"
        />
      </div>
      <div class="hidden md:block">
        <div class="font-heading text-lg font-semibold tracking-tight">
          My Vault
        </div>
        <!-- <div class="text-[11px] uppercase tracking-[0.2em] text-muted">Smart Personal Finance</div> -->
      </div>
    </div>

    <nav
      class="flex md:flex-col gap-1 flex-1 md:flex-initial overflow-x-auto md:overflow-visible"
    >
      <button
        v-for="item in items"
        :key="item.id"
        :data-testid="`nav-${item.id}`"
        @click="emit('navigate', item.id)"
        class="flex items-center gap-3 px-3 md:px-4 py-2.5 rounded-xl text-sm transition-colors whitespace-nowrap"
        :class="
          current === item.id
            ? 'bg-surface-hover text-primary font-medium'
            : 'text-secondary hover:bg-surface-hover hover:text-primary'
        "
      >
        <component
          :is="item.icon"
          size="18"
          :weight="current === item.id ? 'fill' : 'regular'"
        />
        <span>{{ item.label }}</span>
      </button>
    </nav>

    <button
      data-testid="theme-toggle"
      @click="emit('toggle-theme')"
      class="sticky bottom-[5%] md:mt-auto flex items-center gap-2 px-3 py-2 rounded-xl text-sm text-secondary hover:bg-surface-hover hover:text-primary transition-colors"
    >
      <PhSun v-if="isDark" size="18" />
      <PhMoon v-else size="18" />
      <span class="hidden md:inline">{{ isDark ? 'Light' : 'Dark' }} mode</span>
    </button>
  </aside>
</template>
